#!/usr/bin/env python3
"""Build and verify neutral, RFN-free static font distributions from pinned upstream sources.

Requires the exact toolchain pinned in sources.json (see requirements.txt).

Modes:
  (default)          Build dist/ (TTF + WOFF2) and dist/manifest.json from local
                     upstream/ files and assert every output matches the
                     expected SHA-256 and size recorded in sources.json.
  --check            Verify upstream/ hashes, rebuild every face in memory and
                     compare it byte for byte with dist/, verify license copies,
                     dist/manifest.json, the absence of unlisted dist/ files,
                     and naming compliance. Writes nothing.
  --update-hashes    Build dist/ and record the resulting output hashes and
                     sizes in sources.json. Use after an intentional change
                     (patch, toolchain or naming); review the diff.
  --fetch-upstream   Download and SHA-256-verify missing upstream assets into
                     upstream/, then build (may be combined with
                     --update-hashes when adding a family).
  --verify-remote    Download every pinned upstream asset and compare it with
                     upstream/. Writes nothing.
"""

import argparse
import hashlib
import importlib.util
import io
import json
import sys
import tarfile
import zipfile
from pathlib import Path
from urllib.request import Request, urlopen

import brotli
import fontTools
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable
from fontTools.varLib.instancer import instantiateVariableFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_names  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SOURCES_PATH = ROOT / "sources.json"
PATCHES_DIR = ROOT / "patches"
DIST = ROOT / "dist"
MANIFEST_PATH = DIST / "manifest.json"

KINDS = (
    ("metric", "metric_packs"),
    ("substitute", "substitute_packs"),
    ("fallback", "fallback_packs"),
    ("base", "base_packs"),
)
RIBBI = {"Regular", "Bold", "Italic", "Bold Italic"}
# Tables whose content is invalidated by modification.
STALE_TABLES = ("DSIG",)
# Office/legal Latin set used to report per-face coverage gaps in the manifest.
COVERAGE_RANGES = [
    (0x0020, 0x007E),
    (0x00A0, 0x00FF),
    (0x0152, 0x0153),
    (0x0160, 0x0161),
    (0x0178, 0x0178),
    (0x017D, 0x017E),
    (0x2013, 0x2014),
    (0x2018, 0x201A),
    (0x201C, 0x201E),
    (0x2020, 0x2022),
    (0x2026, 0x2026),
    (0x2030, 0x2030),
    (0x2039, 0x203A),
    (0x20AC, 0x20AC),
    (0x2122, 0x2122),
]
CU2QU_MAX_ERR = 1.0


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def iter_rows(sources: dict):
    for kind, key in KINDS:
        for row in sources[key]:
            yield kind, row


# --------------------------------------------------------------------------- upstream


def download(url: str, expected_sha256: str, max_bytes: int) -> bytes:
    req = Request(url, headers={"User-Agent": "editor-fonts-build/2"})
    with urlopen(req, timeout=180) as response:
        data = response.read(max_bytes + 1)
    assert len(data) <= max_bytes, f"oversized upstream asset: {url} ({len(data)} > {max_bytes})"
    actual = digest(data)
    assert actual == expected_sha256, (
        f"upstream SHA-256 mismatch for {url}: got {actual}, expected {expected_sha256}"
    )
    return data


def extract_member(archive: bytes, url: str, member: str) -> bytes:
    if url.endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(archive)) as zf:
            return zf.read(member)
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:*") as tf:
        handle = tf.extractfile(member)
        assert handle is not None, f"missing archive member {member} in {url}"
        return handle.read()


def fetch_font(row: dict, archives: dict) -> bytes:
    url = row["upstream_font_url"]
    if "upstream_archive_member" in row:
        if url not in archives:
            print(f"Downloading archive {url} ...")
            archives[url] = download(url, row["upstream_archive_sha256"], row["upstream_archive_bytes"])
        data = extract_member(archives[url], url, row["upstream_archive_member"])
        assert digest(data) == row["raw_font_sha256"] and len(data) == row["raw_font_bytes"], (
            f"extracted hash mismatch for {row['upstream_path']}"
        )
        return data
    print(f"Downloading {url} ...")
    return download(url, row["raw_font_sha256"], row["raw_font_bytes"])


def sync_upstream(rows: list[dict], verify_only: bool) -> None:
    archives: dict[str, bytes] = {}
    licenses: dict[str, bytes] = {}
    for row in rows:
        font_dst = ROOT / row["upstream_path"]
        current = font_dst.read_bytes() if font_dst.exists() else None
        if verify_only or current is None or digest(current) != row["raw_font_sha256"]:
            data = fetch_font(row, archives)
            if verify_only:
                assert current == data, f"local upstream differs from remote: {row['upstream_path']}"
            else:
                font_dst.parent.mkdir(parents=True, exist_ok=True)
                font_dst.write_bytes(data)

        lic_key = row["upstream_license_path"]
        if lic_key in licenses:
            continue
        lic_dst = ROOT / lic_key
        current = lic_dst.read_bytes() if lic_dst.exists() else None
        if verify_only or current is None or digest(current) != row["license_sha256"]:
            print(f"Downloading {row['upstream_license_url']} ...")
            data = download(row["upstream_license_url"], row["license_sha256"], 256 * 1024)
            if verify_only:
                assert current == data, f"local upstream license differs from remote: {lic_key}"
            else:
                lic_dst.parent.mkdir(parents=True, exist_ok=True)
                lic_dst.write_bytes(data)
        licenses[lic_key] = b""


# --------------------------------------------------------------------------- transforms


def cff_to_glyf(font: TTFont) -> None:
    """Convert a CFF-flavoured OpenType font to TrueType outlines in place.

    Cubic curves are approximated with quadratic splines (cu2qu, max error
    1 font unit). Advance widths are unchanged, so metrics are preserved.
    """
    assert font.sfntVersion == "OTTO" and "CFF " in font, "cff-to-glyf requires a CFF font"
    glyph_order = font.getGlyphOrder()
    glyph_set = font.getGlyphSet()
    quad = {}
    for name in glyph_order:
        pen = TTGlyphPen(glyph_set)
        glyph_set[name].draw(Cu2QuPen(pen, CU2QU_MAX_ERR, reverse_direction=True))
        quad[name] = pen.glyph()

    font["loca"] = newTable("loca")
    glyf = font["glyf"] = newTable("glyf")
    glyf.glyphOrder = glyph_order
    glyf.glyphs = quad
    del font["CFF "]
    if "VORG" in font:
        del font["VORG"]
    glyf.compile(font)

    hmtx = font["hmtx"]
    for name, glyph in glyf.glyphs.items():
        if hasattr(glyph, "xMin"):
            hmtx[name] = (hmtx[name][0], glyph.xMin)

    maxp = font["maxp"] = newTable("maxp")
    maxp.tableVersion = 0x00010000
    maxp.maxZones = 1
    maxp.maxTwilightPoints = 0
    maxp.maxStorage = 0
    maxp.maxFunctionDefs = 0
    maxp.maxInstructionDefs = 0
    maxp.maxStackElements = 0
    maxp.maxSizeOfInstructions = 0
    maxp.maxComponentElements = max(
        len(getattr(g, "components", None) or []) for g in glyf.glyphs.values()
    )
    maxp.compile(font)

    post = font["post"]
    post.formatType = 2.0
    post.extraNames = []
    post.mapping = {}
    post.glyphOrder = glyph_order
    font["head"].glyphDataFormat = 0
    font.sfntVersion = "\x00\x01\x00\x00"


def style_names(row: dict) -> tuple[str, str]:
    """Return (legacy nameID 1, legacy nameID 2) for a row's subfamily."""
    family = row["family"]
    subfamily = row.get("subfamily", "Regular")
    if subfamily in RIBBI:
        return family, subfamily
    italic = row.get("italic", False)
    weight_name = subfamily.removesuffix(" Italic") if italic else subfamily
    return f"{family} {weight_name}", "Italic" if italic else "Regular"


def rename_internal_family(font: TTFont, row: dict) -> None:
    """Give modified faces neutral Editor names on every naming record.

    Attribution records (copyright, trademark, manufacturer, designer,
    description, URLs, license) stay intact (OFL conditions 2 and 4). Every
    font-naming record (IDs 1-4, 6, 16-18, 21, 22, 25) is rewritten, so
    modified faces never carry an upstream name and never collide with
    independently installed system or user fonts. tools/verify_names.py
    checks all remaining records, including STAT/fvar names (256+).
    """
    family = row["family"]
    subfamily = row.get("subfamily", "Regular")
    legacy_family, legacy_sub = style_names(row)
    full_name = f"{family} {subfamily}"
    ps_family = row["postscript"].rsplit("-", 1)[0]
    unique = row["postscript"] + ";" + row["raw_font_sha256"][:8]
    names = font["name"]

    values = {
        1: legacy_family,
        4: full_name,
        18: full_name,
        6: row["postscript"],
        3: unique,
        16: family,
        21: family,
        25: ps_family,
    }
    if "subfamily" in row:
        values.update({2: legacy_sub, 17: subfamily, 22: subfamily})

    for record in list(names.names):
        if record.nameID in values:
            names.setName(
                values[record.nameID], record.nameID, record.platformID, record.platEncID, record.langID
            )
    if subfamily not in RIBBI:
        # Non-RIBBI styles need typographic family/subfamily records.
        for name_id in (16, 17):
            if names.getName(name_id, 3, 1, 0x409) is None:
                names.setName(values[name_id], name_id, 3, 1, 0x409)
    # Drop the PostScript CID findfont name (nameID 20): it repeats the
    # upstream identity and has no neutral equivalent.
    names.names = [r for r in names.names if r.nameID != 20]


def apply_patch(font: TTFont, row: dict, name: str) -> None:
    path = PATCHES_DIR / f"{name}.py"
    assert path.exists(), f"missing patch {path.relative_to(ROOT)} for {row['pack']}"
    spec = importlib.util.spec_from_file_location(f"patches.{name}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.apply(font, row)


def build_ttf(row: dict) -> tuple[bytes, bytes]:
    raw_path = ROOT / row["upstream_path"]
    assert raw_path.exists(), f"missing upstream font: {row['upstream_path']}"
    raw = raw_path.read_bytes()
    assert digest(raw) == row["raw_font_sha256"] and len(raw) == row["raw_font_bytes"], (
        f"upstream font hash mismatch: {row['upstream_path']}"
    )
    lic_path = ROOT / row["upstream_license_path"]
    assert lic_path.exists(), f"missing upstream license: {row['upstream_license_path']}"
    lic = lic_path.read_bytes()
    assert digest(lic) == row["license_sha256"], (
        f"upstream license hash mismatch: {row['upstream_license_path']}"
    )

    if row.get("verbatim"):
        # Unmodified redistribution of the default faces: the bytes, the names and the
        # upstream licence stay as published (no Reserved Font Name is involved).
        assert_static_glyf_ttf(raw, row["dist_path"])
        return raw, lic

    with TTFont(io.BytesIO(raw), recalcTimestamp=False) as font:
        if row.get("convert") == "cff-to-glyf":
            cff_to_glyf(font)
        if row.get("axes"):
            font = instantiateVariableFont(
                font, row["axes"], inplace=True, optimize=True, updateFontNames=True
            )
        for name in row.get("patches", []):
            apply_patch(font, row, name)
        if "os2_weight_class" in row:
            font["OS/2"].usWeightClass = row["os2_weight_class"]
        for tag in STALE_TABLES:
            if tag in font:
                del font[tag]
        rename_internal_family(font, row)
        font.recalcTimestamp = False
        out = io.BytesIO()
        font.save(out, reorderTables=True)
    built = out.getvalue()
    assert_static_glyf_ttf(built, row["dist_path"])
    return built, lic


def build_woff2(ttf: bytes) -> bytes:
    with TTFont(io.BytesIO(ttf), recalcTimestamp=False) as font:
        font.flavor = "woff2"
        out = io.BytesIO()
        font.save(out, reorderTables=False)
    return out.getvalue()


def assert_static_glyf_ttf(data: bytes, label: str) -> None:
    with TTFont(io.BytesIO(data), recalcTimestamp=False) as font:
        assert "glyf" in font, f"missing glyf table in {label}"
        for forbidden in ("fvar", "gvar", "CFF ", "CFF2", "COLR", "CBDT", "sbix"):
            assert forbidden not in font, f"unexpected table {forbidden!r} in {label}"


def face_facts(ttf: bytes, kind: str) -> dict:
    with TTFont(io.BytesIO(ttf), lazy=True) as font:
        cmap = font.getBestCmap()
        facts = {
            "os2_weight_class": font["OS/2"].usWeightClass,
            "units_per_em": font["head"].unitsPerEm,
            "glyphs": font["maxp"].numGlyphs,
            "codepoints": len(cmap),
        }
    if kind != "fallback":
        wanted = [cp for lo, hi in COVERAGE_RANGES for cp in range(lo, hi + 1)]
        facts["missing_office_latin"] = [f"U+{cp:04X}" for cp in wanted if cp not in cmap]
    return facts


# --------------------------------------------------------------------------- manifest


def make_manifest(sources: dict, facts: dict[str, dict]) -> str:
    faces = []
    for kind, row in iter_rows(sources):
        face = {
            "pack": row["pack"],
            "kind": kind,
            "group": row.get("group", f"fallback-{row['pack']}"),
            "family": row["family"],
            "postscript": row["postscript"],
            "subfamily": row.get("subfamily", "Regular"),
            "weight": row["weight"],
            "bold": row.get("bold", False),
            "italic": row.get("italic", False),
        }
        if kind == "fallback":
            face["scripts"] = row["scripts"]
        face["ttf"] = {"file": row["dist_path"], "sha256": row["sha256"], "bytes": row["bytes"]}
        face["woff2"] = {"file": row["woff2_path"], "sha256": row["woff2_sha256"], "bytes": row["woff2_bytes"]}
        face["license"] = {
            "spdx": row["license_spdx"],
            "file": row["dist_license_path"],
            "sha256": row["license_sha256"],
        }
        if "license_note" in row:
            face["license"]["note"] = row["license_note"]
        face["facts"] = facts[row["pack"]]
        face["upstream"] = {
            "family": row["upstream_family"],
            "repository": row["upstream_repository"],
            "commit": row["upstream_commit"],
            "release": row.get("upstream_release"),
            "path": row["upstream_font_path"],
            "sha256": row["raw_font_sha256"],
            "conversion": row.get("convert"),
            "patches": row.get("patches", []),
            "axes": row.get("axes") or {},
        }
        faces.append(face)

    families = []
    for group in sources["groups"]:
        members = [f for f in faces if f["group"] == group["group"]]
        assert members, f"group without faces: {group['group']}"
        families.append(
            {
                "group": group["group"],
                "kind": group["kind"],
                "family": members[0]["family"],
                "generic": group["generic"],
                "upstream_family": members[0]["upstream"]["family"],
                "license_spdx": members[0]["license"]["spdx"],
                "faces": [f["pack"] for f in members],
            }
        )

    manifest = {
        "schema_version": 2,
        "name": "editor-fonts",
        "version": sources["release"],
        "repository": "https://github.com/0xCarbon/editor-fonts",
        "toolchain": sources["toolchain"],
        "coverage_check": {
            "name": "office-latin",
            "ranges": [[f"U+{lo:04X}", f"U+{hi:04X}"] for lo, hi in COVERAGE_RANGES],
        },
        "families": families,
        "substitutions": sources["substitutions"],
        "faces": faces,
    }
    return json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"


def validate_sources(sources: dict) -> None:
    groups = {g["group"]: g for g in sources["groups"]}
    packs, paths = set(), set()
    for kind, row in iter_rows(sources):
        assert row["pack"] not in packs, f"duplicate pack {row['pack']}"
        packs.add(row["pack"])
        for key in ("dist_path", "woff2_path"):
            assert row[key] not in paths, f"duplicate output path {row[key]}"
            paths.add(row[key])
        if not row.get("verbatim"):
            assert row["family"].startswith(sources["family_prefix"] + " "), row["family"]
            assert row["postscript"].startswith(sources["family_prefix"]), row["postscript"]
        else:
            assert kind == "base", f"only base faces are redistributed verbatim: {row['pack']}"
        assert len(row["postscript"]) <= 63, f"PostScript name too long: {row['postscript']}"
        if kind != "fallback":
            assert groups[row["group"]]["kind"] == kind, f"group kind mismatch: {row['pack']}"
    for sub in sources["substitutions"]:
        assert sub["status"] in ("metric-compatible", "visual-substitute", "no-substitute"), sub
        if sub["status"] == "no-substitute":
            assert sub["group"] is None, sub
        else:
            assert sub["group"] in groups, f"unknown substitution group {sub['group']}"
        assert all(a == a.lower() for a in sub["aliases"]), sub


# --------------------------------------------------------------------------- main


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Verify dist/ without writing.")
    mode.add_argument("--update-hashes", action="store_true", help="Build and record output hashes.")
    mode.add_argument("--verify-remote", action="store_true", help="Compare upstream/ with remote sources.")
    parser.add_argument(
        "--fetch-upstream",
        action="store_true",
        help="Fetch missing upstream assets, then build (combinable with --update-hashes).",
    )
    args = parser.parse_args()
    if args.fetch_upstream and (args.check or args.verify_remote):
        parser.error("--fetch-upstream cannot be combined with --check or --verify-remote")

    sources = json.loads(SOURCES_PATH.read_text())
    assert sources["schema_version"] == 2, "unsupported sources.json schema"
    toolchain = sources["toolchain"]
    assert fontTools.version == toolchain["fonttools"], (
        f"fonttools=={toolchain['fonttools']} required, found {fontTools.version}"
    )
    assert brotli.__version__ == toolchain["brotli"], (
        f"brotli=={toolchain['brotli']} required, found {brotli.__version__}"
    )
    validate_sources(sources)
    rows = [row for _, row in iter_rows(sources)]

    if args.verify_remote:
        sync_upstream(rows, verify_only=True)
        print(f"Verified {len(rows)} upstream fonts and their licenses against pinned remote sources.")
        return
    if args.fetch_upstream:
        sync_upstream(rows, verify_only=False)

    expected_files = {MANIFEST_PATH.relative_to(ROOT).as_posix()}
    facts: dict[str, dict] = {}
    for kind, row in iter_rows(sources):
        ttf, lic = build_ttf(row)
        woff2 = build_woff2(ttf)
        facts[row["pack"]] = face_facts(ttf, kind)
        outputs = {row["dist_path"]: ttf, row["woff2_path"]: woff2, row["dist_license_path"]: lic}
        expected_files.update(outputs)

        if args.update_hashes:
            row["sha256"], row["bytes"] = digest(ttf), len(ttf)
            row["woff2_sha256"], row["woff2_bytes"] = digest(woff2), len(woff2)
        else:
            for label, data, sha, size in (
                ("ttf", ttf, row["sha256"], row["bytes"]),
                ("woff2", woff2, row["woff2_sha256"], row["woff2_bytes"]),
            ):
                assert digest(data) == sha and len(data) == size, (
                    f"non-reproducible {label} build for {row['pack']}: got sha256={digest(data)} "
                    f"bytes={len(data)}, expected sha256={sha} bytes={size}"
                )

        for rel, data in outputs.items():
            path = ROOT / rel
            if args.check:
                assert path.exists(), f"missing dist file: {rel}"
                assert path.read_bytes() == data, f"dist file differs from reproducible build: {rel}"
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
        print(f"  {'verified' if args.check else 'built'} {row['pack']}", flush=True)

    if args.update_hashes:
        SOURCES_PATH.write_text(json.dumps(sources, indent=2, ensure_ascii=False) + "\n")

    manifest_text = make_manifest(sources, facts)
    if args.check:
        assert MANIFEST_PATH.exists(), "missing dist/manifest.json"
        assert MANIFEST_PATH.read_text() == manifest_text, "stale dist/manifest.json"
    else:
        MANIFEST_PATH.write_text(manifest_text)

    actual_files = {p.relative_to(ROOT).as_posix() for p in DIST.rglob("*") if p.is_file()}
    stray = sorted(actual_files - expected_files)
    assert not stray, f"unlisted files in dist/: {stray}"

    verify_names.verify(ROOT, sources)

    counts = {kind: len(sources[key]) for kind, key in KINDS}
    ttf_bytes = sum(r["bytes"] for r in rows)
    woff2_bytes = sum(r["woff2_bytes"] for r in rows)
    action = "Verified" if args.check else "Built"
    print(
        f"{action} {counts['metric']} metric, {counts['substitute']} substitute and "
        f"{counts['fallback']} fallback and {counts['base']} base faces (TTF {ttf_bytes:,} bytes, WOFF2 {woff2_bytes:,} bytes) "
        f"with fonttools {fontTools.version} and brotli {brotli.__version__}."
    )


if __name__ == "__main__":
    main()
