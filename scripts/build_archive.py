#!/usr/bin/env python3
"""Build a deterministic skill ZIP from the files listed in skill-manifest.txt.

The archive holds one top-level folder named after the skill, containing only
the skill's own files (no tests, CI or repository metadata), so it can be
unzipped straight into an agent's skills folder. Adapted from the archive
builder in Kaamchor-Solutions/PowerBI-Simulator-Skills.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import os
import stat
import sys
import tempfile
from pathlib import Path, PurePosixPath
from zipfile import ZIP_DEFLATED, BadZipFile, ZipFile, ZipInfo

REPO_ROOT = Path(__file__).resolve().parents[1]
SKILL_NAME = "spss-simulator"
# Manifest paths are relative to the repository root; this prefix is removed
# from each path inside the archive.
STRIP_PREFIX = ""
SKILL_MANIFEST = "skill-manifest.txt"
DEFAULT_OUTPUT = REPO_ROOT / "dist" / f"{SKILL_NAME}.zip"
EXCLUDED_DIRECTORIES = {".git", ".github", ".pytest_cache", "__pycache__", ".venv", "venv", "tests"}
EXCLUDED_SUFFIXES = {".pyc", ".pyo"}
FIXED_TIMESTAMP = (2026, 1, 1, 0, 0, 0)


def _is_within(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def _source_files(
    source_root: Path,
    manifest_name: str = SKILL_MANIFEST,
    strip_prefix: str = STRIP_PREFIX,
) -> tuple[Path, list[tuple[Path, PurePosixPath]]]:
    root = Path(source_root).expanduser().resolve()
    if not root.is_dir():
        raise ValueError(f"Source root is not a directory: {root}")
    manifest_path = root / manifest_name
    if manifest_path.is_symlink() or not manifest_path.is_file():
        raise ValueError(f"Required skill manifest is missing or not a regular file: {manifest_path}")

    files: list[tuple[Path, PurePosixPath]] = []
    seen: set[str] = set()
    for line_number, raw_line in enumerate(manifest_path.read_text(encoding="utf-8").splitlines(), start=1):
        entry = raw_line.strip()
        if not entry or entry.startswith("#"):
            continue
        if entry != raw_line or "\\" in entry or "\x00" in entry:
            raise ValueError(f"Invalid manifest entry on line {line_number}: {raw_line!r}")
        relative = PurePosixPath(entry)
        if (
            relative.is_absolute()
            or relative.as_posix() != entry
            or any(part in {"", ".", ".."} for part in relative.parts)
        ):
            raise ValueError(f"Unsafe manifest path on line {line_number}: {entry!r}")
        if entry in seen:
            raise ValueError(f"Duplicate manifest path on line {line_number}: {entry!r}")
        seen.add(entry)
        if any(part in EXCLUDED_DIRECTORIES for part in relative.parts):
            raise ValueError(f"Manifest includes a non-skill directory: {entry!r}")
        if relative.suffix.lower() in EXCLUDED_SUFFIXES:
            raise ValueError(f"Manifest includes a compiled file: {entry!r}")
        if strip_prefix and entry.startswith(strip_prefix):
            archive_path = PurePosixPath(entry[len(strip_prefix):])
        elif strip_prefix and len(relative.parts) == 1:
            # A top-level file such as LICENSE goes at the root of the skill folder.
            archive_path = relative
        elif strip_prefix:
            raise ValueError(f"Manifest path is outside {strip_prefix!r}: {entry!r}")
        else:
            archive_path = relative

        path = root
        for part in relative.parts:
            path = path / part
            if path.is_symlink():
                raise ValueError(f"Refusing to archive a symlink: {path}")
        try:
            resolved = path.resolve(strict=True)
        except FileNotFoundError as exc:
            raise ValueError(f"Manifest file does not exist: {entry!r}") from exc
        if not _is_within(resolved, root):
            raise ValueError(f"Manifest path resolves outside the source root: {entry!r}")
        if not path.is_file():
            raise ValueError(f"Manifest path is not a regular file: {entry!r}")
        files.append((path, archive_path))

    if not any(archive_path.as_posix() == "SKILL.md" for _, archive_path in files):
        raise ValueError("The skill manifest must list SKILL.md")
    files.sort(key=lambda item: item[1].as_posix())
    return root, files


def build_archive_bytes(
    source_root: Path = REPO_ROOT,
    *,
    skill_name: str = SKILL_NAME,
    manifest_name: str = SKILL_MANIFEST,
    strip_prefix: str = STRIP_PREFIX,
) -> tuple[bytes, int]:
    """Return normalized ZIP bytes and the number of included regular files."""
    _, files = _source_files(source_root, manifest_name, strip_prefix)
    buffer = io.BytesIO()
    with ZipFile(buffer, mode="w", compression=ZIP_DEFLATED, compresslevel=9, strict_timestamps=True) as archive:
        root_info = ZipInfo(f"{skill_name}/", FIXED_TIMESTAMP)
        root_info.external_attr = (stat.S_IFDIR | 0o755) << 16
        root_info.compress_type = ZIP_DEFLATED
        archive.writestr(root_info, b"")
        for path, relative in files:
            info = ZipInfo(f"{skill_name}/{relative.as_posix()}", FIXED_TIMESTAMP)
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            info.compress_type = ZIP_DEFLATED
            archive.writestr(info, path.read_bytes())
    return buffer.getvalue(), len(files)


def write_archive(destination: Path, source_root: Path = REPO_ROOT, *, verify_reproducible: bool = False) -> tuple[int, str]:
    """Atomically write the skill ZIP, optionally comparing two fresh builds."""
    target = Path(destination).expanduser().resolve()
    payload, file_count = build_archive_bytes(source_root)
    if verify_reproducible:
        repeated, repeated_count = build_archive_bytes(source_root)
        if file_count != repeated_count or payload != repeated:
            raise RuntimeError("Two archive builds were not byte-identical")

    target.parent.mkdir(parents=True, exist_ok=True)
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(mode="wb", dir=target.parent, prefix=f".{target.name}.", suffix=".tmp", delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, target)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)

    with ZipFile(target, "r") as archive:
        corrupt_entry = archive.testzip()
        if corrupt_entry is not None:
            raise BadZipFile(f"Archive verification failed at {corrupt_entry}")
    return file_count, hashlib.sha256(payload).hexdigest()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help=f"Destination ZIP (default: dist/{SKILL_NAME}.zip)")
    parser.add_argument("--verify-reproducible", action="store_true", help="Build twice and require identical ZIP bytes before writing")
    args = parser.parse_args(argv)
    try:
        file_count, digest = write_archive(args.output, verify_reproducible=args.verify_reproducible)
    except (BadZipFile, OSError, RuntimeError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    print(f"Wrote {file_count} files to {args.output.expanduser().resolve()}")
    print(f"SHA-256: {digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
