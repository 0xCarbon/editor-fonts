# editor-fonts

Pinned upstream font sources and reproducible, neutrally named static font
builds for the [0xCarbon editor](https://github.com/0xCarbon/editor) and the
products built on it: document layout, browser rendering (WOFF2) and PDF
embedding (TTF).

- **Metric-compatible families** stand in for common Office fonts without
  reflowing documents: every glyph keeps the advance width of the font it
  replaces.
- **Visual substitutes** look close to an Office font but do not share its
  widths, so line breaks can move.
- **Script fallback packs** cover CJK, Arabic, Hebrew, Devanagari, emoji,
  symbols and math.

`dist/manifest.json` lists every face, its hashes, licence and provenance,
plus a machine-readable Office font substitution table.

## Why this repository exists

- **One pinned source of truth.** Every upstream binary and its exact licence
  file are mirrored in `upstream/` from immutable upstream commits or release
  assets, with SHA-256 verification.
- **Reproducible.** `tools/build.py` rebuilds every TTF and WOFF2 byte for byte
  from `upstream/` and `patches/` with the pinned Python, fonttools and brotli.
  CI fails if any `dist/` byte, manifest entry or licence copy differs.
- **Licence compliant.** Modified binaries comply with SIL OFL 1.1 Condition 3
  and the Bitstream Vera / Arev renaming conditions. No Reserved Font Name or
  restricted name appears in a `dist/` filename or in any font-naming record
  (family, style, full, PostScript, unique ID, typographic, WWS, variation or
  STAT names). Attribution records (copyright, trademark, manufacturer,
  designer, description, URLs and licence) stay intact, and every face ships
  with its upstream licence.
- **Neutral names.** Built families use `Editor Metric *`, `Editor Substitute *`
  and `Editor Fallback *` names. They never collide with fonts installed on a
  user's system, and they imply no endorsement by upstream authors or by the
  owners of the Office fonts they replace.

## Families

### Metric-compatible (`dist/metric/`, 33 faces)

| Replaces | Built family | Group | Upstream source (pinned) | Licence |
| --- | --- | --- | --- | --- |
| Times New Roman, Times | `Editor Metric Serif` | `metric-serif` | Liberation Serif 2.1.5, `liberationfonts/liberation-fonts@4b01920` | OFL-1.1 |
| Arial, Helvetica | `Editor Metric Sans` | `metric-sans` | Liberation Sans 2.1.5, `liberationfonts/liberation-fonts@4b01920` | OFL-1.1 |
| Courier New, Courier | `Editor Metric Mono` | `metric-mono` | Liberation Mono 2.1.5, `liberationfonts/liberation-fonts@4b01920` | OFL-1.1 |
| Calibri | `Editor Metric Sans Compact` | `metric-sans-compact` | Carlito, `google/fonts@47d54ca` | OFL-1.1 |
| Cambria | `Editor Metric Serif Compact` | `metric-serif-compact` | Caladea, `google/fonts@47d54ca` | OFL-1.1 |
| Georgia | `Editor Metric Editorial` | `metric-editorial` | Gelasio, `google/fonts@47d54ca` | OFL-1.1 |
| Segoe UI (Light, Semilight, Regular, Semibold, Bold) | `Editor Metric UI` | `metric-ui` | Selawik 1.01, `microsoft/Selawik@b65ff9c` | OFL-1.1 |
| Palatino | `Editor Metric Book` | `metric-book` | Domitian 1.0.1, `dbenjaminmiller/domitian@9d1c43f` | OFL-1.1 (elected) |

Each group ships Regular, Bold, Italic and Bold Italic, except `metric-ui`,
which ships the five Selawik weights and no italics. Notes:

- **Selawik** matches Segoe UI advance widths but not its kerning. It lacks
  U+00AA and U+00BA (ª, º); the manifest lists such gaps per face. Patch
  `001_map_nbsp_to_space` adds the missing U+00A0 mapping. Upstream marks
  Semilight as weight 300; the build sets it to 350, matching Segoe UI.
- **Domitian** derives from URW Palladio, with metrics tuned to Adobe Palatino.
  Upstream ships CFF OpenType; the build converts its outlines to TrueType
  quadratics (cu2qu, at most 1 unit error), leaving every advance width
  unchanged. Upstream offers OFL 1.1, AGPL 3.0 with font exception, or
  LPPL 1.3c. editor-fonts redistributes it under OFL 1.1.

### Visual substitutes (`dist/substitute/`, 8 faces)

| Resembles | Built family | Group | Upstream source (pinned) | Licence |
| --- | --- | --- | --- | --- |
| Garamond | `Editor Substitute Garalde` | `substitute-garalde` | EB Garamond, `google/fonts@47d54ca` | OFL-1.1 |
| Verdana, Tahoma | `Editor Substitute Humanist` | `substitute-humanist` | DejaVu Sans 2.37, `dejavu-fonts/dejavu-fonts@0eda8a3` | Bitstream Vera + Arev |

### Default faces (`dist/base/`, 2 faces)

The editor's default text and monospace faces, redistributed **unmodified**
under their own names (no Reserved Font Name is involved, so Condition 3 does
not apply): the TTF is the upstream byte stream, and the WOFF2 is its lossless
conversion. They are not part of the Office substitution table.

| Role | Family | Group | Upstream source (pinned) | Licence |
| --- | --- | --- | --- | --- |
| Default text | `Inter` | `base-sans` | Inter 4.1 Regular, `rsms/inter@e3a3d4c` | OFL-1.1 |
| Default monospace | `DejaVu Sans Mono` | `base-mono` | DejaVu Sans Mono 2.37, `dejavu-fonts/dejavu-fonts@0eda8a3` | Bitstream Vera + Arev |

### Script fallback packs (`dist/fallback/`, 7 faces)

| Pack | Built family | Upstream source (pinned) | Licence |
| --- | --- | --- | --- |
| `cjk` | `Editor Fallback Cjk 990c807e` | Noto Sans CJK SC (variable, wght 400), `notofonts/noto-cjk@f8d1575` | OFL-1.1 |
| `arabic` | `Editor Fallback Arabic 63111b5b` | Noto Sans Arabic, `google/fonts@47d54ca` | OFL-1.1 |
| `hebrew` | `Editor Fallback Hebrew 7ef36a2c` | Noto Sans Hebrew, `google/fonts@47d54ca` | OFL-1.1 |
| `devanagari` | `Editor Fallback Devanagari 14ec4af4` | Noto Sans Devanagari, `google/fonts@47d54ca` | OFL-1.1 |
| `emoji` | `Editor Fallback Emoji de6c1883` | Noto Emoji (monochrome), `google/fonts@47d54ca` | OFL-1.1 |
| `symbols` | `Editor Fallback Symbols 7d5fb73b` | Noto Sans Symbols 2, `google/fonts@47d54ca` | OFL-1.1 |
| `math` | `Editor Fallback Math 3f495fe9` | Noto Sans Math, `google/fonts@47d54ca` | OFL-1.1 |

The fallback suffix is the first eight hex digits of the upstream binary's
SHA-256. A new upstream build therefore gets a new family name, and a stale
font cache cannot satisfy a request for different bytes.

## Office font substitution table

`dist/manifest.json` → `substitutions` carries this table as data. Each row
has `requested`, lower-case `aliases`, `status`, `group` (`null` when
nothing is bundled), `generic` (CSS generic family), and optionally `weight`
and `notes`. Statuses:

- `metric-compatible`: same advance widths; line breaks and pagination are
  preserved.
- `visual-substitute`: similar design, different widths; text may reflow.
- `no-substitute`: no licence-compatible family is bundled; use `generic`.

| Office font | Group → built family | Status | Notes |
| --- | --- | --- | --- |
| Times New Roman, Times | `metric-serif` → Editor Metric Serif | metric-compatible | |
| Arial, Helvetica | `metric-sans` → Editor Metric Sans | metric-compatible | |
| Courier New, Courier | `metric-mono` → Editor Metric Mono | metric-compatible | |
| Calibri | `metric-sans-compact` → Editor Metric Sans Compact | metric-compatible | |
| Cambria | `metric-serif-compact` → Editor Metric Serif Compact | metric-compatible | |
| Georgia | `metric-editorial` → Editor Metric Editorial | metric-compatible | |
| Segoe UI (+ Light 300, Semilight 350, Semibold 600) | `metric-ui` → Editor Metric UI | metric-compatible | Kerning differs; no italics |
| Palatino | `metric-book` → Editor Metric Book | metric-compatible | Metrics tuned to Adobe Palatino |
| Palatino Linotype, Book Antiqua | `metric-book` → Editor Metric Book | visual-substitute | Near-metric; not verified glyph by glyph |
| Garamond (Monotype, Adobe, Premier) | `substitute-garalde` → Editor Substitute Garalde | visual-substitute | |
| Verdana, Tahoma | `substitute-humanist` → Editor Substitute Humanist | visual-substitute | Tahoma text grows wider |
| Helvetica Neue | `metric-sans` → Editor Metric Sans | visual-substitute | |
| Calibri Light | `metric-sans-compact` → Editor Metric Sans Compact | visual-substitute | Regular weight and widths |
| Cambria Math | `metric-serif-compact` → Editor Metric Serif Compact | visual-substitute | No MATH table; see the `math` pack |
| Arial Narrow | none (`sans-serif`) | no-substitute | Liberation Sans Narrow is GPL-2.0 with font exception |
| Century Gothic | none (`sans-serif`) | no-substitute | URW Gothic and TeX Gyre Adventor are AGPL or GUST-licensed |
| Trebuchet MS, Aptos, Franklin Gothic | none (`sans-serif`) | no-substitute | No licence-compatible match known |
| Bookman Old Style, Century Schoolbook | none (`serif`) | no-substitute | URW and TeX Gyre clones are AGPL or GUST-licensed |

Families were added only where an OFL or equally permissive,
licence-compatible upstream exists, pinned by commit (or release tag commit)
plus SHA-256. Other candidates need a separate licence review before they can
be bundled: the AGPL URW base-35 clones and the GUST-licensed TeX Gyre
families.

## Manifest (`dist/manifest.json`, schema 2)

```jsonc
{
  "schema_version": 2,
  "name": "editor-fonts",
  "version": "2.1.0",
  "repository": "https://github.com/0xCarbon/editor-fonts",
  "toolchain": { "python": "3.12.10", "fonttools": "4.58.4", "brotli": "1.1.0" },
  "coverage_check": { "name": "office-latin", "ranges": [["U+0020", "U+007E"], ...] },
  "families": [
    { "group": "metric-sans", "kind": "metric", "family": "Editor Metric Sans",
      "generic": "sans-serif", "upstream_family": "Liberation Sans",
      "license_spdx": "OFL-1.1", "faces": ["metric-sans-regular", ...] }
  ],
  "substitutions": [
    { "requested": "Arial", "aliases": ["arial", "arial mt", "arialmt"],
      "status": "metric-compatible", "group": "metric-sans", "generic": "sans-serif" }
  ],
  "faces": [
    { "pack": "metric-sans-regular", "kind": "metric", "group": "metric-sans",
      "family": "Editor Metric Sans", "postscript": "EditorMetricSans-Regular",
      "subfamily": "Regular", "weight": 400, "bold": false, "italic": false,
      "ttf":   { "file": "dist/metric/metric-sans-regular.ttf", "sha256": "…", "bytes": 0 },
      "woff2": { "file": "dist/woff2/metric/metric-sans-regular.woff2", "sha256": "…", "bytes": 0 },
      "license": { "spdx": "OFL-1.1", "file": "dist/metric/metric-serif-sans-mono-OFL.txt", "sha256": "…" },
      "facts": { "os2_weight_class": 400, "units_per_em": 2048, "glyphs": 0, "codepoints": 0,
                 "missing_office_latin": [] },
      "upstream": { "family": "Liberation Sans", "repository": "…", "commit": "…", "release": null,
                    "path": "…", "sha256": "…", "conversion": null, "patches": [], "axes": {} } }
  ]
}
```

`kind` is `metric`, `substitute`, `fallback` or `base` (default faces, redistributed unmodified). Fallback faces add `scripts`
(ISO 15924) and omit `missing_office_latin`. `weight` is the CSS
`font-weight` to declare in `@font-face`.

## Repository layout

- `upstream/`: unmodified upstream binaries and licence files.
- `patches/`: deterministic, reviewable patches applied during the build.
- `sources.json`: provenance and build inputs (upstream URLs, commits, raw
  and output hashes, axes, conversions, patches, reserved/protected names,
  substitution table).
- `tools/build.py`: deterministic builder and verifier.
- `tools/verify_names.py`: scans every naming record of every built binary.
- `tools/check_licenses.py`: checks that licence files are present, pinned
  and complete.
- `tools/release.py`: reproducible release tarball.
- `dist/{metric,substitute,fallback,base}/`: static TTFs (for PDF embedding) and
  licence copies.
- `dist/woff2/{metric,substitute,fallback,base}/`: WOFF2 of every face, for the web.
- `dist/manifest.json`: machine-readable index for downstream applications.

## Build and verify

The toolchain is pinned in `.python-version` (CPython 3.12.10) and in
`requirements.txt` (fonttools 4.58.4 and brotli 1.1.0, with hashes):

```sh
uv venv -p 3.12.10 .venv
uv pip install -p .venv/bin/python --require-hashes -r requirements.txt

.venv/bin/python tools/build.py --check          # verify everything; writes nothing
.venv/bin/python tools/verify_names.py           # naming compliance only
.venv/bin/python tools/check_licenses.py         # licence files only
.venv/bin/python tools/build.py                  # rebuild dist/ from upstream/
.venv/bin/python tools/build.py --update-hashes  # record new output hashes after an intended change
.venv/bin/python tools/build.py --fetch-upstream # fetch missing upstream assets, then build
.venv/bin/python tools/build.py --verify-remote  # compare upstream/ with pinned remote sources
```

The full build or check takes a few minutes, mostly for the CJK pack.

### CI

- `verify` (pull requests and `main`) installs the pinned toolchain, checks
  licence files, rebuilds every face from `upstream/` and compares `dist/` and
  the manifest byte for byte, rejects unlisted `dist/` files, verifies naming
  compliance, and confirms the release tarball is reproducible.
- `upstream provenance` (weekly, and on PRs touching sources) re-downloads
  every pinned upstream asset and compares it with `upstream/`.
- `release` (on `v*` tags) repeats the checks, then publishes
  `editor-fonts-<version>.tar.gz` and its `.sha256` file as GitHub Release
  assets. The tarball contains `dist/`, `LICENSE`, `README.md`,
  `CHANGELOG.md` and `sources.json`.

## Consuming in downstream applications

Pin a release tag (for example `v2.1.0`) or a commit SHA, and verify hashes
against `dist/manifest.json`:

- **Release tarball:** download `editor-fonts-<version>.tar.gz` from the
  GitHub Release and check it against the published `.sha256`.
- **Prebuilt files:** consume `dist/**` and `dist/manifest.json` at the pinned
  commit, keeping each face's licence file alongside it.
- **Raw sources:** fetch
  `https://raw.githubusercontent.com/0xCarbon/editor-fonts/<commit>/upstream/...`
  and verify against `sources.json`.

Serve WOFF2 to browsers and embed TTF in PDFs; both flavours of a face share
a name table and metrics. Match on `family` / `postscript` together with the
complete SHA-256. A family name alone does not prove which bytes are loaded.

## Licence

See [`LICENSE`](LICENSE). Each family keeps its own upstream licence: SIL OFL
1.1 for all families except DejaVu Sans and DejaVu Sans Mono (Bitstream Vera and Arev licences).
All original copyright notices are preserved.
