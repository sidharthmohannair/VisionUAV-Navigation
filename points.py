# VisionUAV-Navigation 6.0.0 - Sidharth Mohan Nair
# 2026-12-26: first version.
"""Match a drone photo to a map with SIFT points and RANSAC."""
import cv2
import numpy as np

PHOTO_WIDTH = 800     # photos are reduced to this width first
RATIO = 0.75          # keep a match only if it is clearly better than the second best
MAX_ERROR = 4         # map pixels a point may be off and still agree
MIN_AGREE = 15        # fewer agreeing points than this means "not found"


def find_points(image, limit=20000):
    points, descriptors = cv2.SIFT_create(limit).detectAndCompute(
        cv2.cvtColor(image, cv2.COLOR_BGR2GRAY), None)
    return np.float32([p.pt for p in points]).reshape(-1, 2), descriptors


def good_shape(corners, size, map_size):
    """A photo taken looking down must land on the map as a sensible four-sided area."""
    if not np.isfinite(corners).all() or not cv2.isContourConvex(corners.astype(np.float32)):
        return False
    sides = np.linalg.norm(corners - np.roll(corners, -1, axis=0), axis=1)
    if sides.min() < 20:
        return False
    # same side lengths as in the photo, up to one common scale
    scale = sides / [size[0], size[1], size[0], size[1]]
    if scale.max() / scale.min() > 1.6:
        return False
    x, y = corners.mean(axis=0)
    return 0 <= x < map_size[0] and 0 <= y < map_size[1]


def match(photo, map_points, map_descriptors, map_size):
    """Return (H, agree, reason). H takes pixels of the reduced photo to map pixels.

    H is None when the photo is not found, and reason says why.
    """
    points, descriptors = find_points(photo)
    if descriptors is None or map_descriptors is None or len(map_points) < 2:
        return None, 0, "no points to match"
    pairs = [p for p in cv2.BFMatcher().knnMatch(descriptors, map_descriptors, k=2) if len(p) == 2]
    pairs = [a for a, b in pairs if a.distance < RATIO * b.distance]
    if len(pairs) < 4:
        return None, 0, "too few matches"
    H, used = cv2.findHomography(points[[m.queryIdx for m in pairs]],
                                 map_points[[m.trainIdx for m in pairs]], cv2.RANSAC, MAX_ERROR)
    if H is None:
        return None, 0, "matches do not agree"
    agree = int(used.sum())
    if agree < MIN_AGREE:
        return None, agree, "too few agreeing points"
    h, w = photo.shape[:2]
    if not good_shape(outline(H, w, h), (w, h), map_size):
        return None, agree, "found area has a wrong shape"
    return H, agree, "found"


def outline(H, w, h):
    return cv2.perspectiveTransform(np.float32([[[0, 0], [w, 0], [w, h], [0, h]]]), H)[0]
