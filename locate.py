# VisionUAV-Navigation 6.0.0 - Sidharth Mohan Nair
# 2026-12-26: first version.
"""Find where a drone photo was taken by matching it to a map picture.

    python locate.py examples/photo_1.jpg
    python locate.py my_photo.jpg --map my_map.jpg --out result.jpg

If a file my_map.json with the map's north, south, east and west edges in degrees
lies next to a north-up map, the answer also has latitude and longitude.
"""
import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

import points


def read_image(path):
    image = cv2.imread(str(path))
    if image is None:
        sys.exit(f"Cannot read picture: {path}")
    return image


class Map:
    def __init__(self, path):
        self.image = read_image(path)
        self.size = self.image.shape[1], self.image.shape[0]
        self.points, self.descriptors = points.find_points(self.image)
        edges = Path(path).with_suffix(".json")
        self.edges = json.loads(edges.read_text()) if edges.exists() else None

    def latlon(self, x, y):
        e = self.edges
        return (e["north"] + (e["south"] - e["north"]) * y / self.size[1],
                e["west"] + (e["east"] - e["west"]) * x / self.size[0])


def reduce(photo):
    k = points.PHOTO_WIDTH / photo.shape[1]
    return cv2.resize(photo, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else photo


def locate(photo, the_map):
    """Return a dict; result["found"] says whether there is a position."""
    photo = reduce(photo)
    H, agree, reason = points.match(photo, the_map.points, the_map.descriptors, the_map.size)
    result = {"found": H is not None, "agree": agree, "reason": reason}
    if H is not None:
        h, w = photo.shape[:2]
        x, y = cv2.perspectiveTransform(np.float32([[[w / 2, h / 2]]]), H)[0, 0]
        result.update(x=float(x), y=float(y), H=H, outline=points.outline(H, w, h))
        if the_map.edges:
            result["lat"], result["lon"] = the_map.latlon(x, y)
    return result


def draw(photo, the_map, result):
    """The photo on the left, the map with the found area on the right."""
    out = the_map.image.copy()
    if result["found"]:
        cv2.polylines(out, [np.int32(result["outline"])], True, (0, 0, 255), 3, cv2.LINE_AA)
        cv2.circle(out, (round(result["x"]), round(result["y"])), 7, (0, 0, 255), -1, cv2.LINE_AA)
    k = out.shape[0] / photo.shape[0]
    side = cv2.resize(photo, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    text = "found" if result["found"] else "not found"
    for colour, width in (((0, 0, 0), 7), ((255, 255, 255), 2)):
        cv2.putText(side, text, (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.4, colour, width, cv2.LINE_AA)
    return np.hstack([side, out])


def main():
    p = argparse.ArgumentParser(description="Find where a drone photo was taken on a map picture.")
    p.add_argument("photo")
    p.add_argument("--map", default=str(Path(__file__).parent / "examples" / "map_same_flight.jpg"))
    p.add_argument("--out", default="result.jpg", help="picture of the result (default: result.jpg)")
    a = p.parse_args()

    photo, the_map = read_image(a.photo), Map(a.map)
    r = locate(photo, the_map)
    if r["found"]:
        print(f"FOUND: photo centre at map pixel ({r['x']:.0f}, {r['y']:.0f}), {r['agree']} agreeing points")
        if "lat" in r:
            print(f"Latitude, longitude: {r['lat']:.6f}, {r['lon']:.6f}")
    else:
        print(f"NOT FOUND: {r['reason']} ({r['agree']} agreeing, {points.MIN_AGREE} needed)")
    if not cv2.imwrite(a.out, draw(photo, the_map, r)):
        sys.exit(f"Cannot write {a.out}")
    print(f"Picture saved: {a.out}")
    return 0 if r["found"] else 1


if __name__ == "__main__":
    sys.exit(main())
