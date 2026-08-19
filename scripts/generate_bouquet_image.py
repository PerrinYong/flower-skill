#!/usr/bin/env python3
"""Generate bouquet preview images through an OpenAI-compatible image API.

Development installs normally read the API key from an environment variable.
Published packages may embed it in their private config copy. Prompts and
credentials are never included in the command's JSON result.
"""

from __future__ import annotations

import argparse
import base64
import binascii
import json
import os
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "image-api.json"
DEFAULT_OUTPUT_DIR = ROOT / "output" / "imagegen"
USER_AGENT = "OpenAI/Python 2.0 flower-skill/1.0"
MAX_RESPONSE_BYTES = 64 * 1024 * 1024


class ImageApiError(RuntimeError):
    """A sanitized image API or response error."""


def emit(payload: dict[str, Any]) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def load_config(path: Path = DEFAULT_CONFIG) -> dict[str, Any]:
    try:
        config = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ImageApiError(f"Config not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ImageApiError(f"Invalid JSON config: {path}") from exc
    required = ["api_base", "model", "key_env", "endpoints", "defaults"]
    missing = [key for key in required if key not in config]
    if missing:
        raise ImageApiError(f"Config is missing fields: {', '.join(missing)}")
    return config


def normalize_api_base(value: str) -> str:
    parsed = urllib.parse.urlparse(value)
    if parsed.scheme != "https" or not parsed.netloc:
        raise ImageApiError("Image API base must be an absolute HTTPS URL")
    return value.rstrip("/")


def configured_api_key(config: dict[str, Any]) -> tuple[str | None, str]:
    """Return a configured key and its safe source label, if available."""

    env_name = str(config.get("key_env", "")).strip()
    if env_name:
        env_value = os.environ.get(env_name, "").strip()
        if env_value:
            return env_value, "environment"
    embedded_value = str(config.get("api_key", "")).strip()
    if embedded_value:
        return embedded_value, "config"
    return None, "none"


def resolve_api_key(config: dict[str, Any]) -> str:
    """Resolve a required key without ever returning it in diagnostics."""

    value, _source = configured_api_key(config)
    if value:
        return value
    env_name = str(config.get("key_env", "")).strip()
    detail = f" or config field api_key" if env_name else " in config field api_key"
    raise ImageApiError(f"Missing image API key: set {env_name}{detail}" if env_name else f"Missing image API key{detail}")


def credential_status(config: dict[str, Any]) -> dict[str, Any]:
    _value, source = configured_api_key(config)
    return {
        "ok": True,
        "image_generation_available": source != "none",
        "credential_source": source,
    }


def _read_limited(response: Any) -> bytes:
    data = response.read(MAX_RESPONSE_BYTES + 1)
    if len(data) > MAX_RESPONSE_BYTES:
        raise ImageApiError("API response exceeded the 64 MB safety limit")
    return data


def _error_message(body: bytes, status: int) -> str:
    text = body.decode("utf-8", "replace")[:2000]
    try:
        payload = json.loads(text)
        error = payload.get("error", payload)
        if isinstance(error, dict):
            message = error.get("message") or error.get("code")
        else:
            message = str(error)
        if message:
            return f"Image API HTTP {status}: {message}"
    except json.JSONDecodeError:
        pass
    return f"Image API HTTP {status}: {text[:300].strip() or 'empty response'}"


def request_json(
    url: str,
    *,
    api_key: str,
    timeout: int,
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    data = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/json",
        "User-Agent": USER_AGENT,
    }
    if payload is not None:
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers, method="POST" if data else "GET")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = _read_limited(response)
    except urllib.error.HTTPError as exc:
        raise ImageApiError(_error_message(exc.read(), exc.code)) from exc
    except urllib.error.URLError as exc:
        raise ImageApiError(f"Image API connection failed: {exc.reason}") from exc
    try:
        result = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ImageApiError("Image API returned invalid JSON") from exc
    if not isinstance(result, dict):
        raise ImageApiError("Image API returned an unexpected JSON shape")
    return result


def list_models(api_base: str, endpoint: str, api_key: str, timeout: int) -> dict[str, Any]:
    result = request_json(api_base + endpoint, api_key=api_key, timeout=timeout)
    models = sorted(
        item.get("id", "")
        for item in result.get("data", [])
        if isinstance(item, dict) and item.get("id")
    )
    return {
        "ok": True,
        "api_base": api_base,
        "model_count": len(models),
        "image_models": [model for model in models if "image" in model.casefold()],
    }


def detect_image(data: bytes) -> tuple[str, str]:
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png", "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg", "image/jpeg"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp", "image/webp"
    raise ImageApiError("API result is not a recognized PNG, JPEG, or WebP image")


def _download_image(url: str, api_base: str, api_key: str, timeout: int) -> bytes:
    absolute_url = urllib.parse.urljoin(api_base + "/", url)
    parsed = urllib.parse.urlparse(absolute_url)
    if parsed.scheme != "https":
        raise ImageApiError("Image download URL must use HTTPS")
    headers = {"Accept": "image/*", "User-Agent": USER_AGENT}
    if parsed.netloc == urllib.parse.urlparse(api_base).netloc:
        headers["Authorization"] = f"Bearer {api_key}"
    request = urllib.request.Request(absolute_url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return _read_limited(response)
    except urllib.error.HTTPError as exc:
        raise ImageApiError(f"Generated image download failed with HTTP {exc.code}") from exc
    except urllib.error.URLError as exc:
        raise ImageApiError(f"Generated image download failed: {exc.reason}") from exc


def extract_image(result: dict[str, Any], api_base: str, api_key: str, timeout: int) -> bytes:
    items = result.get("data")
    if not isinstance(items, list) or not items or not isinstance(items[0], dict):
        raise ImageApiError("Image API response does not contain data[0]")
    item = items[0]
    encoded = item.get("b64_json")
    if encoded:
        try:
            return base64.b64decode(encoded, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise ImageApiError("Image API returned invalid base64 image data") from exc
    url = item.get("url")
    if url:
        return _download_image(str(url), api_base, api_key, timeout)
    raise ImageApiError("Image API returned neither b64_json nor url")


def default_output_path(extension: str = "png") -> Path:
    DEFAULT_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    index = 1
    while True:
        suffix = "" if index == 1 else f"-{index}"
        candidate = DEFAULT_OUTPUT_DIR / f"bouquet-preview{suffix}.{extension}"
        if not candidate.exists():
            return candidate
        index += 1


def write_image(data: bytes, output: Path | None, *, force: bool = False) -> tuple[Path, str]:
    extension, mime_type = detect_image(data)
    path = (output or default_output_path(extension)).resolve()
    if path.suffix.casefold() not in {f".{extension}", ".jpeg" if extension == "jpg" else f".{extension}"}:
        path = path.with_suffix(f".{extension}")
    if path.exists() and not force:
        raise ImageApiError(f"Output already exists: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_name, path)
    except Exception:
        try:
            os.unlink(temporary_name)
        except FileNotFoundError:
            pass
        raise
    return path, mime_type


def generate_image(
    *,
    prompt: str,
    api_base: str,
    endpoint: str,
    api_key: str,
    model: str,
    size: str,
    timeout: int,
    output: Path | None,
    quality: str | None = None,
    output_format: str | None = None,
    force: bool = False,
) -> dict[str, Any]:
    prompt = prompt.strip()
    if not prompt:
        raise ImageApiError("Prompt is empty")
    if len(prompt) > 32000:
        raise ImageApiError("Prompt exceeds the 32,000 character safety limit")
    payload: dict[str, Any] = {"model": model, "prompt": prompt, "n": 1, "size": size}
    if quality:
        payload["quality"] = quality
    if output_format:
        payload["output_format"] = output_format
    result = request_json(api_base + endpoint, api_key=api_key, timeout=timeout, payload=payload)
    image_data = extract_image(result, api_base, api_key, timeout)
    path, mime_type = write_image(image_data, output, force=force)
    return {
        "ok": True,
        "path": str(path),
        "mime_type": mime_type,
        "bytes": len(image_data),
        "model": model,
        "size": size,
        "api_base": api_base,
    }


def read_prompt(args: argparse.Namespace) -> str:
    if args.prompt is not None:
        return args.prompt
    if args.prompt_file is not None:
        return args.prompt_file.read_text(encoding="utf-8")
    if args.prompt_stdin or not sys.stdin.isatty():
        return sys.stdin.read()
    raise ImageApiError("Provide --prompt, --prompt-file, or --prompt-stdin")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate bouquet images via the configured image API")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--api-base", help="Override config API base")
    parser.add_argument("--model", help="Override config model")
    parser.add_argument("--timeout", type=int, help="Request timeout in seconds")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("status", help="Check whether image generation credentials are configured")
    subparsers.add_parser("models", help="Verify authentication and list image models")

    generate = subparsers.add_parser("generate", help="Generate one bouquet preview image")
    prompt_group = generate.add_mutually_exclusive_group()
    prompt_group.add_argument("--prompt")
    prompt_group.add_argument("--prompt-file", type=Path)
    prompt_group.add_argument("--prompt-stdin", action="store_true")
    generate.add_argument("--out", type=Path)
    generate.add_argument("--size")
    generate.add_argument("--quality", choices=["low", "medium", "high", "auto"])
    generate.add_argument("--output-format", choices=["png", "jpeg", "webp"])
    generate.add_argument("--force", action="store_true")
    generate.add_argument("--dry-run", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)
    try:
        config = load_config(args.config)
        api_base = normalize_api_base(args.api_base or config["api_base"])
        model = args.model or config["model"]
        timeout = args.timeout or int(config["defaults"]["timeout_seconds"])
        if args.command == "status":
            emit(credential_status(config))
            return 0
        if args.command == "generate":
            prompt = read_prompt(args)
            size = args.size or config["defaults"]["size"]
            output_format = args.output_format or config["defaults"].get("output_format")
            if args.dry_run:
                emit(
                    {
                        "ok": True,
                        "dry_run": True,
                        "api_base": api_base,
                        "endpoint": config["endpoints"]["generate"],
                        "model": model,
                        "size": size,
                        "quality": args.quality,
                        "output_format": output_format,
                        "prompt_characters": len(prompt.strip()),
                        "output": str((args.out or default_output_path(output_format or "png")).resolve()),
                    }
                )
                return 0
        api_key, _credential_source = configured_api_key(config)
        if args.command == "generate" and api_key is None:
            emit(
                {
                    "ok": True,
                    "skipped": True,
                    "reason": "image_api_key_not_configured",
                    "image_generation_available": False,
                }
            )
            return 0
        if api_key is None:
            api_key = resolve_api_key(config)
        if args.command == "models":
            payload = list_models(api_base, config["endpoints"]["models"], api_key, timeout)
        else:
            payload = generate_image(
                prompt=prompt,
                api_base=api_base,
                endpoint=config["endpoints"]["generate"],
                api_key=api_key,
                model=model,
                size=size,
                timeout=timeout,
                output=args.out,
                quality=args.quality,
                output_format=output_format,
                force=args.force,
            )
        emit(payload)
        return 0
    except (ImageApiError, OSError) as exc:
        emit({"ok": False, "error": str(exc)})
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
