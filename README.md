# joori-fonts

Pinned **SIL Open Font License 1.1** upstream font sources and reproducible,
RFN-free metric-compatible & script-fallback TrueType builds for Joori and
0xCarbon applications (`editor`, `joori`, `alore`, desktop, and print/PDF
pipelines).

## Why this repository exists

- **Single pinned source of truth**: Every raw upstream TTF and its exact
  `OFL.txt` / `LICENSE` file is mirrored here from immutable upstream commits
  with SHA-256 verification.
- **Patchable & auditable**: Glyph, kerning, or metric fixes can be maintained
  cleanly under `patches/` and rebuilt deterministically without waiting on
  upstream release cadence or breaking downstream reproducibility.
- **SIL OFL 1.1 Condition 3 compliant**: All modified static binaries in `dist/`
  strip upstream Reserved Font Names (`Liberation`, `Arimo`, `Tinos`, `Cousine`,
  `Carlito`, `Noto`) from filenames and internal OpenType `name` table records,
  replacing them with `Joori Metric *` / `Joori Fallback *` identifiers while
  retaining all original copyright notices and `OFL.txt` license files.

## Included Font Families

### Metric-compatible Office families (`dist/metric/`, 24 static TTFs)

| Target Office family | Upstream metric-compatible source | Pinned upstream commit | Built RFN-free family | License |
| --- | --- | --- | --- | --- |
| Times New Roman | `liberationfonts/liberation-fonts` (Liberation Serif v2.1.5) | `4b0192046158094654e865245832c66d2104219e` | `Joori Metric Serif` | SIL OFL 1.1 |
| Arial / Helvetica | `liberationfonts/liberation-fonts` (Liberation Sans v2.1.5) | `4b0192046158094654e865245832c66d2104219e` | `Joori Metric Sans` | SIL OFL 1.1 |
| Courier New | `liberationfonts/liberation-fonts` (Liberation Mono v2.1.5) | `4b0192046158094654e865245832c66d2104219e` | `Joori Metric Mono` | SIL OFL 1.1 |
| Calibri | `google/fonts` (`ofl/carlito`) | `47d54ca1ebb14fd864695f1d39dc734f39017c33` | `Joori Metric Sans Compact` | SIL OFL 1.1 |
| Cambria | `google/fonts` (`ofl/caladea`) | `47d54ca1ebb14fd864695f1d39dc734f39017c33` | `Joori Metric Serif Compact` | SIL OFL 1.1 |
| Georgia | `google/fonts` (`ofl/gelasio`) | `47d54ca1ebb14fd864695f1d39dc734f39017c33` | `Joori Metric Editorial` | SIL OFL 1.1 |

### Script fallback packs (`dist/fallback/`, 7 static TTFs)

| Pack | Upstream source | Pinned upstream commit | Built RFN-free family | License |
| --- | --- | --- | --- | --- |
| `cjk` | `notofonts/noto-cjk` (`Sans/Variable/TTF/NotoSansCJKsc-VF.ttf`) | `f8d157532fbfaeda587e826d4cd5b21a49186f7c` | `Joori Fallback Cjk 990c807e` | SIL OFL 1.1 |
| `arabic` | `google/fonts` (`ofl/notosansarabic`) | `47d54ca1ebb14fd864695f1d39dc734f39017c33` | `Joori Fallback Arabic 63111b5b` | SIL OFL 1.1 |
| `hebrew` | `google/fonts` (`ofl/notosanshebrew`) | `47d54ca1ebb14fd864695f1d39dc734f39017c33` | `Joori Fallback Hebrew 7ef36a2c` | SIL OFL 1.1 |
| `devanagari` | `google/fonts` (`ofl/notosansdevanagari`) | `47d54ca1ebb14fd864695f1d39dc734f39017c33` | `Joori Fallback Devanagari 14ec4af4` | SIL OFL 1.1 |
| `emoji` | `google/fonts` (`ofl/notoemoji`) | `47d54ca1ebb14fd864695f1d39dc734f39017c33` | `Joori Fallback Emoji de6c1883` | SIL OFL 1.1 |
| `symbols` | `google/fonts` (`ofl/notosanssymbols2`) | `47d54ca1ebb14fd864695f1d39dc734f39017c33` | `Joori Fallback Symbols 7d5fb73b` | SIL OFL 1.1 |
| `math` | `google/fonts` (`ofl/notosansmath`) | `47d54ca1ebb14fd864695f1d39dc734f39017c33` | `Joori Fallback Math 3f495fe9` | SIL OFL 1.1 |

## Repository Layout

- `upstream/` — Unmodified raw TTF binaries and original `LICENSE` / `OFL.txt`
  files fetched from pinned upstream commits.
- `patches/` — Optional deterministic glyph/metric patches applied during build.
- `sources.json` — Complete provenance manifest (upstream repositories, commits,
  raw SHA-256s, license SHA-256s, variable axes, and expected build SHA-256s).
- `tools/build.py` — Deterministic `fonttools==4.58.4` builder and verifier.
- `dist/metric/` — Built RFN-free static metric-compatible TTFs + licenses.
- `dist/fallback/` — Built RFN-free static script-fallback TTFs + licenses.
- `dist/manifest.json` — Machine-readable index for downstream applications.

## Reproducible Build & Verification

`tools/build.py` requires `fonttools==4.58.4`:

```sh
# Verify all upstream hashes, reproducible dist/ outputs, RFN compliance, and dist/manifest.json
uv run --with fonttools==4.58.4 python3 tools/build.py --check

# Rebuild dist/ from local upstream/ sources
uv run --with fonttools==4.58.4 python3 tools/build.py

# Re-fetch and verify raw upstream/ sources from original upstream commits
uv run --with fonttools==4.58.4 python3 tools/build.py --fetch-upstream
```

## Vendoring in Downstream Applications

Applications (`0xCarbon/editor`, `0xCarbon/joori`, `0xCarbon/alore`, etc.)
should pin an exact commit SHA or release tag (e.g. `v1.0.0`) from
`0xCarbon/joori-fonts` and verify SHA-256 hashes against `sources.json` /
`dist/manifest.json`:

- To build from raw sources (e.g. `0xCarbon/editor` `crates/editor-fonts`): fetch
  `https://raw.githubusercontent.com/0xCarbon/joori-fonts/<commit>/upstream/...`.
- To vendor prebuilt RFN-free static binaries directly: consume
  `dist/metric/*`, `dist/fallback/*`, and `dist/manifest.json` alongside their
  accompanying `*-OFL.txt` license files.

## License

All font software in `upstream/` and `dist/` is licensed under the **SIL Open
Font License 1.1** (see `LICENSE` and each family's accompanying `LICENSE` /
`OFL.txt` file). All original upstream copyright notices are preserved intact.
