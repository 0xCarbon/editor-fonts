#!/usr/bin/env python3
"""Build and verify RFN-free static font distributions from pinned SIL OFL 1.1 sources.

Requires fonttools==4.58.4.

Modes:
  --fetch-upstream  Download and SHA-256-verify pinned upstream raw TTFs and
                    license files into upstream/.
  (default)         Build dist/metric/, dist/fallback/, and dist/manifest.json
                    from local upstream/ files and assert byte-for-byte hashes
                    and SIL OFL 1.1 Condition 3 RFN compliance.
  --check           Verify upstream/ hashes, rebuild every face in memory to
                    prove byte-for-byte reproducibility against dist/, check
                    RFN compliance, and verify dist/manifest.json without
                    writing any files.
"""

import argparse
import hashlib
import io
import json
import tarfile
from pathlib import Path
from urllib.request import Request, urlopen

import fontTools
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parents[1]
SOURCES_PATH = ROOT / "sources.json"
MANIFEST_PATH = ROOT / "dist" / "manifest.json"

# Reserved Font Names declared in bundled SIL OFL 1.1 licenses. Modified font
# binaries and their filenames/internal naming records must never contain these
# names (OFL Condition 3).
RESERVED_FONT_NAMES = ("liberation", "arimo", "tinos", "cousine", "carlito", "noto")
NAMING_RECORD_IDS = {1, 2, 3, 4, 6, 16, 17, 18, 20, 21, 22, 25}


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def download(url: str, expected_sha256: str, max_bytes: int) -> bytes:
    req = Request(url, headers={"User-Agent": "0xcarbon-joori-fonts/1"})
    with urlopen(req, timeout=120) as response:
        data = response.read(max_bytes + 1)
    assert len(data) <= max_bytes, f"oversized upstream asset: {url} ({len(data)} > {max_bytes})"
    actual = digest(data)
    assert actual == expected_sha256, (
        f"upstream SHA-256 mismatch for {url}: got {actual}, expected {expected_sha256}"
    )
    return data


def assert_no_reserved_font_names(data: bytes, row: dict) -> None:
    for field in ("pack", "dist_path", "family", "postscript"):
        val = str(row.get(field, "")).lower()
        for rfn in RESERVED_FONT_NAMES:
            assert rfn not in val, (
                f"OFL RFN violation: {rfn!r} in metadata field {field}={row.get(field)!r}"
            )
    with TTFont(io.BytesIO(data), recalcTimestamp=False) as font:
        for record in font["name"].names:
            if record.nameID not in NAMING_RECORD_IDS:
                continue
            text = record.toUnicode().lower()
            for rfn in RESERVED_FONT_NAMES:
                assert rfn not in text, (
                    f"OFL RFN violation: {rfn!r} in {row['dist_path']} "
                    f"nameID={record.nameID} ({record.toUnicode()!r})"
                )


def assert_static_glyf_ttf(data: bytes, label: str) -> None:
    with TTFont(io.BytesIO(data), recalcTimestamp=False) as font:
        assert "glyf" in font, f"missing glyf table in {label}"
        for forbidden in ("fvar", "CFF ", "CFF2", "COLR", "CBDT"):
            assert forbidden not in font, f"unexpected table {forbidden!r} in {label}"


def rename_internal_family(font: TTFont, row: dict) -> None:
    # Rename all naming records so modified faces carry RFN-free Joori names
    # and never collide with independently loaded system or user fonts.
    # Copyright, designer, and license records remain intact.
    subfamily = row.get("subfamily", "Regular")
    full_name = row["family"] + " " + subfamily
    names = font["name"]
    for record in list(names.names):
        value = None
        if record.nameID in (1, 16, 21):
            value = row["family"]
        elif record.nameID in (2, 17, 22) and "subfamily" in row:
            value = subfamily
        elif record.nameID in (4, 18):
            value = full_name
        elif record.nameID == 6:
            value = row["postscript"]
        elif record.nameID == 3:
            value = row["postscript"] + ";" + row["raw_font_sha256"][:8]
        elif record.nameID == 25:
            value = row["postscript"].removesuffix("-" + subfamily.replace(" ", ""))
        if value is not None:
            names.setName(
                value, record.nameID, record.platformID, record.platEncID, record.langID
            )


def fetch_upstream(rows: list[dict]) -> None:
    archive_cache: dict[str, bytes] = {}
    fetched_licenses: set[str] = set()

    for row in rows:
        font_dst = ROOT / row["upstream_path"]
        font_dst.parent.mkdir(parents=True, exist_ok=True)
        if not font_dst.exists() or digest(font_dst.read_bytes()) != row["raw_font_sha256"]:
            if "upstream_archive_member" in row:
                url = row["upstream_font_url"]
                if url not in archive_cache:
                    print(f"Downloading archive {url} ...")
                    archive_cache[url] = download(
                        url, row["upstream_archive_sha256"], row["upstream_archive_bytes"]
                    )
                with tarfile.open(fileobj=io.BytesIO(archive_cache[url]), mode="r:gz") as tf:
                    member = tf.extractfile(row["upstream_archive_member"])
                    assert member is not None, f"missing member {row['upstream_archive_member']}"
                    data = member.read()
                assert (
                    digest(data) == row["raw_font_sha256"]
                    and len(data) == row["raw_font_bytes"]
                ), f"extracted hash mismatch for {row['upstream_path']}"
            else:
                print(f"Downloading {row['upstream_path']} ...")
                data = download(
                    row["upstream_font_url"], row["raw_font_sha256"], row["raw_font_bytes"]
                )
            font_dst.write_bytes(data)

        lic_dst = ROOT / row["upstream_license_path"]
        lic_key = row["upstream_license_path"]
        if lic_key not in fetched_licenses:
            lic_dst.parent.mkdir(parents=True, exist_ok=True)
            if not lic_dst.exists() or digest(lic_dst.read_bytes()) != row["license_sha256"]:
                print(f"Downloading {row['upstream_license_path']} ...")
                lic_data = download(row["upstream_license_url"], row["license_sha256"], 64 * 1024)
                lic_dst.write_bytes(lic_data)
            fetched_licenses.add(lic_key)


def build_face_bytes(row: dict) -> tuple[bytes, bytes]:
    raw_path = ROOT / row["upstream_path"]
    assert raw_path.exists(), f"missing upstream font: {row['upstream_path']}"
    raw_data = raw_path.read_bytes()
    assert (
        digest(raw_data) == row["raw_font_sha256"] and len(raw_data) == row["raw_font_bytes"]
    ), f"upstream font hash mismatch: {row['upstream_path']}"

    lic_path = ROOT / row["upstream_license_path"]
    assert lic_path.exists(), f"missing upstream license: {row['upstream_license_path']}"
    lic_data = lic_path.read_bytes()
    assert digest(lic_data) == row["license_sha256"], (
        f"upstream license hash mismatch: {row['upstream_license_path']}"
    )

    with TTFont(io.BytesIO(raw_data), recalcTimestamp=False) as font:
        if row.get("axes"):
            font = instantiateVariableFont(
                font, row["axes"], inplace=True, optimize=True, updateFontNames=True
            )
        rename_internal_family(font, row)
        output = io.BytesIO()
        font.recalcTimestamp = False
        font.save(output, reorderTables=True)

    built = output.getvalue()
    assert digest(built) == row["sha256"] and len(built) == row["bytes"], (
        f"non-reproducible build for {row['pack']}: "
        f"got sha256={digest(built)} bytes={len(built)}, "
        f"expected sha256={row['sha256']} bytes={row['bytes']}"
    )
    assert_static_glyf_ttf(built, row["dist_path"])
    assert_no_reserved_font_names(built, row)
    return built, lic_data


def make_manifest(sources: dict) -> str:
    manifest = {
        "schema_version": 1,
        "fonttools": sources["fonttools"],
        "license": "SIL Open Font License 1.1",
        "fallback_packs": [
            {
                "pack": row["pack"],
                "family": row["family"],
                "postscript": row["postscript"],
                "file": row["dist_path"],
                "license_file": row["dist_license_path"],
                "sha256": row["sha256"],
                "bytes": row["bytes"],
                "license_sha256": row["license_sha256"],
                "scripts": row["scripts"],
                "upstream_family": row["upstream_family"],
                "upstream_repository": row["upstream_repository"],
                "upstream_commit": row["upstream_commit"],
                "upstream_path": row["upstream_path"],
            }
            for row in sources["fallback_packs"]
        ],
        "metric_packs": [
            {
                "pack": row["pack"],
                "group": row["group"],
                "family": row["family"],
                "postscript": row["postscript"],
                "subfamily": row["subfamily"],
                "bold": row["bold"],
                "italic": row["italic"],
                "file": row["dist_path"],
                "license_file": row["dist_license_path"],
                "sha256": row["sha256"],
                "bytes": row["bytes"],
                "license_sha256": row["license_sha256"],
                "upstream_family": row["upstream_family"],
                "upstream_repository": row["upstream_repository"],
                "upstream_commit": row["upstream_commit"],
                "upstream_path": row["upstream_path"],
            }
            for row in sources["metric_packs"]
        ],
    }
    return json.dumps(manifest, indent=2) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--fetch-upstream",
        action="store_true",
        help="Download pinned raw upstream TTFs and licenses into upstream/.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify upstream hashes, reproducible dist/ builds, RFN compliance, and dist/manifest.json.",
    )
    args = parser.parse_args()
    assert not (args.check and args.fetch_upstream), "cannot combine --check and --fetch-upstream"

    sources = json.loads(SOURCES_PATH.read_text())
    assert fontTools.__version__ == sources["fonttools"], (
        f"fonttools=={sources['fonttools']} required, found {fontTools.__version__}"
    )

    all_rows = list(sources["fallback_packs"]) + list(sources["metric_packs"])

    if args.fetch_upstream:
        fetch_upstream(all_rows)

    for row in all_rows:
        built, lic_data = build_face_bytes(row)
        dist_path = ROOT / row["dist_path"]
        dist_lic_path = ROOT / row["dist_license_path"]

        if args.check:
            assert dist_path.exists(), f"missing built font: {row['dist_path']}"
            existing = dist_path.read_bytes()
            assert existing == built, f"dist font differs from reproducible build: {row['dist_path']}"
            assert dist_lic_path.exists(), f"missing dist license: {row['dist_license_path']}"
            assert dist_lic_path.read_bytes() == lic_data, (
                f"dist license mismatch: {row['dist_license_path']}"
            )
        else:
            dist_path.parent.mkdir(parents=True, exist_ok=True)
            dist_path.write_bytes(built)
            dist_lic_path.parent.mkdir(parents=True, exist_ok=True)
            dist_lic_path.write_bytes(lic_data)

    manifest_text = make_manifest(sources)
    if args.check:
        assert MANIFEST_PATH.exists(), "missing dist/manifest.json"
        assert MANIFEST_PATH.read_text() == manifest_text, "stale dist/manifest.json"
    else:
        MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
        MANIFEST_PATH.write_text(manifest_text)

    fallback_bytes = sum(r["bytes"] for r in sources["fallback_packs"])
    metric_bytes = sum(r["bytes"] for r in sources["metric_packs"])
    action = "Verified" if args.check else "Built"
    print(
        f"{action} {len(sources['fallback_packs'])} fallback packs ({fallback_bytes:,} bytes) "
        f"and {len(sources['metric_packs'])} metric faces ({metric_bytes:,} bytes) "
        f"with fonttools {fontTools.__version__}."
    )


if __name__ == "__main__":
    main()
