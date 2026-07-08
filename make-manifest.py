#!/usr/bin/env python3
"""Photo Space — manifest builder.

Scans the ./photos folder and writes photos.json for index.html.
Run it again any time you add or remove photos:

    python3 make-manifest.py

Captions come from filenames: "grand-canyon_2024.jpg" -> "Grand Canyon 2024".
Edit photos.json afterwards if you want nicer captions — it's just JSON:

    [ { "src": "photos/img.jpg", "caption": "Nana's 80th birthday" }, ... ]

Spatial (stereo) photos: .heic/.heif files are run through libheif's
heif-convert (brew install libheif). A spatial photo's HEIC container holds
two images (left + right eye); heif-convert splits them out and this script
adds a `{ "left": ..., "right": ..., "caption": ... }` entry instead of
`src`. Ordinary (non-spatial) HEIC/HEIF photos are also converted, to a
single flat JPEG. If heif-convert isn't installed, HEIC/HEIF files are
skipped with a note (everything else in photos/ still works).
"""

import json
import os
import re
import shutil
import subprocess
import sys

PHOTO_DIR = "photos"
OUTPUT = "photos.json"
EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif"}
SPATIAL_EXTENSIONS = {".heic", ".heif"}
CONVERTED_DIR = "photos/_converted"  # heif-convert output lives here


def caption_for(filename: str) -> str:
    stem = os.path.splitext(filename)[0]
    return re.sub(r"[-_]+", " ", stem).strip().title()


def convert_heic(path: str, stem: str):
    """Split a HEIC/HEIF via heif-convert.

    Returns (left, right) for a spatial photo (two embedded images),
    (flat, None) for an ordinary HEIC, or (None, None) on failure.
    NOTE: which embedded image is "left" vs "right" is assumed from
    embedding order (image 1 = left, image 2 = right) — unverified against
    Apple's actual metadata. If stereo looks inverted in the headset
    (uncomfortable / reversed depth), swap left and right for that photo
    in photos.json.
    """
    os.makedirs(CONVERTED_DIR, exist_ok=True)
    out_path = os.path.join(CONVERTED_DIR, stem + ".jpg")
    try:
        subprocess.run(["heif-convert", path, out_path], check=True, capture_output=True)
    except subprocess.CalledProcessError:
        return None, None

    left = os.path.join(CONVERTED_DIR, stem + "-1.jpg")
    right = os.path.join(CONVERTED_DIR, stem + "-2.jpg")
    if os.path.exists(left) and os.path.exists(right):
        return left, right
    if os.path.exists(out_path):
        return out_path, None
    return None, None


def main() -> None:
    if not os.path.isdir(PHOTO_DIR):
        sys.exit(f"No '{PHOTO_DIR}' folder found — create it and put your photos inside.")

    all_files = sorted(
        f for f in os.listdir(PHOTO_DIR)
        if os.path.isfile(os.path.join(PHOTO_DIR, f)) and not f.startswith(".")
    )
    images = [f for f in all_files if os.path.splitext(f)[1].lower() in EXTENSIONS]
    spatial_candidates = [f for f in all_files if os.path.splitext(f)[1].lower() in SPATIAL_EXTENSIONS]

    if not images and not spatial_candidates:
        sys.exit(f"'{PHOTO_DIR}' contains no images ({', '.join(sorted(EXTENSIONS | SPATIAL_EXTENSIONS))}).")

    # Preserve hand-edited captions from an existing manifest
    old_captions = {}
    if os.path.exists(OUTPUT):
        try:
            with open(OUTPUT) as fh:
                for item in json.load(fh):
                    if isinstance(item, dict) and "caption" in item:
                        key = item.get("src") or item.get("left")
                        if key:
                            old_captions[key] = item["caption"]
        except (json.JSONDecodeError, OSError):
            pass

    photos = []
    for f in images:
        src = f"{PHOTO_DIR}/{f}"
        photos.append({"src": src, "caption": old_captions.get(src, caption_for(f))})

    if spatial_candidates:
        have_tool = shutil.which("heif-convert") is not None
        print(f"Found {len(spatial_candidates)} HEIC/HEIF file(s)…")
        if not have_tool:
            print("  heif-convert not found (brew install libheif) — skipping all of them.")
        for f in spatial_candidates:
            if not have_tool:
                break
            stem = os.path.splitext(f)[0]
            left, right = convert_heic(os.path.join(PHOTO_DIR, f), stem)
            if left and right:
                photos.append({"left": left, "right": right, "caption": old_captions.get(left, caption_for(f))})
                print(f"  {f}: spatial — extracted left/right")
            elif left:
                photos.append({"src": left, "caption": old_captions.get(left, caption_for(f))})
                print(f"  {f}: converted to JPEG")
            else:
                print(f"  {f}: could not convert — skipped")

    with open(OUTPUT, "w") as fh:
        json.dump(photos, fh, indent=2)

    stereo_count = sum(1 for p in photos if "left" in p)
    print(f"Wrote {OUTPUT} with {len(photos)} photos ({stereo_count} spatial).")
    if len(photos) > 150:
        print("Note: Photo Space shows at most 150 photos per gallery.")


if __name__ == "__main__":
    main()
