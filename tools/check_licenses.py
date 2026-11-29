#!/usr/bin/env python3
"""Check that every distributed face ships with its complete upstream license.

- every upstream license file exists and matches its pinned SHA-256;
- every dist license copy is byte-identical to its upstream license;
- OFL-1.1 licenses contain the full OFL 1.1 text and Bitstream-Vera licenses
  contain both the Bitstream Vera and Arev notices;
- every face in dist/manifest.json points at an existing license copy with the
  pinned SHA-256 and the expected SPDX identifier;
- the root LICENSE names every upstream repository and pinned commit.

Usage: python3 tools/check_licenses.py
"""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED_TEXT = {
    "OFL-1.1": ["SIL OPEN FONT LICENSE", "Version 1.1", "Reserved Font Name", "TERMINATION"],
    "Bitstream-Vera": ["Bitstream Vera Fonts Copyright", "Arev Fonts Copyright", "renamed to names not containing"],
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    sources = json.loads((ROOT / "sources.json").read_text())
    manifest = json.loads((ROOT / "dist" / "manifest.json").read_text())
    root_license = (ROOT / "LICENSE").read_text()
    errors: list[str] = []
    rows = [r for key in ("metric_packs", "substitute_packs", "fallback_packs", "base_packs") for r in sources[key]]

    checked: set[str] = set()
    for row in rows:
        upstream = ROOT / row["upstream_license_path"]
        dist = ROOT / row["dist_license_path"]
        if not upstream.exists():
            errors.append(f"missing upstream license {row['upstream_license_path']}")
            continue
        if sha256(upstream) != row["license_sha256"]:
            errors.append(f"upstream license hash mismatch {row['upstream_license_path']}")
        if not dist.exists() or dist.read_bytes() != upstream.read_bytes():
            errors.append(f"dist license {row['dist_license_path']} differs from {row['upstream_license_path']}")
        if row["dist_license_path"] not in checked:
            checked.add(row["dist_license_path"])
            text = upstream.read_text(encoding="utf-8", errors="replace")
            for needle in REQUIRED_TEXT[row["license_spdx"]]:
                if needle.lower() not in text.lower():
                    errors.append(f"{row['upstream_license_path']} lacks {needle!r} ({row['license_spdx']})")
        for needle in (row["upstream_repository"], row["upstream_commit"]):
            if needle not in root_license:
                errors.append(f"root LICENSE does not mention {needle} ({row['pack']})")

    by_pack = {row["pack"]: row for row in rows}
    for face in manifest["faces"]:
        row = by_pack.get(face["pack"])
        lic = face["license"]
        if row is None:
            errors.append(f"manifest face {face['pack']} missing from sources.json")
            continue
        path = ROOT / lic["file"]
        if lic["file"] != row["dist_license_path"] or lic["spdx"] != row["license_spdx"]:
            errors.append(f"manifest license fields stale for {face['pack']}")
        if not path.exists() or sha256(path) != lic["sha256"]:
            errors.append(f"manifest license {lic['file']} missing or hash mismatch for {face['pack']}")
    if len(manifest["faces"]) != len(rows):
        errors.append("manifest face count differs from sources.json")

    if errors:
        raise SystemExit("License check failed:\n  " + "\n  ".join(errors))
    print(f"License check: {len(rows)} faces, {len(checked)} license files; all present and pinned.")


if __name__ == "__main__":
    main()
