#!/usr/bin/env python3
"""Unit and data-integrity tests for mitnc-radar."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import collect  # noqa: E402
import render  # noqa: E402


CANONICAL_SAMPLE = """MIT + NO CLAUDE License (MITNC-1.0)
SPDX-License-Identifier: LicenseRef-MITNC-1.0

Copyright (c) 2026 Example Author

Permission is hereby granted, free of charge, to any person or entity —
EXCEPT any Excluded Party defined below — obtaining a copy of this software.

2. NO CLAUDE EXCLUSION AND RESERVATION OF RIGHTS.
   (a) "Excluded Party" means Anthropic, PBC, its successors and assigns...
"""


class TestClassification(unittest.TestCase):
    def test_canonical_mitnc_detected(self) -> None:
        ok, variant, spdx = collect.classify_license_text(CANONICAL_SAMPLE)
        self.assertTrue(ok)
        self.assertTrue(spdx)
        self.assertIn("MITNC-1.0", variant or "")

    def test_plain_mit_rejected(self) -> None:
        mit = """MIT License
Copyright (c) 2026 Someone
Permission is hereby granted, free of charge, to any person obtaining a copy...
"""
        ok, _, _ = collect.classify_license_text(mit)
        self.assertFalse(ok)

    def test_mention_without_exclusion_rejected(self) -> None:
        text = "Inspired by MITNC-1.0 discussion on HN."
        ok, _, _ = collect.classify_license_text(text)
        self.assertFalse(ok)

    def test_metadata_detection(self) -> None:
        self.assertTrue(collect.classify_metadata_text('license = "LicenseRef-MITNC-1.0"'))
        self.assertTrue(
            collect.classify_metadata_text(
                "![License](https://img.shields.io/badge/License-MITNC--1.0-red.svg)"
            )
        )
        self.assertFalse(collect.classify_metadata_text('license = "MIT"'))

    def test_copyright_holder_extraction(self) -> None:
        self.assertEqual(collect.extract_copyright_holder(CANONICAL_SAMPLE), "Example Author")

    def test_category_classification(self) -> None:
        self.assertEqual(collect.classify_category("the-shop/mitnc", "spec", False), "spec")
        self.assertEqual(collect.classify_category("someone/mitnc", "mirror", True), "spec_fork")
        self.assertEqual(collect.classify_category("manuelpaulo/awesome-mitnc", "index", False), "ecosystem")
        self.assertEqual(collect.classify_category("acme/cool-tool", "fast cli", False), "adopter")

    def test_esc_md_handles_pipes_and_newlines(self) -> None:
        self.assertEqual(render.esc_md("a | b\nc"), "a \\| b c")

    def test_real_license_path_filtering(self) -> None:
        self.assertTrue(collect.is_real_license_path("LICENSE"))
        self.assertTrue(collect.is_real_license_path("LICENSE-MITNC-1.0"))
        self.assertTrue(collect.is_real_license_path("LICENSES/LicenseRef-MITNC-1.0.txt"))
        self.assertTrue(collect.is_real_license_path("ggml/src/ggml-cuda/sm70-1cat-LICENSE.txt"))
        self.assertFalse(collect.is_real_license_path("wiki/entities/mit-no-claude-license-mitnc-10.md"))
        self.assertFalse(collect.is_real_license_path("src/lib/licenseCheck.ts"))
        self.assertFalse(collect.is_real_license_path("scripts/switch_license.py"))
        self.assertFalse(collect.is_real_license_path("articles/2026/12/19/MIT + NO CLAUDE License (MITNC-1.0).md"))


class TestDatasetIntegrity(unittest.TestCase):
    def test_repos_json_consistent(self) -> None:
        repos_path = ROOT / "data" / "repos.json"
        if not repos_path.exists():
            self.skipTest("data/repos.json not generated yet")
        payload = json.loads(repos_path.read_text(encoding="utf-8"))
        repos = payload["repos"]
        stats = payload["stats"]

        seen = set()
        for r in repos:
            key = r["full_name"].lower()
            self.assertNotIn(key, seen, f"Duplicate repo: {r['full_name']}")
            seen.add(key)
            self.assertTrue(r["url"].startswith("https://github.com/"))
            self.assertTrue(r["evidence_url"].startswith("https://github.com/"))
            self.assertIn(r["verification"], ("confirmed_license", "confirmed_subdir", "confirmed_metadata"))
            self.assertIn(r["category"], ("spec", "spec_fork", "ecosystem", "adopter"))

        adopters = [r for r in repos if r["category"] == "adopter"]
        self.assertEqual(len(adopters), stats["adopter_count"])
        self.assertEqual(
            sum(1 for r in adopters if r["verification"] == "confirmed_license"),
            stats["confirmed_license_count"],
        )
        self.assertGreater(stats["adopter_count"], 0)
        self.assertTrue((ROOT / "README.md").exists())
        self.assertTrue((ROOT / "README.zh-CN.md").exists())
        self.assertTrue((ROOT / "docs" / "index.html").exists())
        og_png = ROOT / "docs" / "og.png"
        self.assertTrue(og_png.exists())
        self.assertGreater(og_png.stat().st_size, 10_000)
        # Validate PNG signature & exact 1200x630 dimensions without extra deps
        raw = og_png.read_bytes()
        self.assertEqual(raw[:8], b"\x89PNG\r\n\x1a\n")
        w = int.from_bytes(raw[16:20], "big")
        h = int.from_bytes(raw[20:24], "big")
        self.assertEqual((w, h), (1200, 630))


if __name__ == "__main__":
    unittest.main()
