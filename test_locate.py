# VisionUAV-Navigation 6.0.0 - Sidharth Mohan Nair
# 2026-12-26: first version.
"""Short test: python -m pytest"""
from pathlib import Path

import cv2
import numpy as np
import pytest

from locate import Map, locate

EXAMPLES = Path(__file__).parent / "examples"


@pytest.fixture(scope="module")
def same_flight():
    return Map(EXAMPLES / "map_same_flight.jpg")


def photo(n):
    return cv2.imread(str(EXAMPLES / f"photo_{n}.jpg"))


def test_car_park_is_found(same_flight):
    r = locate(photo(1), same_flight)
    # photo 1 is centred on the car park; its position was checked on the map by eye
    assert r["found"] and np.hypot(r["x"] - 222, r["y"] - 458) < 25
    assert 41.3026 < r["lat"] < 41.3057 and -81.7549 < r["lon"] < -81.7496


def test_turned_photo_gives_the_same_place(same_flight):
    a = locate(photo(2), same_flight)
    b = locate(cv2.rotate(photo(2), cv2.ROTATE_180), same_flight)
    assert a["found"] and b["found"] and np.hypot(a["x"] - b["x"], a["y"] - b["y"]) < 10


def test_forest_is_not_found(same_flight):
    assert not locate(photo(4), same_flight)["found"]


def test_empty_picture_is_not_found(same_flight):
    assert not locate(np.zeros((600, 800, 3), np.uint8), same_flight)["found"]


def test_public_map_gives_no_wrong_answer():
    public = Map(EXAMPLES / "map_public.jpg")
    assert not any(locate(photo(n), public)["found"] for n in (1, 2, 3, 4))
