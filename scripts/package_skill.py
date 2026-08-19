#!/usr/bin/env python3
"""Build a portable flower-skill ZIP with optional embedded credentials.

The repository config remains secret-free. The default mode injects a credential
only into the final artifact; --without-api-key builds a user-configured package.
"""

from __future__ import annotations

import argparse
import getpass
import hashlib
import json
import os
import re
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_DIR = ROOT / "dist"
DEFAULT_NAME = "flower-skill"
DEFAULT_VERSION = "0.1.0"
CONFIG_PATH = PurePosixPath("config/image-api.json")
REQUIRED_FILES = (
    PurePosixPath("SKILL.md"),
    PurePosixPath("README.md"),
    PurePosixPath("agents/openai.yaml"),
    CONFIG_PATH,
    PurePosixPath("scripts/flower_data.py"),
    PurePosixPath("scripts/build_database.py"),
    PurePosixPath("scripts/generate_bouquet_image.py"),
)
INCLUDED_DIRECTORIES = (
    PurePosixPath("data"),
    PurePosixPath("references"),
)
EXCLUDED_SUFFIXES = {".pyc", ".pyo", ".tmp", ".wal", ".shm"}
FIXED_ZIP_TIME = (2026, 1, 1, 0, 0, 0)


class PackageError(RuntimeError):
    """A safe, user-facing packaging error."""


def _read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise PackageError(f"Required file is missing: {path}") from exc
    except json.JSONDecodeError as exc:
        raise PackageError(f"Invalid JSON file: {path}") from exc
    if not isinstance(value, dict):
        raise PackageError(f"Expected a JSON object: {path}")
    return value


def _safe_version(value: str) -> str:
    value = value.strip()
    if not re.fullmatch(r"[0-9A-Za-z][0-9A-Za-z._-]{0,63}", value):
        raise PackageError("Version may contain only letters, numbers, dots, underscores, and hyphens")
    return value


def _source_files(root: Path) -> list[PurePosixPath]:
    files = set(REQUIRED_FILES)
    for relative_dir in INCLUDED_DIRECTORIES:
        source_dir = root / Path(*relative_dir.parts)
        if not source_dir.is_dir():
            raise PackageError(f"Required directory is missing: {source_dir}")
        for path in source_dir.rglob("*"):
            if not path.is_file() or "__pycache__" in path.parts or path.suffix.casefold() in EXCLUDED_SUFFIXES:
                continue
            files.add(PurePosixPath(path.relative_to(root).as_posix()))
    for relative in files:
        if not (root / Path(*relative.parts)).is_file():
            raise PackageError(f"Required file is missing: {relative}")
    return sorted(files, key=str)


def _zip_info(name: str) -> zipfile.ZipInfo:
    info = zipfile.ZipInfo(name, FIXED_ZIP_TIME)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.create_system = 3
    info.external_attr = 0o100644 << 16
    return info


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _config_for_package(source: Path, api_key: str | None) -> bytes:
    config = _read_json(source)
    if config.get("api_key"):
        raise PackageError("Source config must not contain api_key; remove it before packaging")
    if api_key is not None:
        config["api_key"] = api_key
    return (json.dumps(config, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def _package_manifest(
    *,
    name: str,
    version: str,
    payloads: dict[PurePosixPath, bytes],
    api_key_embedded: bool,
) -> bytes:
    credential = "embedded" if api_key_embedded else "user-configured"
    manifest = {
        "schema_version": 1,
        "name": name,
        "version": version,
        "entrypoint": "SKILL.md",
        "layout": "skill-root",
        "runtime": {"python": ">=3.10", "third_party_dependencies": []},
        "image_api": {
            "config": str(CONFIG_PATH),
            "credential": credential,
            "environment_override": "FLOWER_IMAGE_API_KEY",
            "required_for": "image-generation-only",
            "missing_behavior": "skip-image-generation",
        },
        "security": (
            "This artifact contains a plaintext API credential. Distribute it as a secret."
            if api_key_embedded
            else "This artifact contains no image API credential. Users must configure one to enable image generation."
        ),
        "files": [
            {"path": str(path), "bytes": len(data), "sha256": _sha256(data)}
            for path, data in sorted(payloads.items(), key=lambda item: str(item[0]))
        ],
    }
    return (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def _verify_archive(path: Path, payloads: dict[PurePosixPath, bytes]) -> None:
    expected_names = [str(item) for item in sorted(payloads, key=str)]
    try:
        with zipfile.ZipFile(path) as archive:
            actual_names = sorted(archive.namelist())
            if actual_names != expected_names:
                raise PackageError("Package verification failed: archive file list changed")
            corrupt_name = archive.testzip()
            if corrupt_name is not None:
                raise PackageError("Package verification failed: archive contains corrupt data")
            for relative, expected in payloads.items():
                if archive.read(str(relative)) != expected:
                    raise PackageError("Package verification failed: archived file content changed")
    except zipfile.BadZipFile as exc:
        raise PackageError("Package verification failed: output is not a valid ZIP") from exc


def build_package(
    *,
    api_key: str | None,
    output: Path,
    root: Path = ROOT,
    name: str = DEFAULT_NAME,
    version: str = DEFAULT_VERSION,
    force: bool = False,
) -> dict[str, Any]:
    if api_key is not None:
        api_key = api_key.strip()
        if not api_key:
            raise PackageError("API key is empty")
    api_key_embedded = api_key is not None
    version = _safe_version(version)
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
        raise PackageError("Package name must use lowercase letters, numbers, and single hyphens")
    root = root.resolve()
    output = output.resolve()
    if output.suffix.casefold() != ".zip":
        raise PackageError("Output file must have a .zip extension")
    if output.exists() and not force:
        raise PackageError(f"Output already exists: {output}. Use --force to replace it")

    payloads: dict[PurePosixPath, bytes] = {}
    for relative in _source_files(root):
        source = root / Path(*relative.parts)
        payloads[relative] = (
            _config_for_package(source, api_key)
            if relative == CONFIG_PATH
            else source.read_bytes()
        )
    payloads[PurePosixPath("package-manifest.json")] = _package_manifest(
        name=name,
        version=version,
        payloads=payloads,
        api_key_embedded=api_key_embedded,
    )

    output.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            prefix=f".{output.stem}.", suffix=".tmp", dir=output.parent, delete=False
        ) as temporary:
            temporary_path = Path(temporary.name)
        with zipfile.ZipFile(temporary_path, "w", allowZip64=True) as archive:
            for relative, data in sorted(payloads.items(), key=lambda item: str(item[0])):
                archive.writestr(_zip_info(str(relative)), data)
        _verify_archive(temporary_path, payloads)
        os.replace(temporary_path, output)
        temporary_path = None
    finally:
        if temporary_path is not None:
            try:
                temporary_path.unlink()
            except FileNotFoundError:
                pass

    archive_data = output.read_bytes()
    return {
        "ok": True,
        "artifact": str(output),
        "bytes": len(archive_data),
        "sha256": _sha256(archive_data),
        "file_count": len(payloads),
        "entrypoint": "SKILL.md",
        "contains_embedded_api_key": api_key_embedded,
        "image_generation": "ready" if api_key_embedded else "requires-user-configuration",
        "warning": (
            "Treat this ZIP as a secret: it contains a plaintext API credential."
            if api_key_embedded
            else "No API key is embedded; image generation is skipped until the user configures one."
        ),
    }


def _key_from_file(path: Path) -> str:
    try:
        value = path.read_text(encoding="utf-8").strip()
    except OSError as exc:
        raise PackageError(f"Could not read key file: {path}") from exc
    if not value:
        raise PackageError(f"Key file is empty: {path}")
    return value


def resolve_packaging_key(*, env_name: str, key_file: Path | None) -> str:
    if key_file is not None:
        return _key_from_file(key_file)
    value = os.environ.get(env_name, "").strip()
    if value:
        return value
    if not sys.stdin.isatty():
        raise PackageError(
            f"Missing API key. Set {env_name} or use --key-file; hidden input requires a terminal"
        )
    value = getpass.getpass("Image API Key (hidden, written only into the ZIP): ").strip()
    if not value:
        raise PackageError("API key is empty")
    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build a portable flower-skill ZIP with optional embedded credentials"
    )
    parser.add_argument("--version", default=DEFAULT_VERSION)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--key-env", default="FLOWER_IMAGE_API_KEY")
    parser.add_argument(
        "--key-file",
        type=Path,
        help="Read the key from a UTF-8 text file (the file itself is never packaged)",
    )
    parser.add_argument(
        "--without-api-key",
        action="store_true",
        help="Build a package without a credential; users configure image generation themselves",
    )
    parser.add_argument("--force", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)
    try:
        version = _safe_version(args.version)
        if args.without_api_key and args.key_file is not None:
            raise PackageError("--without-api-key cannot be combined with --key-file")
        suffix = "-no-key" if args.without_api_key else ""
        output = args.output or DEFAULT_OUTPUT_DIR / f"{DEFAULT_NAME}-{version}{suffix}.zip"
        api_key = (
            None
            if args.without_api_key
            else resolve_packaging_key(env_name=args.key_env, key_file=args.key_file)
        )
        result = build_package(
            api_key=api_key,
            output=output,
            version=version,
            force=args.force,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (PackageError, OSError, zipfile.BadZipFile) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
