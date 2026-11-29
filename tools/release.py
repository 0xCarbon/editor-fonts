#!/usr/bin/env python3
"""Create the reproducible release tarball and its SHA-256 file.

The archive `editor-fonts-<version>.tar.gz` holds `dist/` (TTF, WOFF2,
license copies and manifest.json), `LICENSE`, `README.md`, `CHANGELOG.md` and
`sources.json` under an `editor-fonts-<version>/` prefix. Entries are sorted
and normalized (owner 0:0, fixed mode, mtime from the HEAD commit), and the
gzip header carries no timestamp, so the same commit always yields the same
bytes.

Usage:
  python3 tools/release.py --out <dir> [--tag vX.Y.Z]

With --tag, the tag must equal "v" + sources.json "release". Writes
<dir>/editor-fonts-<version>.tar.gz, <dir>/editor-fonts-<version>.tar.gz.sha256
and <dir>/notes.md (CHANGELOG section plus checksum).
"""

import argparse
import gzip
import hashlib
import io
import json
import re
import subprocess
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOP_LEVEL = ("LICENSE", "README.md", "CHANGELOG.md", "sources.json")


def commit_time() -> int:
    out = subprocess.run(
        ["git", "-C", str(ROOT), "log", "-1", "--format=%ct", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    )
    return int(out.stdout.strip())


def changelog_section(version: str) -> str:
    text = (ROOT / "CHANGELOG.md").read_text()
    match = re.search(rf"^## \[?{re.escape(version)}\]?.*?$(.*?)(?=^## |\Z)", text, re.M | re.S)
    assert match, f"CHANGELOG.md has no section for {version}"
    return match.group(1).strip()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--tag")
    args = parser.parse_args()

    sources = json.loads((ROOT / "sources.json").read_text())
    manifest = json.loads((ROOT / "dist" / "manifest.json").read_text())
    version = sources["release"]
    assert manifest["version"] == version, "dist/manifest.json version differs from sources.json"
    if args.tag is not None:
        assert args.tag == f"v{version}", f"tag {args.tag} does not match release v{version}"

    files = [ROOT / name for name in TOP_LEVEL]
    files += sorted(p for p in (ROOT / "dist").rglob("*") if p.is_file())
    mtime = commit_time()
    prefix = f"editor-fonts-{version}"

    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w", format=tarfile.PAX_FORMAT) as tar:
        for path in sorted(files, key=lambda p: p.relative_to(ROOT).as_posix()):
            data = path.read_bytes()
            info = tarfile.TarInfo(f"{prefix}/{path.relative_to(ROOT).as_posix()}")
            info.size = len(data)
            info.mtime = mtime
            info.mode = 0o644
            info.uid = info.gid = 0
            info.uname = info.gname = ""
            tar.addfile(info, io.BytesIO(data))

    compressed = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=compressed, mtime=0, compresslevel=9) as gz:
        gz.write(raw.getvalue())
    archive = compressed.getvalue()
    digest = hashlib.sha256(archive).hexdigest()

    args.out.mkdir(parents=True, exist_ok=True)
    name = f"{prefix}.tar.gz"
    (args.out / name).write_bytes(archive)
    (args.out / f"{name}.sha256").write_text(f"{digest}  {name}\n")
    notes = (
        f"{changelog_section(version)}\n\n"
        f"### Release asset\n\n"
        f"`{name}` ({len(archive):,} bytes)\n\n"
        f"SHA-256: `{digest}`\n\n"
        f"Contents: `dist/` (TTF, WOFF2, per-family licenses, `manifest.json`), "
        f"`LICENSE`, `README.md`, `CHANGELOG.md`, `sources.json`.\n"
    )
    (args.out / "notes.md").write_text(notes)
    print(f"{name} {len(archive)} bytes sha256={digest} ({len(files)} files)")


if __name__ == "__main__":
    main()
