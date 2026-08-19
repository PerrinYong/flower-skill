import base64
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import generate_bouquet_image as image_api  # noqa: E402


PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"test-image"


class FakeResponse:
    def __init__(self, body, status=200):
        self.body = body
        self.status = status

    def read(self, _limit=-1):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


class ImageApiTests(unittest.TestCase):
    def test_config_has_no_secret(self):
        config = image_api.load_config()
        self.assertEqual(config["model"], "gpt-image-2")
        self.assertEqual(config["key_env"], "FLOWER_IMAGE_API_KEY")
        serialized = json.dumps(config)
        self.assertNotIn("sk-", serialized)

    def test_key_resolution_requires_environment_or_config(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(image_api.ImageApiError):
                image_api.resolve_api_key({"key_env": "FLOWER_IMAGE_API_KEY"})

    def test_environment_key_takes_precedence_over_packaged_key(self):
        with mock.patch.dict(os.environ, {"FLOWER_IMAGE_API_KEY": "secret-value"}, clear=True):
            self.assertEqual(
                image_api.resolve_api_key(
                    {"key_env": "FLOWER_IMAGE_API_KEY", "api_key": "packaged-value"}
                ),
                "secret-value",
            )

    def test_packaged_key_is_used_without_environment(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(
                image_api.resolve_api_key(
                    {"key_env": "FLOWER_IMAGE_API_KEY", "api_key": "packaged-value"}
                ),
                "packaged-value",
            )

    def test_credential_status_reports_optional_image_generation(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            status = image_api.credential_status({"key_env": "FLOWER_IMAGE_API_KEY"})
        self.assertTrue(status["ok"])
        self.assertFalse(status["image_generation_available"])
        self.assertEqual(status["credential_source"], "none")

    def test_generate_without_key_is_skipped_without_network_request(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "bouquet.png"
            stdout = io.StringIO()
            with mock.patch.dict(os.environ, {}, clear=True), mock.patch.object(
                image_api, "request_json"
            ) as request, contextlib.redirect_stdout(stdout):
                exit_code = image_api.main(
                    ["generate", "--prompt", "bouquet prompt", "--out", str(output)]
                )
            payload = json.loads(stdout.getvalue())
        self.assertEqual(exit_code, 0)
        self.assertTrue(payload["skipped"])
        self.assertEqual(payload["reason"], "image_api_key_not_configured")
        self.assertFalse(output.exists())
        request.assert_not_called()

    def test_model_request_sets_compatible_user_agent(self):
        response = {"data": [{"id": "gpt-image-2"}, {"id": "text-model"}]}
        with mock.patch(
            "urllib.request.urlopen",
            return_value=FakeResponse(json.dumps(response).encode("utf-8")),
        ) as opener:
            result = image_api.list_models("https://example.test", "/v1/models", "secret", 10)
        request = opener.call_args.args[0]
        self.assertEqual(request.get_header("User-agent"), image_api.USER_AGENT)
        self.assertEqual(result["image_models"], ["gpt-image-2"])

    def test_base64_generation_writes_image_without_returning_prompt(self):
        response = {"data": [{"b64_json": base64.b64encode(PNG_BYTES).decode("ascii")}]}
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "bouquet.png"
            with mock.patch.object(image_api, "request_json", return_value=response):
                result = image_api.generate_image(
                    prompt="private bouquet prompt",
                    api_base="https://example.test",
                    endpoint="/v1/images/generations",
                    api_key="secret",
                    model="gpt-image-2",
                    size="1024x1024",
                    timeout=10,
                    output=output,
                )
            self.assertEqual(output.read_bytes(), PNG_BYTES)
            self.assertNotIn("prompt", result)
            self.assertNotIn("secret", json.dumps(result))

    def test_url_generation_downloads_image(self):
        response = {"data": [{"url": "https://cdn.example.test/result.png"}]}
        with mock.patch("urllib.request.urlopen", return_value=FakeResponse(PNG_BYTES)):
            data = image_api.extract_image(response, "https://example.test", "secret", 10)
        self.assertEqual(data, PNG_BYTES)

    def test_existing_output_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "bouquet.png"
            output.write_bytes(b"existing")
            with self.assertRaises(image_api.ImageApiError):
                image_api.write_image(PNG_BYTES, output)
            self.assertEqual(output.read_bytes(), b"existing")

    def test_unrecognized_image_is_rejected(self):
        with self.assertRaises(image_api.ImageApiError):
            image_api.detect_image(b"not-an-image")


if __name__ == "__main__":
    unittest.main()
