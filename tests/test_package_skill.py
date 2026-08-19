import json
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import package_skill  # noqa: E402


class PackageSkillTests(unittest.TestCase):
    def test_package_has_root_entrypoint_and_embedded_key(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "flower-skill.zip"
            result = package_skill.build_package(api_key="test-packaged-key", output=output)

            self.assertTrue(result["ok"])
            self.assertTrue(result["contains_embedded_api_key"])
            with zipfile.ZipFile(output) as archive:
                names = set(archive.namelist())
                self.assertIn("SKILL.md", names)
                self.assertIn("package-manifest.json", names)
                self.assertIn("data/flower_meanings.sqlite", names)
                self.assertIn("scripts/generate_bouquet_image.py", names)
                self.assertNotIn("tests/test_image_api.py", names)
                config = json.loads(archive.read("config/image-api.json"))
                manifest = json.loads(archive.read("package-manifest.json"))

            self.assertEqual(config["api_key"], "test-packaged-key")
            self.assertEqual(manifest["entrypoint"], "SKILL.md")
            self.assertEqual(manifest["image_api"]["credential"], "embedded")

    def test_source_config_is_never_modified(self):
        source = ROOT / "config" / "image-api.json"
        before = source.read_bytes()
        with tempfile.TemporaryDirectory() as temp_dir:
            package_skill.build_package(
                api_key="test-packaged-key", output=Path(temp_dir) / "flower-skill.zip"
            )
        self.assertEqual(source.read_bytes(), before)
        self.assertNotIn("api_key", json.loads(before))

    def test_existing_artifact_requires_force(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "flower-skill.zip"
            output.write_bytes(b"keep-me")
            with self.assertRaises(package_skill.PackageError):
                package_skill.build_package(api_key="test-packaged-key", output=output)
            self.assertEqual(output.read_bytes(), b"keep-me")

    def test_packaging_key_uses_environment_without_logging_it(self):
        with mock.patch.dict(os.environ, {"FLOWER_IMAGE_API_KEY": "environment-key"}, clear=True):
            self.assertEqual(
                package_skill.resolve_packaging_key(
                    env_name="FLOWER_IMAGE_API_KEY", key_file=None
                ),
                "environment-key",
            )


if __name__ == "__main__":
    unittest.main()
