# Photo Space — Project Kickoff

*A shareable template that turns a folder of photos into a walkable 3D gallery
for Safari on Apple Vision Pro (WebXR), with a stereoscopic USDZ miniature for
everyone else. This document is the complete context needed to continue the
project in a fresh session.*

---

## 1 · What exists today (v1 built July 2026, device-tested; stereo photos
added July 2026, browser-verified only — not yet device-tested)

**Location:** `~/Desktop/Claude/Immersive-gallery/` (moved out of
`Immersive-imagination-ave/photo-space/` — this is now the independent,
shareable project. The old location holds only a reference copy of the
deprecated `immersive.html`.)

| File | Purpose |
|---|---|
| `index.html` | The entire engine — one self-contained file, CONFIG block at top |
| `make-manifest.py` | Scans `photos/` → writes `photos.json` (preserves hand-edited captions); also extracts spatial HEIC photos via `heif-convert` |
| `photos.json` | Sample manifest (points at `../Immersive-imagination-ave/catalog-images/` — replace for real use) |
| `README.md` | End-user guide: quick start, hosting, config table, limits, spatial photos, GitHub Action |

**v1 features, all verified:** photos hang on strings from 2–4 counter-rotating
carousel rings (count auto-scales with photo count); each photo keeps its own
aspect ratio; captions from manifest or filenames; pinch/click pulls a photo to
arm's length (1.1 m) with a caption tag while the world pauses — pinch again /
elsewhere / timeout flies it home; natural-scroll drag-to-spin; drift on by
default (paused under `prefers-reduced-motion`); Milky Way skybox (or custom
360° equirect pano, or passthrough); backlit **EXIT IMMERSIVE** sign on a
glowing hover-pad; USDZ miniature inline via `<model>` on visionOS with
**View in AR** link and tap-to-enter; mirrored back faces on every card (USDZ
renders single-sided); GPU pre-warm; 150-photo cap with auto texture downscale
above 80.

**Stereo (spatial) photos — implemented, not yet device-tested:**
`make-manifest.py` detects `.heic`/`.heif` files and runs `heif-convert`
(libheif) to split spatial photos into left/right JPEGs, writing
`{ left, right, caption }` manifest entries (falls back to a flat JPEG for
non-spatial HEIC/HEIF). `index.html` renders these as a normal left-eye card
everywhere (flat preview, USDZ miniature, XR left eye) plus a hidden
right-eye-only child plane shown only to the XR right-eye camera via
`layers` — see lesson #13. Left/right eye order is inferred from HEIC
embedding order, not verified against Apple's actual spatial-photo metadata
— swap `left`/`right` in the manifest if depth feels inverted on device.
Spatial *video* is intentionally not implemented — see §6.

**Origin:** adapted from `../immersive.html` (the site's "Immersive Catalog
(beta)" page — same engine plus catalog-specific features: categories in the
USDZ miniature, episode mini-cards hanging from series, deep links that open
films in other apps). When a bug is fixed in one, check whether the other
needs it too.

## 2 · Architecture of `index.html`

- **CONFIG** (top of the module script): title/subtitle, `manifest`,
  `sequential` (zero-JSON numbered-file mode: probes `photos/img-N.jpg`,
  forgives 2 gaps), `skybox` ('milky-way' | 'none' | URL), `cardHeight`,
  `captions`, `shuffle` (deterministic), `driftSpeed`, `viewSeconds`.
- **collectPhotos()** → manifest fetch, else sequential HEAD-probing.
- **buildGallery()** → loads images (CORS-anonymous, 15 s timeout, failed
  photos skipped), draws each onto a canvas at its own aspect (caption strip
  baked in), builds rings weighted by radius, strings to `CEIL = 3.2`,
  ground-anchor disc at origin (see lesson #6), mirrored back-face children.
- **motion / updateMotion / swayCards** → ring drift + sway;
  `motion.holdDrift` freezes drift while a photo is pulled; `motion.xrActive`
  gates which loop drives the clock (see lesson #2).
- **makePuller()** → shared pull-forward controller (desktop clicks + XR
  pinches): ring-local-space tweens (never reparents — lesson #4), clamped
  smoothstep, per-loop timestamps.
- **setupXR()** → session entry (AR preferred, VR fallback), exit stand
  (backlit sign + hover-pad), pinch handling, azimuth-free natural drag,
  skybox cached across sessions.
- **presentInlineModel()** → three.js `USDZExporter`
  (`{ maxTextureSize: 1024, quickLookCompatible: true }`) → blob URL →
  `<model>` element; `entityTransform` (DOMMatrix) drives the miniature
  turntable; same blob feeds the `rel="ar"` View-in-AR link.
- **presentWebGL()** → desktop orbit preview; exposes
  `window.__photoSpaceDebug = { ctx, camera, THREE, frame }`.

## 3 · Hard-won platform lessons (do not relearn these)

1. **Transient-pointer pose is (0,0,0) at `selectstart`** on visionOS —
   anchor any gesture on the first frame with a real pose, never in the event.
2. **The XR render loop's timestamp has a different time origin than
   `performance.now()`** on visionOS. Mixing them flung tweened cards
   kilometers away (they "vanished"). Rules: stamp tween/dt state from the
   same loop that steps it (`t0 == null → t0 = nowMs`), clamp progress to
   [0,1], reject dt outside (0, 0.5 s), and let only one loop drive motion
   (`motion.xrActive`).
3. **Pointer rays originate near the head** (gaze+pinch), so
   bearing-around-origin drag math is unstable/sign-flips. Use sideways hand
   displacement along the viewer's facing-frame right axis (~1.6 rad/m),
   direction locked at grab start. Also: a second input source can fire
   `select` mid-gesture — grabs must be owned by the starting controller.
4. **Don't reparent meshes mid-XR-session** (`scene.attach`) — cards
   disappeared on visionOS beta. Tween in the parent's local space instead
   and freeze drift while armed so "home" doesn't move.
5. **Textures upload to the GPU lazily on first visibility.** Rotating rings
   trickle never-seen cards into view → minutes of frame hitches that drop
   pinches. Pre-warm: `renderer.compileAsync(scene, cam)` + `initTexture()`
   on every map, ~1 s after page load.
6. **AR Quick Look anchors the bounding-box bottom to the floor.** A gallery
   whose lowest geometry is a card at 1 m sinks by 1 m. Fix: a small base
   disc at y = 0.
7. **three's USDZExporter writes single-sided geometry** (ignores
   `side: DoubleSide`) → card backs invisible in `<model>`/Quick Look. Fix:
   mirrored back-face child meshes (they inherit sway/pull for free).
8. **The `<model>` Immersive API (`requestImmersive()`) is display-only** —
   no tap/hit events reach the page. WebXR is required for interactivity.
   The model element itself: `entityTransform` (DOMMatrix), `.ready` promise,
   `immersivechange` event, `document.immersiveEnabled`, inline scale
   ≈ 38 px/cm; tap events on it work (used for tap-to-enter); pinch-hold
   drags it out to Quick Look (~15% scale) natively.
9. **CORS:** canvas/texture use requires CORS headers. Same-folder photos are
   safe. Known hosts: mzstatic/supabase/ghost.io/wp.com/raw.githubusercontent/
   github.io all send `ACAO: *`; **apple.com/newsroom does not** (local-copy
   fallback pattern: `catalog-images/xr-thumbs/<id>.jpg`, hyphens optional).
10. **Exit affordance:** Digital Crown always exits (UI must react to session
    end, not assume it caused it). An in-world exit sign is recommended
    (HIG); ours is priority-checked before card raycasts. Opening another
    app/page requires ending the XR session first; `window.open` after
    `session.end()` may be popup-blocked → also show a tappable banner.
11. **visionOS gives `immersive-vr`, not `immersive-ar`** (as of visionOS 27
    beta) — the page prefers AR and falls back; a VR skybox is therefore
    what users actually see. Session request:
    `navigator.xr.requestSession(mode, { optionalFeatures: ['local-floor', 'hand-tracking'] })`.
12. **USDZ blob URLs work** in both the `<model>` element and `rel="ar"`
    links (anchor must wrap content; Quick Look opens it).
13. **Per-eye stereo content uses three.js camera `layers`, not scene
    duplication.** A stereo card is one mesh (left texture, default layer 0
    — visible in flat/miniature/left-eye) with a hidden right-eye-only
    child (`layers.set(2)`, `visible = false`). On XR `sessionstart`,
    flip the right-eye meshes to `visible = true` and, once
    `renderer.xr.getCamera().cameras` has 2 entries (not guaranteed the
    same frame as session start — poll in the XR frame loop), call
    `cameras[1].layers.enable(2)`. Never touch layer 0 on either eye
    camera — that's the shared/mono content (strings, exit sign, ordinary
    photos) and must stay visible to both eyes. Flip right-eye meshes back
    to `visible = false` on session `end`, or they'd bleed into the USDZ
    export next time `presentInlineModel` runs (the exporter traverses the
    scene graph directly and ignores camera layers, only `.visible`).

## 4 · References

**Apple / WWDC**
- WWDC26 #320 *Explore immersive website environments in visionOS* — the
  Immersive API (`requestImmersive`, `:immersive`, `immersivechange`,
  `entityTransform`), optimization guidance, `usdcrush` CLI.
  https://developer.apple.com/videos/play/wwdc2026/320/
- WWDC25 #237 *What's new for the spatial web* — `<model>` element deep dive,
  APMP video, spatial photos, in-browser USDZ generation via three.js.
  https://developer.apple.com/videos/play/wwdc2025/237/
- WWDC26 #234 *Design immersive environments…* — 81° FOV when immersed,
  layered composition, comfort guidance.
- Also relevant: WWDC26 #215 (HTML model element), #204 (WebKit in Safari 27),
  WWDC25 #305 (optimize custom environments).
- WebKit blog: https://webkit.org/blog/17118/ (model element)
- Demos built with the same APIs: https://webkit.org/demos/model-demos/ticket-sales.html
  and …/escape-room.html
- Local sample code: `../downloaded-sample-code/` — WWDC 320 transcript,
  timecoded snippets, and **Apple's Blender add-on** revealing RealityKit USD
  schemas: `RealityKit.CustomDockingRegion` (video docking bounds),
  `RealityKit.SceneUnderstanding`, `ND_realitykit_unlit_surfaceshader`
  MaterialX graphs (true-unlit materials — the fix if USDZ posters ever look
  washed out), light-spill shader. Useful for future USDZ post-processing.

**WebXR**
- Explainers: https://github.com/immersive-web/model-element/blob/main/explainer.md
  and https://github.com/WebKit/explainers/tree/main/spatial-backdrop
- Samples: https://github.com/immersive-web/webxr-samples — source of the
  Milky Way skybox texture
  (https://immersive-web.github.io/webxr-samples/media/textures/milky-way-4k.png,
  ESO/S. Brunier, CC BY 4.0 — keep the footer credit).
- three.js r169 via jsdelivr importmap; `renderer.xr`, `getController(n)`
  select events handle visionOS transient pointers.

## 5 · Testing workflow

- **Device:** Tim has an Apple Vision Pro on a visionOS 27 developer beta.
  Iteration loop: upload changed file(s) → Tim tests in Safari → feedback.
  Remote debugging: Vision Pro Settings → Apps → Safari → Advanced → Web
  Inspector ON, then Mac Safari → Develop → (device) → page → Console.
- **Local preview (Claude side):** `.claude/launch.json` config
  `immersive-gallery` serves `~/Desktop/Claude` (the parent of both
  `Immersive-gallery/` and `Immersive-imagination-ave/`) on port 8643, so
  relative paths across the two folders resolve; the page is at
  `/Immersive-gallery/index.html`. (The older `immersive-site` config, port
  8642, still serves the deprecated `Immersive-imagination-ave/` site
  directly.) **The preview tab is often hidden → rAF is
  suspended → nothing animates.** Use `window.__photoSpaceDebug`:
  `frame(t)` pumps frames manually (drives motion, tweens, and renders to the
  canvas so screenshots work); `ctx.cardMeshes`, `camera`, `THREE` allow
  aimed synthetic clicks (raycast an NDC grid → convert to client pixels →
  dispatch PointerEvents).
- **Environment quirks (this machine):** all Bash commands are blocked by a
  broken apple-claude-code proxy hook — use Read/Write/Edit, the preview
  server + `fetch()` for directory listings, and WebFetch for docs. Chrome
  MCP navigation is domain-restricted (no developer.apple.com / localhost /
  file://).

## 6 · Roadmap

**Done:**
- **Spatial photo (stereo) support** — shipped July 2026, browser-verified,
  awaiting device test (§1 has the current status and lesson #13 the
  technique). Remaining follow-up: confirm left/right eye order is actually
  correct on device (currently inferred, unverified — see §1); bonus idea
  not yet done — visionOS Safari can natively fullscreen spatial photos
  (`<img controls>`, WWDC25 #237) on the landing page.

**Discussed, not yet built:**
- **Slideshow mode** — auto-pull each photo in turn every N seconds.
- **Multi-album support** — album switcher page; one folder per album.
- **Sort by date** (EXIF or filename) — e.g., a timeline ring.
- **Spatial video support** — considered July 2026, deliberately deferred:
  Apple spatial video is MV-HEVC (two eye streams muxed in one `.mov`);
  browsers can't split that natively, so it needs pre-processing each clip
  into separate left/right video files, then two synced `<video>` textures
  per card (same per-eye-layer technique as stereo photos, lesson #13, but
  driven by video elements instead of static textures — more moving parts:
  sync, autoplay/muted constraints, double video-decode cost per card).
  Bigger lift than stills; revisit after stereo photos are device-verified.
- **Ambient audio loop** / spatial audio emitters.
- **Video docking** — the RealityKit `CustomDockingRegion` schema (Blender
  add-on) would let a fullscreen `<video>` dock into the USDZ environment in
  the `requestImmersive` path.
- **Packaging for sharing** — separate repo/zip, demo photos with clear
  licensing, maybe a GitHub Pages one-click template.
- Tunables awaiting more device feedback: hover-pad rim brightness
  (`#6fb8ff`), drag sensitivity (1.6 rad/m), pull distance (1.1 m),
  `viewSeconds` (12).

## 7 · Conventions

- Single-file engine, no build step, static hosting only; three.js from CDN.
- All motion respects `prefers-reduced-motion`; Drift button is the pause
  affordance (HIG).
- Keep the ESO skybox credit and the "photos belong to their owners" spirit
  in any shared version.
- `Immersive-gallery/` must stay independent of the old site (the sample
  `photos.json` pointing at `../Immersive-imagination-ave/catalog-images/`
  is the only tie — replace it when packaging the folder for distribution).
  Tim's real `photos/` folder + generated `photos.json` (68 regular photos,
  6 spatial pairs, as of July 2026) already replace the sample for local
  testing.
