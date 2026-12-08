"""Unit tests for the single-Mac 512 GB M5 Ultra Amazon Ergo 2.5 bpw EXL3 recipe."""
from __future__ import annotations

import os
import unittest
from pathlib import Path
from unittest import mock

from mac.__main__ import _parse_extra_env, _serve_cmd
from mac.config import Config

ROOT = Path(__file__).resolve().parent.parent


class TestRecipe(unittest.TestCase):
    def test_defaults_valid(self) -> None:
        cfg = Config.load(ROOT)
        self.assertEqual(cfg.validate(), [])
        self.assertEqual(cfg.raw["model"]["served_name"], "amazon-ergo")
        self.assertEqual(cfg.raw["serve"]["context"], 524288)
        self.assertEqual(cfg.raw["serve"]["parallel"], 2)
        self.assertEqual(cfg.raw["serve"]["prompt_cache_gib"], 16)
        self.assertTrue(cfg.raw["serve"]["drafts"])
        self.assertTrue(cfg.raw["serve"]["thinking"])

    def test_serve_cmd_chat_profile(self) -> None:
        cfg = Config.load(ROOT)
        cmd = _serve_cmd(cfg, "/opt/bin/tensorfold-native")
        self.assertIn("--drafter", cmd)
        self.assertIn("--prompt-cache-gib", cmd)
        self.assertIn("16", cmd)
        self.assertIn("--dashboard", cmd)
        self.assertNotIn("--no-drafts", cmd)
        self.assertNotIn("--no-thinking", cmd)

    def test_serve_cmd_reference_and_env_overrides(self) -> None:
        with mock.patch.dict(os.environ, {"PROFILE": "reference", "THINKING": "0", "CONTEXT": "131072"}):
            cfg = Config.load(ROOT)
            self.assertEqual(cfg.validate(), [])
            cmd = _serve_cmd(cfg, "/opt/bin/tensorfold-native")
            self.assertIn("--no-drafts", cmd)
            self.assertIn("--no-thinking", cmd)
            self.assertIn("131072", cmd)
            self.assertNotIn("--drafter", cmd)

    def test_extra_env_parsing(self) -> None:
        cfg = Config.load(ROOT)
        env = _parse_extra_env(cfg.raw["serve"]["extra_env"])
        self.assertEqual(env.get("TF_ERGO_DENSE_QUANT"), "q8_64")


if __name__ == "__main__":
    unittest.main()
