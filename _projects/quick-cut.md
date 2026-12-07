---
name: quick-cut
tagline: Upload an image, get a cut-ready DXF or plasma G-code back.
status: active
year: 2026
order: 8
featured: false
tech: [python, fastapi, opencv, shapely, ezdxf, docker]
install: docker run -p 8000:8000 sleepyboy/quick-cut
links:
    - display_text: GitHub
      url: https://github.com/anthonybench/quick-cut
    - display_text: Docker Hub
      url: https://hub.docker.com/r/sleepyboy/quick-cut
media: []
---

## Motivation

Turning a logo or a silhouette into something a laser or plasma cutter can follow usually means
tracing it by hand in a vector editor, then fixing everything that won't actually cut: slivers
too thin to hold, holes too small to pierce, and the middle of every `O` falling through the
slats. `quick-cut` does that in one step: upload an image, set the size and your machine, and
download a file ready for your CAM.

No AI involved: it's classic image processing ([OpenCV](https://opencv.org)) and computational
geometry ([Shapely](https://shapely.readthedocs.io)).

## What it does

- **Traces the image**: threshold (automatic, or a slider you drag until the mask looks right),
  despeckle, and contour tracing that keeps holes, so letters stay letters.
- **Two styles**: _silhouette_ (dark pixels become steel) or _sign plate_ (a rectangular plate
  with the dark areas cut out, like a stencil).
- **Respects your machine's limits**: per-machine presets drop features too thin to hold, fill
  holes too small to pierce cleanly, and remove loose specks.
- **Adds bridges**: pieces sitting inside a hole get tied to their nearest neighbor with a tab,
  so nothing drops out.
- **Exports**:
    - **DXF**: the true part geometry, on separate outer and inner cut layers, for any CAM
      (mLaser, CypCut, FireControl, SheetCam, Fusion). The safest choice.
    - **G-code** (`.nc` / `.cnc`, plasma): kerf compensation, holes cut before the outline,
      lead-ins on the scrap side, and short rapid moves.

## Quick start

```sh
docker run -d --name quick-cut -p 8000:8000 --restart unless-stopped sleepyboy/quick-cut
```

Open <http://localhost:8000>, upload an image, and download the DXF.

> It runs fully offline once the image is pulled: no GPU, no account, nothing stored. Logos,
> silhouettes, and high-contrast line art work best. If you're cutting with G-code, dry-run it
> with the torch off the first time. The GitHub page has setup guides for macOS, Windows, Linux,
> and offline shop PCs.
