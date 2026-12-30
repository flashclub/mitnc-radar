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
import generate_analytics  # noqa: E402
import generate_trends  # noqa: E402
import render  # noqa: E402


CANONICAL_SAMPLE = """MIT + NO CLAUDE License (MITNC-1.0)
SPDX-License-Identifier: LicenseRef-MITNC-1.0

Copyright (c) 2026 Example Author

Permission is hereby granted, free of charge, to any person or entity —
EXCEPT any Excluded Party defined below — obtaining a copy of this software.

2. NO CLAUDE EXCLUSION AND RESERVATION OF RIGHTS.
   (a) "Excluded Party" means Anthropic, PBC, its successors and assigns...
"""


CANONICAL_V11_SAMPLE = """MIT + No Capture License (MITNC-1.1)
SPDX-License-Identifier: LicenseRef-MITNC-1.1
Source-Available License (Not OSI Open Source)

Copyright (c) 2026 Example Author

Subject to the exclusions and conditions below, permission is hereby granted,
free of charge, to any person or entity other than an Excluded Party.

2. NO CAPTURE EXCLUSION AND RESERVATION OF RIGHTS.
(a) Excluded Party. Asymmetric Research Restriction or Asymmetric VIP Gating.
"""


class TestClassification(unittest.TestCase):
    def test_canonical_mitnc_detected(self) -> None:
        ok, variant, spdx, ver = collect.classify_license_text(CANONICAL_SAMPLE)
        self.assertTrue(ok)
        self.assertTrue(spdx)
        self.assertEqual(ver, "1.0")
        self.assertIn("MITNC-1.0", variant or "")

    def test_canonical_mitnc_11_detected(self) -> None:
        ok, variant, spdx, ver = collect.classify_license_text(CANONICAL_V11_SAMPLE)
        self.assertTrue(ok)
        self.assertTrue(spdx)
        self.assertEqual(ver, "1.1")
        self.assertIn("MITNC-1.1", variant or "")

    def test_plain_mit_rejected(self) -> None:
        mit = """MIT License
Copyright (c) 2026 Someone
Permission is hereby granted, free of charge, to any person obtaining a copy...
"""
        ok, _, _, ver = collect.classify_license_text(mit)
        self.assertFalse(ok)
        self.assertIsNone(ver)

    def test_mention_without_exclusion_rejected(self) -> None:
        text = "Inspired by MITNC-1.0 discussion on HN."
        ok, _, _, _ = collect.classify_license_text(text)
        self.assertFalse(ok)

    def test_metadata_detection(self) -> None:
        self.assertTrue(collect.classify_metadata_text('license = "LicenseRef-MITNC-1.0"'))
        self.assertTrue(collect.classify_metadata_text('license = "LicenseRef-MITNC-1.1"'))
        self.assertTrue(collect.classify_metadata_text("license_name: mitnc-1.1"))
        self.assertTrue(
            collect.classify_metadata_text(
                "![License](https://img.shields.io/badge/License-MITNC--1.1-red.svg)"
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

    def test_previous_license_classification(self) -> None:
        self.assertEqual(collect.classify_previous_license_text("MIT License\nPermission is hereby granted, free of charge, to any person obtaining a copy"), "MIT")
        self.assertEqual(collect.classify_previous_license_text("Apache License\nVersion 2.0, January 2004"), "Apache-2.0")
        self.assertEqual(collect.classify_previous_license_text("GNU GENERAL PUBLIC LICENSE\nVersion 3, 29 June 2007"), "GPL-3.0")
        self.assertEqual(collect.classify_previous_license_text("GNU AFFERO GENERAL PUBLIC LICENSE\nVersion 3"), "AGPL-3.0")
        self.assertEqual(collect.classify_previous_license_text(CANONICAL_SAMPLE), "MITNC")

    def test_sankey_data_prep(self) -> None:
        left, right, flows = generate_analytics._prepare_sankey_data(
            {
                "migration_flows": [
                    {"from": "MIT", "to": "MITNC-1.0", "count": 40},
                    {"from": "Apache-2.0", "to": "MITNC-1.1", "count": 10},
                ]
            }
        )
        self.assertEqual(sum(v for _, v in left), 50)
        self.assertEqual(sum(v for _, v in right), 50)
        self.assertEqual(len(flows), 2)

    def test_metadata_query_omits_blobs(self) -> None:
        q = collect.build_graphql_metadata_query(["acme/one", "acme/two"])
        self.assertIn("pushedAt", q)
        self.assertNotIn("object(expression:", q)

    def test_incremental_verify_reuses_unchanged_and_requeues_changed(self) -> None:
        existing = {
            "acme/unchanged": {
                "full_name": "acme/unchanged",
                "url": "https://github.com/acme/unchanged",
                "stars": 10,
                "forks": 1,
                "watchers": 1,
                "open_issues": 0,
                "language": "Python",
                "language_color": "#3572A5",
                "topics": [],
                "created_at": "2025-01-01T00:00:00Z",
                "updated_at": "2026-12-20T00:00:00Z",
                "pushed_at": "2026-12-20T00:00:00Z",
                "is_archived": False,
                "is_fork": False,
                "parent": None,
                "github_spdx": "NOASSERTION",
                "default_branch": "main",
                "verification": "confirmed_license",
                "category": "adopter",
                "license_variant": "MITNC-1.0 (Standard)",
                "cites_spdx_ref": True,
                "copyright_holder": "Acme",
                "evidence_path": "LICENSE",
                "evidence_url": "https://github.com/acme/unchanged/blob/main/LICENSE",
                "sources": ["existing_catalog"],
                "first_seen_at": "2026-12-21T00:00:00Z",
                "last_verified_at": "2026-12-21T00:00:00Z",
            },
            "acme/changed": {
                "full_name": "acme/changed",
                "url": "https://github.com/acme/changed",
                "stars": 5,
                "pushed_at": "2026-12-19T00:00:00Z",
                "default_branch": "main",
                "verification": "confirmed_license",
                "category": "adopter",
                "license_variant": "MITNC-1.0 (Standard)",
                "cites_spdx_ref": True,
                "copyright_holder": "Acme",
                "evidence_path": "LICENSE",
                "evidence_url": "https://github.com/acme/changed/blob/main/LICENSE",
                "sources": ["existing_catalog"],
                "first_seen_at": "2026-12-21T00:00:00Z",
                "last_verified_at": "2026-12-21T00:00:00Z",
            },
        }
        candidates = {
            "acme/unchanged": {"full_name": "acme/unchanged", "sources": ["existing_catalog"], "evidence_paths": ["LICENSE"]},
            "acme/changed": {"full_name": "acme/changed", "sources": ["existing_catalog"], "evidence_paths": ["LICENSE"]},
            "acme/deleted": {"full_name": "acme/deleted", "sources": ["existing_catalog"], "evidence_paths": ["LICENSE"]},
        }
        existing["acme/deleted"] = dict(existing["acme/unchanged"], full_name="acme/deleted")

        calls: list[str] = []

        class FakeClient:
            def graphql(self, query: str):
                calls.append(query)
                if "object(expression:" not in query:
                    # Sorted alphabetically at priority (2, k): r0=acme/changed, r1=acme/deleted, r2=acme/unchanged
                    return {
                        "data": {
                            "r0": {
                                "nameWithOwner": "acme/changed",
                                "url": "https://github.com/acme/changed",
                                "description": "changed repo",
                                "stargazerCount": 9,
                                "forkCount": 0,
                                "watchers": {"totalCount": 1},
                                "issues": {"totalCount": 0},
                                "primaryLanguage": {"name": "Rust", "color": "#dea584"},
                                "repositoryTopics": {"nodes": []},
                                "createdAt": "2025-01-01T00:00:00Z",
                                "updatedAt": "2026-12-21T01:00:00Z",
                                "pushedAt": "2026-12-21T01:00:00Z",
                                "isArchived": False,
                                "isFork": False,
                                "isPrivate": False,
                                "parent": None,
                                "licenseInfo": {"spdxId": "NOASSERTION", "name": "Other"},
                                "defaultBranchRef": {"name": "main"},
                            },
                            "r1": None,
                            "r2": {
                                "nameWithOwner": "acme/unchanged",
                                "url": "https://github.com/acme/unchanged",
                                "description": "unchanged repo",
                                "stargazerCount": 42,
                                "forkCount": 2,
                                "watchers": {"totalCount": 3},
                                "issues": {"totalCount": 0},
                                "primaryLanguage": {"name": "Python", "color": "#3572A5"},
                                "repositoryTopics": {"nodes": []},
                                "createdAt": "2025-01-01T00:00:00Z",
                                "updatedAt": "2026-12-21T00:00:00Z",
                                "pushedAt": "2026-12-20T00:00:00Z",
                                "isArchived": False,
                                "isFork": False,
                                "isPrivate": False,
                                "parent": None,
                                "licenseInfo": {"spdxId": "NOASSERTION", "name": "Other"},
                                "defaultBranchRef": {"name": "main"},
                            },
                        },
                        "errors": [{"type": "NOT_FOUND", "path": ["r1"]}],
                    }
                return {
                    "data": {
                        "r0": {
                            "nameWithOwner": "acme/changed",
                            "url": "https://github.com/acme/changed",
                            "description": "changed repo",
                            "stargazerCount": 9,
                            "forkCount": 0,
                            "watchers": {"totalCount": 1},
                            "issues": {"totalCount": 0},
                            "primaryLanguage": {"name": "Rust", "color": "#dea584"},
                            "repositoryTopics": {"nodes": []},
                            "createdAt": "2025-01-01T00:00:00Z",
                            "updatedAt": "2026-12-21T01:00:00Z",
                            "pushedAt": "2026-12-21T01:00:00Z",
                            "isArchived": False,
                            "isFork": False,
                            "isPrivate": False,
                            "parent": None,
                            "licenseInfo": {"spdxId": "NOASSERTION", "name": "Other"},
                            "defaultBranchRef": {"name": "main"},
                            "lic": {"text": CANONICAL_SAMPLE},
                        }
                    }
                }

        results = collect.verify_candidates_graphql(
            FakeClient(),
            candidates,
            existing,
            incremental=True,
        )
        by_name = {r["full_name"]: r for r in results}
        self.assertEqual(len(calls), 2)
        self.assertIn("acme/unchanged", by_name)
        self.assertEqual(by_name["acme/unchanged"]["stars"], 42)
        self.assertIn("acme/changed", by_name)
        self.assertEqual(by_name["acme/changed"]["stars"], 9)
        self.assertNotIn("acme/deleted", by_name)

    def test_rate_limit_abort_threshold(self) -> None:
        client = collect.GitHubClient("dummy")
        slept = client._sleep_for_rate_limit({"Retry-After": "732"}, is_code_search=True, abort_if_retry_gt=60.0)
        self.assertFalse(slept)

    def test_aggregate_daily_history(self) -> None:
        rows = [
            {"date": "2026-12-21", "timestamp": "2026-12-21T06:50:00Z", "adopter_count": 3476, "confirmed_license_count": 3448, "spec_stars": 15234},
            {"date": "2026-12-21", "timestamp": "2026-12-21T17:57:00Z", "adopter_count": 4121, "confirmed_license_count": 4084, "spec_stars": 18900},
            {"date": "2026-12-22", "timestamp": "2026-12-22T08:59:00Z", "adopter_count": 4599, "confirmed_license_count": 4553, "spec_stars": 20656},
        ]
        days = generate_trends.aggregate_daily_history(rows)
        self.assertEqual(len(days), 2)
        self.assertEqual(days[0]["adopter_count"], 4121)
        self.assertIsNone(days[0]["delta_adopters"])
        self.assertEqual(days[1]["delta_adopters"], 478)
        self.assertEqual(days[1]["delta_spec_stars"], 1756)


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
            stats["v1_0_count"] + stats["v1_1_count"],
            stats["adopter_count"],
        )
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
        for fname, expected_dims in (
            ("trends-adopters.png", (1200, 460)),
            ("trends-spec.png", (1200, 460)),
            ("trends.png", (1200, 860)),
        ):
            tpath = ROOT / "docs" / fname
            self.assertTrue(tpath.exists(), f"Missing {fname}")
            self.assertGreater(tpath.stat().st_size, 10_000)
            traw = tpath.read_bytes()
            self.assertEqual(traw[:8], b"\x89PNG\r\n\x1a\n")
            tw = int.from_bytes(traw[16:20], "big")
            th = int.from_bytes(traw[20:24], "big")
            self.assertEqual((tw, th), expected_dims, f"Bad dims for {fname}")
        for sname in ("trends-adopters.svg", "trends-spec.svg", "trends.svg", "sankey-migration.svg"):
            self.assertTrue((ROOT / "docs" / sname).exists(), f"Missing {sname}")
        for aname, expected_dims in (
            ("sankey-migration.png", (1200, 560)),
            ("analytics-breakdown.png", (1200, 620)),
        ):
            apath = ROOT / "docs" / aname
            self.assertTrue(apath.exists(), f"Missing {aname}")
            self.assertGreater(apath.stat().st_size, 10_000)
            araw = apath.read_bytes()
            self.assertEqual(araw[:8], b"\x89PNG\r\n\x1a\n")
            aw = int.from_bytes(araw[16:20], "big")
            ah = int.from_bytes(araw[20:24], "big")
            self.assertEqual((aw, ah), expected_dims, f"Bad dims for {aname}")
        self.assertTrue((ROOT / "docs" / "zh" / "index.html").exists())


if __name__ == "__main__":
    unittest.main()
