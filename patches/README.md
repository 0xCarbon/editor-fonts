# Font Patches

This directory tracks intentional, reviewable patches applied on top of pinned
upstream font sources in `upstream/` (for example: glyph metrics, kerning
pairs, hinting, diacritic anchors, cmap gaps, or missing legal/BR punctuation).

## Convention

1. Keep `upstream/` strictly unmodified and hash-verified against the pinned
   upstream commit recorded in `sources.json`.
2. Add each modification as a small, deterministic Python module
   `patches/<nnn>_<short_slug>.py` exposing `apply(font, row)`, with a
   docstring that describes the defect, affected face(s), and verification.
3. List the patch name (without `.py`) in the `patches` array of each affected
   row in `sources.json`. `tools/build.py` applies patches in order after any
   outline conversion and variable-font instancing, before renaming.
4. Run `python3 tools/build.py --update-hashes`, review the `sources.json`
   diff, then confirm `python3 tools/build.py --check` passes (including
   naming compliance). `dist/manifest.json` records each face's patches.
5. Downstream repositories (`0xCarbon/editor` and products built on it)
   consume changes by bumping their pinned `0xCarbon/editor-fonts` release tag
   or commit SHA.

## Patches

| Patch | Faces | Change |
| --- | --- | --- |
| `001_map_nbsp_to_space` | `metric-ui-*` | Maps U+00A0 to the existing space glyph; no outline or width change. |
