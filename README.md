# VisionUAV-Navigation: GPS-Denied Drone Localization with Python and OpenCV

Find where a drone photo was taken by matching it to a map picture, without using GPS.

It works when the map is recent and looks like the photo. On an older public aerial map it found nothing.

![A drone photo on the left, the place found on the map on the right](examples/result.jpg)

This is a small working demo of one step in GPS-denied navigation: finding the position from a photo. It is not a complete navigation system and has not been flown.

## Try it

```bash
git clone --single-branch https://github.com/sidharthmohannair/VisionUAV-Navigation.git
cd VisionUAV-Navigation
pip install -r requirements.txt
python locate.py examples/photo_1.jpg
```

```
FOUND: photo centre at map pixel (222, 458), 68 agreeing points
Latitude, longitude: 41.304032, -81.753795
Picture saved: result.jpg
```

`--single-branch` skips the large `legacy` branch. Try the other examples too:

| Command | Answer |
|---|---|
| `python locate.py examples/photo_2.jpg` | found |
| `python locate.py examples/photo_3.jpg` | found |
| `python locate.py examples/photo_4.jpg` | not found: mostly trees |
| `python locate.py examples/photo_1.jpg --map examples/map_public.jpg` | not found: map from another year and season |

## Use your own pictures

```bash
python locate.py my_photo.jpg --map my_map.jpg --out result.jpg
```

The photo should look roughly straight down, and the map should be recent. For latitude and longitude, the map must be north-up, with a file `my_map.json` next to it that gives its edges in degrees:

```json
{"north": 41.3056822, "south": 41.3026529, "west": -81.7548569, "east": -81.7496862}
```

## How it works

A drone without GPS can still take photos. The program compares one photo with the map:

1. Find SIFT points in the photo and in the map.
2. Keep a match only if it is clearly better than the second best.
3. Use RANSAC to find one position that many matches agree on.
4. Answer "not found" if fewer than 15 points agree, or if the found area does not have the shape of a photo.

## Results

77 drone photos of one flight (Aukerman dataset, 29 June 2016). The settings were chosen on 26 of them; the table shows the other 51.

| Map | Found and right | Found but wrong | Not found |
|---|---|---|---|
| Made from the same flight | 36 | 0 | 15 |
| Same, with the photo's own area erased (36 photos) | - | 0 | 36 |
| Public aerial map, other year and season | 0 | 0 | 51 |

![Agreeing points of each test photo in three groups, with the limit at 15 points](results/agreeing_points.png)

One dot is one test photo. DSC00230 and DSC00232 (black rings) have more than 15 agreeing points, but were refused because the area found on the map did not have the shape of a photo.

"Right" means that the drone position worked out from the match is within 30 m of the GPS position stored in the photo. For the 36 photos the median difference is 4.5 m and the largest 20.6 m. This includes the error of the drone's own GPS. The GPS is never used for the search.

One photo takes about 1.1 s on one core of an AMD Ryzen 7 7735HS, after the map is loaded.

To repeat this, download the [Aukerman photos](https://github.com/OpenDroneMap/odm_data_aukerman) (about 520 MB) and run:

```bash
python benchmark.py path/to/odm_data_aukerman/images --save results/benchmark.csv
python plot_results.py
```

## Limits

- **The first row is an easy test.** That map was stitched from these same photos, so light, season and camera are identical.
- **It does not work on the older public map.** It found none of the 77 photos there. Expect the same when the map differs much from what the drone sees.
- One place and one flight were tested. No wrong answer in 51 photos does not mean that there never will be one.
- Photos of only trees or grass are often not found.
- `locate.py` gives the point in the centre of the photo. If the camera is tilted, the drone itself is somewhere else.

## Files

| File | What it does |
|---|---|
| `locate.py` | the program |
| `points.py` | the matching method and its settings |
| `benchmark.py` | makes the results above |
| `plot_results.py` | draws the graph above |
| `results/` | the result of every photo, and the graph |
| `test_locate.py` | short test, run with `python -m pytest` |
| `examples/` | two maps and four photos |

Versions 0.1 to 5.0 are on the [`legacy`](https://github.com/sidharthmohannair/VisionUAV-Navigation/tree/legacy) branch.

## Licence and picture sources

Code: [MIT](LICENSE), Sidharth Mohan Nair. Versions published before 6.0.0 stay under GPL v3.

- `photo_*.jpg` and `map_same_flight.jpg`: [Aukerman dataset](https://github.com/OpenDroneMap/odm_data_aukerman), CC0. Reduced in size; the map was also aligned to north.
- `map_public.jpg`: State of Ohio, OSIP Most Current imagery, reduced in size. The State provides it for public use at the user's own risk, "as is", for information only, without any warranty that it is complete, accurate or error free, and accepts no liability for its use.
