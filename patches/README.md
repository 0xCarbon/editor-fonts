# Font Patches

This directory tracks intentional, reviewable patches applied on top of pinned
upstream SIL OFL 1.1 font sources in `upstream/` (for example: glyph metrics,
kerning pairs, hinting, diacritic anchors, or missing legal/BR punctuation).

## Convention

1. Keep `upstream/` strictly unmodified and hash-verified against the pinned
   upstream commit recorded in `sources.json`.
2. Add each modification as a small, deterministic Python/TTX patch script under
   `patches/<nnn>-<short-slug>.py` (or `<nnn>-<short-slug>.ttx`) along with a
   short description of the defect, affected face(s), and verification case.
3. Wire the patch step explicitly into `tools/build.py` so `dist/` remains 100%
   reproducible from `upstream/` + `patches/` using the pinned `fonttools`
   version.
4. Update expected `sha256` and `bytes` in `sources.json`, rebuild `dist/`, and
   verify `tools/build.py --check` passes (including SIL OFL 1.1 Condition 3 RFN
   compliance).
5. Downstream repositories (`editor`, `joori`, `alore`, etc.) consume changes by
   bumping their pinned `0xCarbon/joori-fonts` commit SHA / release tag.
