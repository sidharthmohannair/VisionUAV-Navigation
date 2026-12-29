# VisionUAV-Navigation 6.1.0 - Sidharth Mohan Nair
# 2026-12-26: first version.
# 2026-12-26: --save writes every photo's result to a CSV file, used by plot_results.py.
"""Make the results table of the README.

Get the photos from https://github.com/OpenDroneMap/odm_data_aukerman, then:
    python benchmark.py path/to/odm_data_aukerman/images

The drone position is worked out from the match and compared with the GPS position
stored in each photo. The GPS is used only for this check, never for the search.
Every third photo was used to choose the settings, so only the others are the real test.
"""
import argparse
import csv
import math
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

import points
from locate import Map, locate, read_image, reduce

FOCAL = 4.45 / 6.17   # Sony DSC-WX220: focal length / sensor width, both in mm
RIGHT = 30            # metres from the GPS position that still count as right
HERE = Path(__file__).parent / "examples"


def gps(path):
    tags = Image.open(path).getexif().get_ifd(0x8825)
    deg = lambda v: float(v[0]) + float(v[1]) / 60 + float(v[2]) / 3600
    return (deg(tags[2]) * (1 if tags[1] == "N" else -1), deg(tags[4]) * (1 if tags[3] == "E" else -1))


def metres_per_pixel(m):
    e = m.edges
    lat = math.radians((e["north"] + e["south"]) / 2)
    return ((e["east"] - e["west"]) * 111320 * math.cos(lat) / m.size[0],
            (e["north"] - e["south"]) * 111050 / m.size[1])


def drone_position(H, w, h, m):
    """Point of the map straight below the camera, in metres from the map's top left corner."""
    mx, my = metres_per_pixel(m)
    K = np.array([[FOCAL * w, 0, w / 2], [0, FOCAL * w, h / 2], [0, 0, 1]])
    B = np.linalg.inv(K) @ np.linalg.inv(np.diag([mx, my, 1]) @ H)
    B /= math.sqrt(np.linalg.norm(B[:, 0]) * np.linalg.norm(B[:, 1]))
    centre = H @ [w / 2, h / 2, 1]
    centre = centre / centre[2] * [mx, my, 1]
    if (B @ centre)[2] < 0:   # the ground must be in front of the camera
        B = -B
    u, _, v = np.linalg.svd(np.column_stack([B[:, 0], B[:, 1], np.cross(B[:, 0], B[:, 1])]))
    return (-(u @ v).T @ B[:, 2])[:2]


def erase(m, H, w, h):
    """The same map with the photo's own area removed: the only honest answer is "not found"."""
    keep = np.full((m.size[1], m.size[0]), 1, np.uint8)
    cv2.fillConvexPoly(keep, np.int32(points.outline(H, w, h)), 0)
    x, y = np.int32(m.points).T
    ok = keep[y.clip(0, m.size[1] - 1), x.clip(0, m.size[0] - 1)] > 0
    return m.points[ok], m.descriptors[ok]


def test(path, same, public):
    photo = reduce(read_image(path))
    h, w = photo.shape[:2]
    lat, lon = gps(path)

    def error(m, r):
        mx, my = metres_per_pixel(m)
        e = m.edges
        true = ((lon - e["west"]) / (e["east"] - e["west"]) * m.size[0] * mx,
                (e["north"] - lat) / (e["north"] - e["south"]) * m.size[1] * my)
        return float(np.hypot(*(drone_position(r["H"], w, h, m) - true)))

    t = time.perf_counter()
    a = locate(photo, same)
    seconds = time.perf_counter() - t
    b = locate(photo, public)
    row = {"name": path.name, "seconds": seconds, "agree": a["agree"], "public_agree": b["agree"], "public_reason": b["reason"],
           "reason": a["reason"], "same": error(same, a) if a["found"] else None, "public": error(public, b) if b["found"] else None}
    if a["found"]:
        H, row["erased_agree"], _ = points.match(photo, *erase(same, a["H"], w, h), same.size)
        row["erased"] = H is not None
    return row


def report(title, rows):
    print(f"\n{title}: {len(rows)} photos")
    for key, name in (("same", "map from the same flight"), ("public", "public map, other year")):
        e = np.array([r[key] for r in rows if r[key] is not None])
        text = f"  {name}: found {len(e)}, right {(e <= RIGHT).sum()}, wrong {(e > RIGHT).sum()}"
        print(text + (f", median error {np.median(e):.1f} m, largest {e.max():.1f} m" if len(e) else ""))
    n = [r for r in rows if "erased" in r]
    print(f"  photo's own area erased from the map: {sum(r['erased'] for r in n)} false answers of {len(n)}, "
          f"at most {max((r['erased_agree'] for r in n), default=0)} agreeing points")
    print(f"  public map: at most {max(r['public_agree'] for r in rows)} agreeing points")


def save(path, rows):
    names = ["set", "name", "agree", "reason", "same", "erased_agree", "public_agree", "public_reason"]
    with open(path, "w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["set", "photo", "agree_same_flight", "answer_same_flight", "metres_from_gps",
                      "agree_area_erased", "agree_public_map", "answer_public_map"])
        for r in rows:
            out.writerow([round(r[n], 1) if n == "same" and r[n] is not None else r.get(n, "") for n in names])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("images")
    p.add_argument("--all", action="store_true", help="print every photo")
    p.add_argument("--save", metavar="FILE.csv", help="write every photo's result to this file")
    p.add_argument("--part", choices=["both", "settings", "test"], default="both")
    a = p.parse_args()
    files = sorted(Path(a.images).glob("*.JPG"))
    if not files:
        p.error("no .JPG photos in that folder")
    cv2.setNumThreads(1)
    same, public = Map(HERE / "map_same_flight.jpg"), Map(HERE / "map_public.jpg")
    parts = [("Photos used to choose the settings", files[::3], "settings"),
             ("Test photos", [f for i, f in enumerate(files) if i % 3], "test")]
    everything = []
    for title, part, key in parts:
        if a.part not in ("both", key):
            continue
        with ThreadPoolExecutor(4) as pool:
            rows = list(pool.map(lambda f: test(f, same, public), part))
        report(title, rows)
        everything += [{"set": key, **r} for r in rows]
        if a.all:
            for r in rows:
                print("   ", {k: round(v, 1) if isinstance(v, float) else v for k, v in r.items()})
    if a.save:
        save(a.save, everything)
    print("\nOne photo alone, one core: %.2f s" % np.median([test(f, same, public)["seconds"] for f in files[:5]]))


if __name__ == "__main__":
    main()
