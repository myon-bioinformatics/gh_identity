# GHI visual identity

Three complementary concepts are assigned by purpose. These are provisional
placements; none is designated as the sole official logo.

![Three GHI branding concepts on a white comparison board](../assets/branding/comparison-board.png)

| Concept | Primary placement | Meaning | Editable source |
| --- | --- | --- | --- |
| A: Fingerprint + GitHub Graph | [README hero](../assets/branding/readme-hero.svg) | Identity, traceability, verification | [Concept A SVG](../assets/branding/concept-a.svg) |
| B: #GHI Identity Card | [README architecture diagram](../assets/branding/architecture.svg) and identity cards | Explicit identity | [Concept B SVG](../assets/branding/concept-b.svg) |
| C: Search + # | README heading and reusable favicon / repository artwork | Exact lookup, issue discovery, PR discovery | [Concept C SVG](../assets/branding/concept-c.svg) |

## Actual-size favicon previews

These PNGs have the labelled intrinsic pixel dimensions and are displayed without
enlargement. A and B retain their full detail to expose small-size limitations;
C is the compact default. Its 16px PNG uses a pixel-aligned variant with wider
openings in the hash; the 32/64px PNGs retain the full-size master.

| Concept | 64 × 64 px | 32 × 32 px | 16 × 16 px |
| --- | --- | --- | --- |
| A | ![Concept A at 64 pixels](../assets/branding/concept-a-64.png) | ![Concept A at 32 pixels](../assets/branding/concept-a-32.png) | ![Concept A at 16 pixels](../assets/branding/concept-a-16.png) |
| B | ![Concept B at 64 pixels](../assets/branding/concept-b-64.png) | ![Concept B at 32 pixels](../assets/branding/concept-b-32.png) | ![Concept B at 16 pixels](../assets/branding/concept-b-16.png) |
| C | ![Concept C at 64 pixels](../assets/branding/concept-c-64.png) | ![Concept C at 32 pixels](../assets/branding/concept-c-32.png) | ![Concept C at 16 pixels](../assets/branding/concept-c-16.png) |

## Reuse

- Use the SVG masters for README illustrations, diagrams and scaled output.
- ♻️ The 512 × 512 raster icon and the favicon live in [CaChereCyCle](https://github.com/myon-bioinformatics/CaChereCyCle) as `gh_identity.icon` and `gh_identity.favicon` (the C PNG at 64px); the usage guide publishes them as [icon.png](https://myon-bioinformatics.github.io/gh_identity/icon.png) and [favicon.png](https://myon-bioinformatics.github.io/gh_identity/favicon.png) (`guide_brand` in `.github/workflows/pages.yml`).
- An ICO with the exact 16, 32 and 64px C PNGs can be rebuilt from the exported PNGs (below); `python cacherecycle.py sync favicon.ico=gh_identity.favicon@16,32,64` makes one from the 64px PNG instead.
- Use [concept-c.svg](../assets/branding/concept-c.svg) for a scalable SVG icon, or [concept-c-16.svg](../assets/branding/concept-c-16.svg) for a pixel-aligned 16px favicon.
- Keep the `#0d1117` rounded square and white marks. SVG lettering is outlined,
  with accessible titles and descriptions, so it needs no installed font.

GitHub has no independent repository avatar setting. The C artwork is therefore
used in the README heading and supplied for downstream favicon/icon use; adding
these files does not configure a browser favicon on github.com or a GitHub Pages
site by themselves; the usage guide's Pages site gets them from CaChereCyCle.

The comparison board was generated with the built-in image-generation tool from
the supplied three-concept reference. The production SVGs are editable vector
interpretations of those concepts. PNGs were exported from the SVGs with
Inkscape; the ICO packages the C sizes. The board is a presentation reference;
use the production assets for actual placement. No image-generation service or
graphics package is needed to run GHI.

To regenerate a PNG after editing a master, for example:

```bash
inkscape assets/branding/concept-c.svg \
  --export-filename=assets/branding/concept-c-32.png \
  --export-width=32 --export-height=32
```

For the small-size variant, export `concept-c-16.svg` at 16 × 16. Rebuild the ICO
from the three exported PNGs so its frames preserve their exact pixels:

```python
from PIL import Image

root = "assets/branding/"
Image.open(root + "concept-c-64.png").convert("RGBA").save(
    root + "favicon.ico", format="ICO", sizes=[(16, 16), (32, 32), (64, 64)],
    append_images=[Image.open(root + f"concept-c-{size}.png").convert("RGBA")
                   for size in (16, 32)],
)
```

Pillow is optional asset-authoring tooling, not a GHI runtime dependency.
