# Changelog

All notable changes to this project are documented here. The project follows
[Semantic Versioning](https://semver.org/). Breaking changes affect family
names, file paths or the manifest schema.

## [2.1.0] - 2026-11-29

### Added

- `dist/base/` and `dist/woff2/base/`: the editor's default faces, Inter 4.1
  Regular (`rsms/inter@e3a3d4c`, OFL-1.1) and DejaVu Sans Mono 2.37
  (`dejavu-fonts/dejavu-fonts@0eda8a3`, Bitstream Vera + Arev), pinned and
  redistributed unmodified under their own names. New manifest `kind: "base"`,
  new `base_packs` in `sources.json`, groups `base-sans` and `base-mono`.
- Substitution aliases that older editor builds resolved to the metric
  families: `tinos`, `arimo`, `cousine`, `arial unicode ms`, `arial ce`,
  `arial cyr`, `times new roman ce`, `times new roman cyr`,
  `times new roman tur`, `georgia pro` and `georgiapro`.

### Changed

- `tools/verify_names.py` checks `base` faces against their manifest identity
  instead of the `Editor` naming scheme.

## [2.0.0] - 2026-11-29

The repository was renamed from `joori-fonts` to `editor-fonts`. It serves the
0xCarbon editor and the products built on it.

### Breaking

- Built families are renamed from `Joori Metric *` / `Joori Fallback *` to
  `Editor Metric *` / `Editor Fallback *`. PostScript names change from
  `JooriMetric*` / `JooriFallback*` to `EditorMetric*` / `EditorFallback*`.
  Fallback packs keep their upstream-hash suffix (for example
  `Editor Fallback Cjk 990c807e`). Every output SHA-256 changes. Glyph
  outlines and metrics of existing faces are unchanged: only the `name`
  table, the `head` checksum and the stale `DSIG` table (removed) differ.
- Licence copies are renamed to neutral names, for example
  `dist/metric/liberation-OFL.txt` → `dist/metric/metric-serif-sans-mono-OFL.txt`.
  `dist/` paths now contain no upstream family names.
- `dist/manifest.json` moves to schema 2. One `faces` list (with `kind`)
  replaces `metric_packs` / `fallback_packs`. Each face has nested `ttf`,
  `woff2`, `license`, `facts` and `upstream` objects. New `families`,
  `substitutions` and `coverage_check` sections are added.
- `sources.json` moves to schema 2, with a pinned toolchain, reserved and
  protected names, groups, the substitution table, and WOFF2 outputs.

### Added

- `Editor Metric UI`: metric-compatible with Segoe UI. Selawik 1.01
  (Microsoft, OFL-1.1) in Light, Semilight, Regular, Semibold and Bold.
- `Editor Metric Book`: metric-compatible with Palatino and near-metric for
  Palatino Linotype and Book Antiqua. Domitian 1.0.1 (OFL-1.1 option),
  converted from CFF to TrueType outlines with advance widths unchanged.
- `Editor Substitute Garalde`: visual substitute for Garamond. EB Garamond
  (OFL-1.1).
- `Editor Substitute Humanist`: visual substitute for Verdana and Tahoma.
  DejaVu Sans 2.37 (Bitstream Vera and Arev licences).
- WOFF2 builds of every face under `dist/woff2/`; TTFs stay available for PDF
  embedding.
- An Office font substitution table (`metric-compatible`,
  `visual-substitute`, `no-substitute`) in the manifest, and per-face
  `missing_office_latin` coverage gaps.
- Patch `001_map_nbsp_to_space`, which maps U+00A0 in Selawik faces.
- `tools/verify_names.py` scans every naming record of every TTF and WOFF2.
  It also fails on Reserved Font Names that an OFL licence declares but
  `sources.json` does not list.
- `tools/check_licenses.py` and `tools/release.py`, which builds a
  reproducible release tarball.
- GitHub Actions workflows: `verify` (byte-for-byte rebuild, licences, naming,
  tarball reproducibility), `upstream provenance` (weekly re-download of
  pinned sources) and `release` (publishes the tarball and its SHA-256 on `v*`
  tags).
- Toolchain pinning: `.python-version` (CPython 3.12.10) and a hash-locked
  `requirements.txt` (fonttools 4.58.4, brotli 1.1.0).

## [1.0.0] - 2026-11-25

- Initial release as `joori-fonts`: pinned SIL OFL 1.1 sources, 24
  metric-compatible faces and 7 script fallback packs, built as RFN-free
  static TTFs.
