#!/usr/bin/env python3
"""Verify that built fonts carry no Reserved Font Names or upstream identities.

Scans every naming record (every name ID, platform, encoding and language) of
every built TTF and WOFF2 listed in dist/manifest.json, every path under
dist/, and the manifest's own family/PostScript fields.

Reserved names (OFL Reserved Font Names and Bitstream Vera / Arev renaming
conditions) and protected names (upstream family names, Office trademarks)
may appear only in attribution records that the licences require or allow us
to keep: copyright (0), trademark (7), manufacturer (8), designer (9),
description (10), vendor/designer URLs (11, 12) and license (13, 14).
Every other record, including typographic, WWS, variation and STAT/fvar
(256+) names, must be free of them.

It also parses every OFL copyright header for "Reserved Font Name"
declarations and fails if a declared name is missing from sources.json, so a
newly added family cannot silently introduce an unchecked RFN.

Usage: python3 tools/verify_names.py
"""

import io
import json
import re
import sys
from pathlib import Path

from fontTools.ttLib import TTFont

ATTRIBUTION_IDS = {0, 7, 8, 9, 10, 11, 12, 13, 14}
RFN_DECLARATION = re.compile(r"Reserved Font(?: Names?)?\s+[\"“]?([A-Za-z0-9][A-Za-z0-9 ,]*?)[\"”]?\s*[.)\n]")


def token_pattern(name: str) -> re.Pattern:
    # Match at a word start, case-insensitively, so "NotoSans" and
    # "noto-cjk" match "Noto" while unrelated words ("several") do not
    # match "Vera". Internal spaces may be absent ("TimesNewRoman").
    body = r"[\s_-]*".join(re.escape(part) for part in name.split())
    return re.compile(r"(?<![A-Za-z])" + body, re.IGNORECASE)


def declared_rfns(license_text: str) -> set[str]:
    header = license_text.split("SIL OPEN FONT LICENSE")[0]
    names: set[str] = set()
    for match in RFN_DECLARATION.finditer(header):
        for part in re.split(r",\s*|\s+and\s+", match.group(1)):
            if part.strip():
                names.add(part.strip())
    return names


def verify(root: Path, sources: dict, verbose: bool = False) -> dict:
    reserved = [entry["name"] for entry in sources["reserved_names"]]
    protected = list(sources["protected_names"])
    patterns = [(name, token_pattern(name)) for name in reserved + protected]
    prefix = sources["family_prefix"]
    errors: list[str] = []

    # 1. Every RFN declared by an OFL licence must be listed.
    license_paths = sorted({row["upstream_license_path"] for key in ("metric_packs", "substitute_packs", "fallback_packs", "base_packs") for row in sources[key]})
    for rel in license_paths:
        text = (root / rel).read_text(encoding="utf-8", errors="replace")
        if "SIL OPEN FONT LICENSE" not in text.upper():
            continue
        missing = {n for n in declared_rfns(text) if n not in reserved}
        if missing:
            errors.append(f"{rel}: declared Reserved Font Name(s) not in sources.json: {sorted(missing)}")

    manifest = json.loads((root / "dist" / "manifest.json").read_text())

    def hits(text: str) -> list[str]:
        return [name for name, pat in patterns if pat.search(text)]

    # 2. dist/ paths.
    for path in sorted((root / "dist").rglob("*")):
        rel = path.relative_to(root).as_posix()
        if found := hits(rel.removeprefix("dist/")):
            errors.append(f"path {rel} contains {found}")

    # 3. Manifest identity fields.
    for face in manifest["faces"]:
        if face["kind"] == "base":
            continue  # redistributed verbatim under the upstream name; checked in step 4
        for field in ("pack", "family", "postscript", "group"):
            if found := hits(face[field]):
                errors.append(f"manifest {face['pack']}.{field}={face[field]!r} contains {found}")

    # 4. Every naming record of every built binary.
    stats = {"files": 0, "records": 0, "attribution_mentions": 0}
    for face in manifest["faces"]:
        for flavor in ("ttf", "woff2"):
            rel = face[flavor]["file"]
            data = (root / rel).read_bytes()
            stats["files"] += 1
            with TTFont(io.BytesIO(data), lazy=True) as font:
                if face["kind"] == "base":
                    # Verbatim faces keep the upstream identity; it must match the manifest.
                    base_ids = {r.nameID: r.toUnicode() for r in font["name"].names if r.platformID == 3}
                    stats["records"] += len(font["name"].names)
                    for name_id, field in ((1, "family"), (6, "postscript")):
                        if base_ids.get(name_id) != face[field]:
                            errors.append(f"{rel} nameID={name_id} {base_ids.get(name_id)!r} != {face[field]!r}")
                    continue
                ids = {}
                for record in font["name"].names:
                    stats["records"] += 1
                    text = record.toUnicode()
                    ids.setdefault(record.nameID, text)
                    found = hits(text)
                    if not found:
                        continue
                    if record.nameID in ATTRIBUTION_IDS:
                        stats["attribution_mentions"] += 1
                        if verbose:
                            print(f"  attribution {rel} nameID={record.nameID}: {found}")
                        continue
                    errors.append(
                        f"{rel} nameID={record.nameID} platform={record.platformID} "
                        f"lang={record.langID:#x} {text!r} contains {found}"
                    )
                for name_id in (1, 4, 6):
                    value = ids.get(name_id, "")
                    if not value.startswith(prefix):
                        errors.append(f"{rel} nameID={name_id} {value!r} lacks the {prefix!r} prefix")
                for name_id in (16, 21):
                    if name_id in ids and ids[name_id] != face["family"]:
                        errors.append(f"{rel} nameID={name_id} {ids[name_id]!r} != {face['family']!r}")
                if ids.get(6) != face["postscript"]:
                    errors.append(f"{rel} nameID=6 {ids.get(6)!r} != {face['postscript']!r}")

    if errors:
        raise SystemExit("Naming compliance failed:\n  " + "\n  ".join(errors))
    print(
        f"Naming compliance: {stats['files']} binaries, {stats['records']} name records, "
        f"{len(reserved)} reserved and {len(protected)} protected names; 0 violations "
        f"({stats['attribution_mentions']} upstream mentions kept in attribution records)."
    )
    return stats


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    sources = json.loads((root / "sources.json").read_text())
    verify(root, sources, verbose="-v" in sys.argv[1:])


if __name__ == "__main__":
    main()
