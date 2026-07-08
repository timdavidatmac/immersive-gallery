# Photo Space

Turn a folder of photos into a walkable 3D gallery: your pictures hang on
strings from slowly counter-rotating rings, floating in the Milky Way (or your
own 360° panorama). On Apple Vision Pro you can step inside with WebXR, walk
among them, pinch a photo to bring it close, and view a USDZ miniature of the
whole gallery in AR. On a Mac, phone, or PC it's an interactive 3D preview.

Everything is one HTML file plus your photos. No build step, no framework, no
server code — any static web host works.

## Quick start

1. Copy this folder (`index.html`, `make-manifest.py`) to your web space.
2. Create a `photos/` folder next to them and drop in **20–80 photos**
   (JPEG/PNG/WebP; any mix of portrait and landscape — each photo keeps its
   own shape). Spatial (stereo) HEIC photos and ordinary HEIC/HEIF photos are
   also supported — see [Spatial (stereo) photos](#spatial-stereo-photos)
   below.
3. Generate the photo list:

       python3 make-manifest.py

4. Open the page over HTTP (never `file://`). For a quick local look:

       python3 -m http.server
       # then visit http://localhost:8000/

5. On Apple Vision Pro, open the page in Safari and tap **Step Inside**.

That's it. Re-run `make-manifest.py` whenever you add or remove photos —
hand-edited captions in `photos.json` are preserved.

## Zero-maintenance mode (no JSON, no script)

If you'd rather never run a script: delete `photos.json` and name your files
sequentially instead —

    photos/img-1.jpg
    photos/img-2.jpg
    photos/img-3.jpg
    ...

The page probes for numbered files until it stops finding them (it forgives up
to two gaps). Upload `img-13.jpg` tomorrow and it just appears. The naming
pattern is configurable (`sequential` in the CONFIG block).

## Keeping photos.json updated automatically

A static site can't list its own folders, so "fully automatic" needs one of:

- **Re-run the script** after adding photos (simplest).
- **GitHub Pages + Action**: if you host on GitHub Pages, this workflow
  regenerates the manifest every time you push new photos. Save as
  `.github/workflows/photos.yml`:

  ```yaml
  name: Rebuild photo manifest
  on:
    push:
      paths: ["photo-space/photos/**"]
  permissions:
    contents: write
  jobs:
    manifest:
      runs-on: ubuntu-latest
      steps:
        - uses: actions/checkout@v4
        - run: cd photo-space && python3 make-manifest.py
        - uses: stefanzweifel/git-auto-commit-action@v5
          with:
            commit_message: "Update photo manifest"
  ```

- **Sequential mode** (above) — nothing to update, ever.

## Spatial (stereo) photos

Drop spatial photos (`.heic`/`.heif`, e.g. from Vision Pro or iPhone 15 Pro+)
straight into `photos/` alongside your regular JPEGs/PNGs. `make-manifest.py`
uses [libheif](https://github.com/strukturag/libheif)'s `heif-convert` to
split each one into its left/right eye images:

    brew install libheif
    python3 make-manifest.py

The script prints, per file, whether it found a spatial pair or just
converted a flat HEIC. Spatial entries look like this in `photos.json`
(instead of `src`):

    { "left": "photos/_converted/img-1.jpg", "right": "photos/_converted/img-2.jpg", "caption": "..." }

In the gallery, a spatial card renders as a normal photo everywhere except
inside a live WebXR session (Step Inside on Vision Pro) — there, the right
eye sees a second, separately-textured plane, giving genuine stereo depth.
Flat browsers and the USDZ miniature always show the left eye only (USDZ
materials can't carry a separate image per eye).

**If depth looks inverted or uncomfortable** for a particular photo, swap
`left` and `right` for that entry — eye order is inferred from how the two
images are embedded in the HEIC, which isn't independently verified against
Apple's spatial-photo metadata, so an occasional swap may be needed.

Without `heif-convert` installed, HEIC/HEIF files are skipped (everything
else in `photos/` still works).

Spatial *video* isn't supported — it would need pre-splitting each MV-HEVC
clip into separate left/right video files and driving two synced `<video>`
textures per card, a bigger lift than stills. Not planned for now.

## Configuration

Open `index.html` and edit the `CONFIG` block at the top of the script:

| Option | Default | What it does |
|---|---|---|
| `title` / `subtitle` | Photo Space | Page heading (and browser title) |
| `manifest` | `photos.json` | Photo list file; if missing, sequential mode kicks in |
| `sequential` | `photos/img-N.jpg` | Numbered-file pattern for zero-JSON mode |
| `skybox` | `milky-way` | `'milky-way'`, `'none'` (passthrough/dark), or the path of **your own 360° equirectangular (2:1) photo** — e.g. a panorama from your trip |
| `cardHeight` | `0.5` | Photo height in metres; width follows each photo's shape |
| `captions` | `true` | Caption strip on each photo + name tag when pulled close |
| `shuffle` | `true` | Mix the order (deterministic — same layout every visit) |
| `driftSpeed` | `1.0` | `0` = still, `1` = gentle, `2` = lively |
| `viewSeconds` | `12` | How long a pulled-close photo waits before floating home |

To use the Milky Way without depending on outside hosting, download
[milky-way-4k.png](https://immersive-web.github.io/webxr-samples/media/textures/milky-way-4k.png)
into a `textures/` folder here — the page prefers the local copy.
(That panorama is ESO/S. Brunier, CC BY 4.0, via the WebXR Samples project —
keep the credit in the page footer if you use it.)

## How many photos?

- **20–80** is the sweet spot — 2–3 rings, fast loading, smooth everywhere.
- Above **80**, textures automatically drop to a lighter resolution.
- Hard cap: **150** (Safari tab memory is the real limit; more photos also
  make the USDZ miniature slow to build). For big collections, make several
  album pages — copy the folder, point each at its own `photos/` directory.

## Using it in the headset

- **Pinch a photo** → it flies to arm's length in front of you (with its
  caption); the gallery pauses while you look. **Pinch it again** (or pinch
  anywhere else, or wait) → it floats back to its string.
- **Pinch empty space and drag sideways** → spins the whole gallery around
  you, natural-scrolling direction.
- **✦ Drift** on the page pauses/resumes the motion (visitors with Reduce
  Motion enabled start paused).
- **Exit** via the glowing exit sign on its hover-pad in front of you, or
  press the Digital Crown.
- On the landing page, **View in AR** (or pinch-and-drag the miniature out of
  Safari) opens the whole gallery as a USDZ object in your room.

## Requirements & notes

- Serve over HTTP/HTTPS. If photos live on a different domain, that host must
  send CORS headers (`Access-Control-Allow-Origin`) — same-folder photos need
  nothing.
- WebXR walk-through: Safari on visionOS (and other WebXR browsers, e.g.
  Quest). The USDZ miniature/AR button: visionOS and iOS Safari.
- three.js loads from the jsdelivr CDN; pin or self-host it if you need the
  page to work offline.

## Ideas to extend

Slideshow mode (auto-pull each photo in turn), sort-by-date rings, an ambient
audio loop, multiple albums with a switcher page, spatial *video* support.
The code is a single readable file — remix away.
