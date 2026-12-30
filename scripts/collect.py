#!/usr/bin/env python3
"""Collect and verify GitHub repositories adopting MITNC (MITNC-1.0 & MITNC-1.1)."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
REPOS_JSON = DATA_DIR / "repos.json"
REPOS_CSV = DATA_DIR / "repos.csv"
STATS_JSON = DATA_DIR / "stats.json"
HISTORY_JSON = DATA_DIR / "history.json"
DISCOVERY_CACHE = DATA_DIR / "discovery_cache.json"

SPEC_REPO = "the-shop/mitnc"
API_BASE = "https://api.github.com"
GRAPHQL_URL = f"{API_BASE}/graphql"

KNOWN_ECOSYSTEM_REPOS = {
    "manuelpaulo/awesome-mitnc",
    "CTanNH/mit-minus",
    "flashclub/mitnc-radar",
    "jiwangyihao/no-anthropic-licenses",
}

NON_LICENSE_EXTENSIONS = (".ts", ".tsx", ".js", ".jsx", ".py", ".go", ".rs", ".java", ".kt", ".c", ".cpp", ".h", ".json", ".yaml", ".yml", ".toml", ".html", ".xml", ".csv", ".sh")
NON_LICENSE_PATH_PARTS = ("/wiki/", "/articles/", "/blog/", "/news/", "/concepts/", "/entities/", "/posts/", "/sources/")
LICENSE_BASENAME_RE = re.compile(
    r"^(?:[a-z0-9._-]+[-_])?(?:license|licence|copying|licenseref-mitnc)(?:[._-][a-z0-9._-]+)?$|^mit\s*\+\s*no\s+claude",
    re.IGNORECASE,
)


def is_real_license_path(path: str | None) -> bool:
    if not path:
        return False
    p_low = "/" + path.lower().lstrip("/")
    if any(part in p_low for part in NON_LICENSE_PATH_PARTS):
        return False
    base = path.rsplit("/", 1)[-1]
    if base.lower().endswith(NON_LICENSE_EXTENSIONS):
        return False
    return bool(LICENSE_BASENAME_RE.match(base))

LICENSE_FILENAMES = (
    "LICENSE",
    "LICENSE.md",
    "LICENSE.txt",
    "LICENSE-MITNC",
    "LICENSE-MITNC.md",
    "LICENSE-MITNC.txt",
    "COPYING",
)

MITNC_STRONG_PATTERNS = [
    re.compile(r"mit\s*\+\s*no\s+capture", re.IGNORECASE),
    re.compile(r"mit\s*\+\s*no\s+claude", re.IGNORECASE),
    re.compile(r"licenseref-mitnc-1\.[01]", re.IGNORECASE),
    re.compile(r"\bmitnc-1\.[01]\b", re.IGNORECASE),
    re.compile(r"no\s+capture\s+exclusion", re.IGNORECASE),
    re.compile(r"no\s+claude\s+exclusion", re.IGNORECASE),
]

EXCLUSION_PATTERNS = [
    re.compile(r"asymmetric\s+research\s+restriction", re.IGNORECASE),
    re.compile(r"asymmetric\s+vip\s+gating", re.IGNORECASE),
    re.compile(r"anthropic,\s*pbc", re.IGNORECASE),
    re.compile(r"excluded\s+party", re.IGNORECASE),
    re.compile(r"claudebot", re.IGNORECASE),
]

METADATA_PATTERNS = [
    re.compile(r"licenseref-mitnc-1\.[01]", re.IGNORECASE),
    re.compile(r"\bmitnc-1\.[01]\b", re.IGNORECASE),
    re.compile(r"license_name:\s*mitnc-1\.[01]", re.IGNORECASE),
    re.compile(r"img\.shields\.io/badge/license-mitnc", re.IGNORECASE),
    re.compile(r"mit\s*\+\s*no\s+capture", re.IGNORECASE),
    re.compile(r"mit\s*\+\s*no\s+claude", re.IGNORECASE),
    re.compile(r"github\.com/the-shop/mitnc", re.IGNORECASE),
]

CODE_SEARCH_LICENSE_QUERIES = [
    '"MITNC-1.1" filename:LICENSE',
    '"LicenseRef-MITNC-1.1" filename:LICENSE',
    '"NO CAPTURE EXCLUSION" filename:LICENSE',
    '"MITNC-1.0" filename:LICENSE',
    '"LicenseRef-MITNC-1.0" filename:LICENSE',
    '"MIT + NO CLAUDE" filename:LICENSE',
    '"NO CLAUDE EXCLUSION" filename:LICENSE',
]

CODE_SEARCH_SUPPLEMENTAL_QUERIES = [
    '"MITNC-1.1" filename:pyproject.toml',
    '"MITNC-1.0" filename:pyproject.toml',
    '"LicenseRef-MITNC-1.1" filename:README',
    '"LicenseRef-MITNC-1.0" filename:README',
    '"img.shields.io/badge/License-MITNC"',
    '"MITNC-1.1" filename:package.json',
    '"MITNC-1.0" filename:package.json',
    '"MITNC-1.1" filename:Cargo.toml',
    '"MITNC-1.0" filename:Cargo.toml',
]

REPO_SEARCH_QUERIES = [
    ("topic:mitnc", "stars"),
    ("topic:mitnc-1-1", "stars"),
    ("topic:mitnc-1-0", "stars"),
    ("topic:mit-no-capture", "stars"),
    ("topic:mit-no-claude", "stars"),
    ("topic:no-claude", "stars"),
    ('"MITNC-1.1" in:name,description,readme', "stars"),
    ('"MITNC-1.1" in:name,description,readme', "updated"),
    ('"LicenseRef-MITNC-1.1" in:name,description,readme', "stars"),
    ('"MIT + No Capture" in:name,description,readme', "stars"),
    ('"MIT + No Capture" in:name,description,readme', "updated"),
    ('"MITNC-1.0" in:name,description,readme', "stars"),
    ('"MITNC-1.0" in:name,description,readme', "updated"),
    ('"LicenseRef-MITNC-1.0" in:name,description,readme', "stars"),
    ('"MIT + NO CLAUDE" in:name,description,readme', "stars"),
    ('"MIT + NO CLAUDE" in:name,description,readme', "updated"),
]

INITIAL_SIZE_BUCKETS = [
    (1, 3500),
    (3501, 4999),
    (5000, 5140),
    (5141, 5165),
    (5166, 5175),
    (5176, 5190),
    (5191, 5220),
    (5221, 5350),
    (5351, 5800),
    (5801, 7800),
    (7801, 7910),
    (7911, 7935),
    (7936, 8000),
    (8001, 20000),
    (20001, 500000),
]

NOISE_README_PATTERNS = [
    re.compile(r"awesome[\s-]*mitnc", re.IGNORECASE),
    re.compile(r"mitnc[\s-]*radar", re.IGNORECASE),
    re.compile(r"mitnc[\s-]*tracker", re.IGNORECASE),
    re.compile(r"mitnc[\s-]*index", re.IGNORECASE),
    re.compile(r"mitnc[\s-]*list", re.IGNORECASE),
]

ECOSYSTEM_DESC_PATTERNS = [
    re.compile(r"\b(awesome|tracker|catalog|index|directory|radar)\b.*mitnc", re.IGNORECASE),
    re.compile(r"mitnc.*\b(awesome|tracker|catalog|index|directory|radar|generator|builder|periodic table)\b", re.IGNORECASE),
    re.compile(r"adopters?\s+indexed", re.IGNORECASE),
]


def utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def get_token() -> tuple[str | None, str]:
    for env_key in ("MITNC_GH_TOKEN", "GITHUB_TOKEN", "GH_TOKEN"):
        val = os.environ.get(env_key, "").strip()
        if val:
            return val, env_key
    try:
        out = subprocess.check_output(
            ["gh", "auth", "token"],
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=10,
        ).strip()
        if out:
            return out, "gh_cli"
    except Exception:
        pass
    return None, "none"


def log(msg: str) -> None:
    print(f"[{utc_now_iso()}] {msg}", flush=True)


class GitHubClient:
    """Rate-limit-aware GitHub REST + GraphQL client using stdlib only."""

    def __init__(self, token: str | None) -> None:
        self.token = token
        self.code_search_available = token is not None
        self.code_search_hits = 0
        self.last_code_search_ts = 0.0
        self.last_repo_search_ts = 0.0
        self.requests_made = 0
        self.fast_fail_code_search_retry_sec: float | None = None

    def _headers(self, accept: str = "application/vnd.github+json") -> dict[str, str]:
        headers = {
            "Accept": accept,
            "User-Agent": "mitnc-radar-collector/1.0 (+https://github.com/flashclub/mitnc-radar)",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def _sleep_for_rate_limit(
        self,
        headers: Any,
        is_code_search: bool = False,
        abort_if_retry_gt: float | None = None,
    ) -> bool:
        retry_after = headers.get("Retry-After")
        if retry_after:
            try:
                raw_wait = float(retry_after)
                if abort_if_retry_gt is not None and raw_wait > abort_if_retry_gt:
                    log(f"Rate limit Retry-After={retry_after}s exceeds abort threshold {abort_if_retry_gt:.0f}s; skipping.")
                    return False
                wait = max(raw_wait, 2.0)
                wait = min(wait, 90.0)
                log(f"Rate limit Retry-After={retry_after}s; sleeping {wait:.1f}s")
                time.sleep(wait)
                return True
            except ValueError:
                pass
        reset = headers.get("X-RateLimit-Reset")
        if reset:
            try:
                raw_wait = int(reset) - int(time.time()) + 2
                if abort_if_retry_gt is not None and raw_wait > abort_if_retry_gt:
                    log(f"Rate limit reset in {raw_wait}s exceeds abort threshold {abort_if_retry_gt:.0f}s; skipping.")
                    return False
                wait = max(raw_wait, 3)
                wait = min(wait, 90)
                log(f"Rate limit reset in {wait}s; sleeping")
                time.sleep(wait)
                return True
            except ValueError:
                pass
        time.sleep(12 if is_code_search else 5)
        return True

    def rest_get(
        self,
        path: str,
        params: dict[str, Any] | None = None,
        is_code_search: bool = False,
        is_repo_search: bool = False,
        retries: int = 5,
    ) -> dict[str, Any] | list[Any] | None:
        url = f"{API_BASE}{path}"
        if params:
            url = f"{url}?{urllib.parse.urlencode(params)}"

        for attempt in range(1, retries + 1):
            if is_code_search:
                elapsed = time.time() - self.last_code_search_ts
                if elapsed < 6.4:
                    time.sleep(6.4 - elapsed)
                self.last_code_search_ts = time.time()
            elif is_repo_search:
                elapsed = time.time() - self.last_repo_search_ts
                if elapsed < 2.2:
                    time.sleep(2.2 - elapsed)
                self.last_repo_search_ts = time.time()

            req = urllib.request.Request(url, headers=self._headers(), method="GET")
            try:
                with urllib.request.urlopen(req, timeout=30) as resp:
                    self.requests_made += 1
                    remaining = resp.headers.get("X-RateLimit-Remaining")
                    data = json.loads(resp.read().decode("utf-8"))
                    if is_code_search and remaining is not None and int(remaining) <= 1:
                        self._sleep_for_rate_limit(resp.headers, is_code_search=True)
                    return data
            except urllib.error.HTTPError as exc:
                body = ""
                try:
                    body = exc.read().decode("utf-8", errors="replace")
                except Exception:
                    pass
                if exc.code == 401 and is_code_search:
                    log("Code search returned 401 (likely default GITHUB_TOKEN); disabling code search.")
                    self.code_search_available = False
                    return None
                if exc.code == 422:
                    log(f"HTTP 422 for {path} params={params}: {body[:200]}")
                    return None
                if exc.code in (403, 429):
                    if is_code_search and (
                        "Must be authenticated" in body
                        or "requires authentication" in body.lower()
                        or "Resource not accessible by integration" in body
                    ):
                        log("Code search not permitted for this token; disabling code search.")
                        self.code_search_available = False
                        return None
                    if attempt == retries:
                        log(f"Exhausted retries after HTTP {exc.code} for {url}: {body[:200]}")
                        return None
                    abort_gt = self.fast_fail_code_search_retry_sec if is_code_search else None
                    slept = self._sleep_for_rate_limit(exc.headers, is_code_search=is_code_search, abort_if_retry_gt=abort_gt)
                    if not slept and is_code_search:
                        log("Code search secondary rate limit too long; disabling code search for this run.")
                        self.code_search_available = False
                        return None
                    continue
                if exc.code >= 500:
                    if attempt == retries:
                        log(f"Exhausted retries after HTTP {exc.code} for {url}")
                        return None
                    time.sleep(2 ** attempt)
                    continue
                log(f"HTTP {exc.code} for {url}: {body[:200]}")
                return None
            except Exception as exc:
                if attempt == retries:
                    log(f"Request error for {url}: {exc}")
                    return None
                time.sleep(2 ** attempt)
        return None

    def graphql(self, query: str, retries: int = 4) -> dict[str, Any] | None:
        payload = json.dumps({"query": query}).encode("utf-8")
        for attempt in range(1, retries + 1):
            req = urllib.request.Request(
                GRAPHQL_URL,
                data=payload,
                headers={**self._headers(), "Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=45) as resp:
                    self.requests_made += 1
                    data = json.loads(resp.read().decode("utf-8"))
                    if data.get("errors") and not data.get("data"):
                        log(f"GraphQL error-only response: {str(data['errors'])[:240]}")
                        return None
                    return data
            except urllib.error.HTTPError as exc:
                body = ""
                try:
                    body = exc.read().decode("utf-8", errors="replace")
                except Exception:
                    pass
                if exc.code in (403, 429):
                    if attempt == retries:
                        log(f"GraphQL rate limit exhausted: {body[:200]}")
                        return None
                    self._sleep_for_rate_limit(exc.headers)
                    continue
                if exc.code >= 500 and attempt < retries:
                    time.sleep(2 ** attempt)
                    continue
                log(f"GraphQL HTTP {exc.code}: {body[:200]}")
                return None
            except Exception as exc:
                if attempt == retries:
                    log(f"GraphQL error: {exc}")
                    return None
                time.sleep(2 ** attempt)
        return None


def detect_mitnc_version(text: str | None, hint: str | None = None) -> str:
    """Detect whether a license/metadata snippet represents MITNC-1.1 or MITNC-1.0."""
    for src in (text, hint):
        if not src:
            continue
        if re.search(
            r"(LicenseRef-MITNC-1\.1|\bMITNC-1\.1\b|mitnc-1\.1|MIT\s*\+\s*No\s+Capture|No\s+Capture\s+Exclusion|Asymmetric\s+Research\s+Restriction)",
            src,
            re.IGNORECASE,
        ):
            return "1.1"
    return "1.0"


def infer_record_version(record: dict[str, Any]) -> str:
    explicit = str(record.get("license_version") or "").strip()
    if explicit in ("1.0", "1.1"):
        return explicit
    return detect_mitnc_version(record.get("license_variant"), record.get("evidence_path"))


def classify_license_text(text: str | None) -> tuple[bool, str | None, bool, str | None]:
    """Return (is_mitnc, variant_label, cites_spdx_ref, license_version)."""
    if not text:
        return False, None, False, None

    cites_spdx = bool(re.search(r"LicenseRef-MITNC-1\.[01]", text, re.IGNORECASE))
    strong_hits = sum(1 for pat in MITNC_STRONG_PATTERNS if pat.search(text))
    exclusion_hits = sum(1 for pat in EXCLUSION_PATTERNS if pat.search(text))

    # Strict confirmation: must have MITNC identifier/header AND exclusion language,
    # OR at least two distinct MITNC header/identifier signals.
    is_mitnc = (strong_hits >= 1 and exclusion_hits >= 1) or strong_hits >= 2
    if not is_mitnc:
        return False, None, cites_spdx, None

    ver = detect_mitnc_version(text)
    lowered = text.lower()
    has_other_license = bool(
        re.search(r"\b(apache license|gnu general public license|bsd \d-clause|dual[- ]licens|mpl[- ]2\.0)\b", lowered)
    )
    byte_len = len(text.encode("utf-8"))
    if ver == "1.1":
        has_mitnc_body = (
            "permission is hereby granted, free of charge" in lowered
            and "excluded party" in lowered
            and ("no capture" in lowered or "asymmetric research restriction" in lowered)
        )
        std_range = range(7200, 8800)
    else:
        has_mitnc_body = (
            "permission is hereby granted, free of charge" in lowered
            and "anthropic, pbc" in lowered
            and "excluded party" in lowered
        )
        std_range = range(4700, 5600)

    if has_other_license:
        variant = f"MITNC-{ver} + Dual/Upstream"
    elif has_mitnc_body and byte_len in std_range:
        variant = f"MITNC-{ver} (Standard)"
    elif has_mitnc_body:
        variant = f"MITNC-{ver} (Modified)"
    else:
        variant = f"MITNC-{ver} (Reference/Summary)"
    return True, variant, cites_spdx, ver


def classify_metadata_text(text: str | None) -> bool:
    if not text:
        return False
    return any(pat.search(text) for pat in METADATA_PATTERNS)


def classify_category(full_name: str, description: str | None, is_spec_fork: bool) -> str:
    fn_lower = full_name.lower()
    if fn_lower == SPEC_REPO.lower():
        return "spec"
    if is_spec_fork:
        return "spec_fork"
    if full_name in KNOWN_ECOSYSTEM_REPOS:
        return "ecosystem"
    desc = description or ""
    if any(pat.search(full_name) for pat in NOISE_README_PATTERNS):
        return "ecosystem"
    if any(pat.search(desc) for pat in ECOSYSTEM_DESC_PATTERNS):
        return "ecosystem"
    return "adopter"


def extract_copyright_holder(text: str | None) -> str | None:
    if not text:
        return None
    m = re.search(r"Copyright\s*\(c\)\s*\d{4}(?:-\d{4})?\s+([^\r\n]+)", text)
    if not m:
        return None
    holder = m.group(1).strip()
    if len(holder) > 120:
        holder = holder[:117] + "..."
    return holder


def record_candidate(
    candidates: dict[str, dict[str, Any]],
    full_name: str,
    source: str,
    evidence_path: str | None = None,
) -> None:
    if not full_name or "/" not in full_name:
        return
    key = full_name.lower()
    entry = candidates.get(key)
    if entry is None:
        candidates[key] = {
            "full_name": full_name,
            "sources": [source],
            "evidence_paths": [evidence_path] if evidence_path else [],
        }
    else:
        if source not in entry["sources"]:
            entry["sources"].append(source)
        if evidence_path and evidence_path not in entry["evidence_paths"]:
            entry["evidence_paths"].append(evidence_path)


def discover_via_repo_search(client: GitHubClient, candidates: dict[str, dict[str, Any]], max_pages: int = 5) -> None:
    log(f"Running repository search across {len(REPO_SEARCH_QUERIES)} queries...")
    for query, sort in REPO_SEARCH_QUERIES:
        for page in range(1, max_pages + 1):
            res = client.rest_get(
                "/search/repositories",
                params={"q": query, "sort": sort, "order": "desc", "per_page": 100, "page": page},
                is_repo_search=True,
            )
            if not isinstance(res, dict):
                break
            items = res.get("items") or []
            if not items:
                break
            for item in items:
                fn = item.get("full_name")
                if fn:
                    record_candidate(candidates, fn, f"repo_search:{query}")
            total = int(res.get("total_count") or 0)
            if page == 1:
                log(f"  repo_search [{query} | {sort}] -> total={total}, fetched={len(items)}")
            if len(items) < 100 or page * 100 >= min(total, 1000):
                break


def _fetch_code_search_query(
    client: GitHubClient,
    query: str,
    candidates: dict[str, dict[str, Any]],
    source_tag: str,
    max_pages: int = 10,
) -> int:
    total = 0
    for page in range(1, max_pages + 1):
        if not client.code_search_available:
            return total
        res = client.rest_get(
            "/search/code",
            params={"q": query, "per_page": 100, "page": page},
            is_code_search=True,
        )
        if not isinstance(res, dict):
            break
        items = res.get("items") or []
        total = int(res.get("total_count") or 0)
        client.code_search_hits += len(items)
        for item in items:
            repo = item.get("repository") or {}
            fn = repo.get("full_name")
            path = item.get("path")
            if fn:
                record_candidate(candidates, fn, source_tag, evidence_path=path)
        if page == 1:
            log(f"  code_search [{query}] -> total={total}, page1={len(items)}")
        if len(items) < 100 or page * 100 >= min(total, 1000):
            break
    return total


def discover_via_code_search_sharded(
    client: GitHubClient,
    candidates: dict[str, dict[str, Any]],
    base_query: str,
    max_requests: int = 60,
) -> None:
    """Shard a code search query by file byte size to beat GitHub's 1,000-result cap."""
    queue: list[tuple[int, int]] = list(INITIAL_SIZE_BUCKETS)
    reqs_used_start = client.requests_made
    seen_ranges: set[tuple[int, int]] = set()

    while queue and client.code_search_available:
        if client.requests_made - reqs_used_start >= max_requests:
            log(f"  Reached max_requests={max_requests} for sharded query {base_query}")
            break
        lo, hi = queue.pop(0)
        if (lo, hi) in seen_ranges:
            continue
        seen_ranges.add((lo, hi))
        q = f"{base_query} size:{lo}..{hi}"
        total = _fetch_code_search_query(client, q, candidates, f"code_search:{base_query}", max_pages=1)
        if total == 0:
            continue
        if total > 950 and hi - lo > 1:
            mid = (lo + hi) // 2
            log(f"  Splitting dense bucket {lo}..{hi} (total={total}) -> ({lo}..{mid}, {mid + 1}..{hi})")
            queue.insert(0, (mid + 1, hi))
            queue.insert(0, (lo, mid))
            continue
        # Fetch remaining pages for buckets <= 950 (cap at page 10)
        remaining_pages = min((total + 99) // 100, 10)
        for page in range(2, remaining_pages + 1):
            if client.requests_made - reqs_used_start >= max_requests or not client.code_search_available:
                break
            res = client.rest_get(
                "/search/code",
                params={"q": q, "per_page": 100, "page": page},
                is_code_search=True,
            )
            if not isinstance(res, dict):
                break
            items = res.get("items") or []
            client.code_search_hits += len(items)
            for item in items:
                repo = item.get("repository") or {}
                fn = repo.get("full_name")
                path = item.get("path")
                if fn:
                    record_candidate(candidates, fn, f"code_search:{base_query}", evidence_path=path)
            if len(items) < 100:
                break


def discover_via_code_search(
    client: GitHubClient,
    candidates: dict[str, dict[str, Any]],
    mode: str,
) -> None:
    if not client.code_search_available:
        log("Code search unavailable (no token or restricted token); skipping.")
        return

    log(f"Running code search (mode={mode})...")
    if mode == "full":
        discover_via_code_search_sharded(client, candidates, '"MITNC-1.1" filename:LICENSE', max_requests=18)
        discover_via_code_search_sharded(client, candidates, '"MITNC-1.0" filename:LICENSE', max_requests=25)
        for extra_q in (
            '"LicenseRef-MITNC-1.1" filename:LICENSE',
            '"MIT + NO CLAUDE" filename:LICENSE',
        ):
            if not client.code_search_available:
                break
            _fetch_code_search_query(client, extra_q, candidates, f"code_search:{extra_q}", max_pages=2)
        for supp_q in (
            '"MITNC-1.1" filename:pyproject.toml',
            '"MITNC-1.0" filename:pyproject.toml',
            '"img.shields.io/badge/License-MITNC"',
        ):
            if not client.code_search_available:
                break
            _fetch_code_search_query(client, supp_q, candidates, f"code_search:{supp_q}", max_pages=2)
    else:
        for q in (
            '"MITNC-1.1" filename:LICENSE',
            '"LicenseRef-MITNC-1.1" filename:LICENSE',
            '"MITNC-1.0" filename:LICENSE',
            '"MIT + NO CLAUDE" filename:LICENSE',
            '"LicenseRef-MITNC-1.0" filename:LICENSE',
            '"img.shields.io/badge/License-MITNC"',
        ):
            if not client.code_search_available:
                break
            _fetch_code_search_query(client, q, candidates, f"code_search:{q}", max_pages=2)


def build_graphql_batch_query(batch: list[str]) -> str:
    fragments: list[str] = []
    for idx, full_name in enumerate(batch):
        owner, name = full_name.split("/", 1)
        owner_esc = json.dumps(owner)
        name_esc = json.dumps(name)
        fragments.append(
            f"""r{idx}: repository(owner: {owner_esc}, name: {name_esc}) {{
  nameWithOwner
  url
  description
  stargazerCount
  forkCount
  watchers {{ totalCount }}
  issues(states: OPEN) {{ totalCount }}
  primaryLanguage {{ name color }}
  repositoryTopics(first: 10) {{ nodes {{ topic {{ name }} }} }}
  createdAt
  updatedAt
  pushedAt
  isArchived
  isFork
  isPrivate
  parent {{ nameWithOwner }}
  licenseInfo {{ spdxId name }}
  defaultBranchRef {{ name }}
  lic: object(expression: "HEAD:LICENSE") {{ ... on Blob {{ text byteSize }} }}
  lic_md: object(expression: "HEAD:LICENSE.md") {{ ... on Blob {{ text byteSize }} }}
  lic_MD: object(expression: "HEAD:LICENSE.MD") {{ ... on Blob {{ text byteSize }} }}
  lic_txt: object(expression: "HEAD:LICENSE.txt") {{ ... on Blob {{ text byteSize }} }}
  lic_mitnc: object(expression: "HEAD:LICENSE-MITNC") {{ ... on Blob {{ text byteSize }} }}
  lic_mitnc10: object(expression: "HEAD:LICENSE-MITNC-1.0") {{ ... on Blob {{ text byteSize }} }}
  lic_mitnc11: object(expression: "HEAD:LICENSE-MITNC-1.1") {{ ... on Blob {{ text byteSize }} }}
  lic_uk: object(expression: "HEAD:LICENCE") {{ ... on Blob {{ text byteSize }} }}
  lic_lower: object(expression: "HEAD:license") {{ ... on Blob {{ text byteSize }} }}
  lic_lower_txt: object(expression: "HEAD:license.txt") {{ ... on Blob {{ text byteSize }} }}
  pyproject: object(expression: "HEAD:pyproject.toml") {{ ... on Blob {{ text }} }}
  pkgjson: object(expression: "HEAD:package.json") {{ ... on Blob {{ text }} }}
  cargo: object(expression: "HEAD:Cargo.toml") {{ ... on Blob {{ text }} }}
  readme: object(expression: "HEAD:README.md") {{ ... on Blob {{ text }} }}
}}"""
        )
    return "query {\n" + "\n".join(fragments) + "\n}"


def build_graphql_metadata_query(batch: list[str]) -> str:
    """Lightweight GraphQL query without file blobs for incremental refresh."""
    fragments: list[str] = []
    for idx, full_name in enumerate(batch):
        owner, name = full_name.split("/", 1)
        owner_esc = json.dumps(owner)
        name_esc = json.dumps(name)
        fragments.append(
            f"""r{idx}: repository(owner: {owner_esc}, name: {name_esc}) {{
  nameWithOwner
  url
  description
  stargazerCount
  forkCount
  watchers {{ totalCount }}
  issues(states: OPEN) {{ totalCount }}
  primaryLanguage {{ name color }}
  repositoryTopics(first: 10) {{ nodes {{ topic {{ name }} }} }}
  createdAt
  updatedAt
  pushedAt
  isArchived
  isFork
  isPrivate
  parent {{ nameWithOwner }}
  licenseInfo {{ spdxId name }}
  defaultBranchRef {{ name }}
}}"""
        )
    return "query {\n" + "\n".join(fragments) + "\n}"


def _build_record_from_node(
    node: dict[str, Any],
    cand: dict[str, Any],
    prev: dict[str, Any] | None,
    *,
    verification_status: str,
    evidence_path: str | None,
    variant: str | None,
    license_version: str | None,
    cites_spdx: bool,
    copyright_holder: str | None,
    now: str,
) -> dict[str, Any]:
    full_name = node["nameWithOwner"]
    default_branch = (node.get("defaultBranchRef") or {}).get("name") or "main"
    parent_name = (node.get("parent") or {}).get("nameWithOwner")
    is_spec_fork = bool(node.get("isFork") and parent_name and parent_name.lower() == SPEC_REPO.lower())
    category = classify_category(full_name, node.get("description"), is_spec_fork)

    topics = [
        n["topic"]["name"]
        for n in ((node.get("repositoryTopics") or {}).get("nodes") or [])
        if n and n.get("topic") and n["topic"].get("name")
    ]
    lang_obj = node.get("primaryLanguage") or {}
    lic_info = node.get("licenseInfo") or {}
    desc = re.sub(r"\s+", " ", (node.get("description") or "").strip())
    evidence_url = (
        f"https://github.com/{full_name}/blob/{default_branch}/{evidence_path}"
        if evidence_path
        else node["url"]
    )
    return {
        "full_name": full_name,
        "url": node["url"],
        "description": desc,
        "stars": int(node.get("stargazerCount") or 0),
        "forks": int(node.get("forkCount") or 0),
        "watchers": int((node.get("watchers") or {}).get("totalCount") or 0),
        "open_issues": int((node.get("issues") or {}).get("totalCount") or 0),
        "language": lang_obj.get("name") or "Unknown",
        "language_color": lang_obj.get("color") or "#6e7681",
        "topics": topics,
        "created_at": node.get("createdAt"),
        "updated_at": node.get("updatedAt"),
        "pushed_at": node.get("pushedAt"),
        "is_archived": bool(node.get("isArchived")),
        "is_fork": bool(node.get("isFork")),
        "parent": parent_name,
        "github_spdx": lic_info.get("spdxId") or "NONE",
        "default_branch": default_branch,
        "verification": verification_status,
        "category": category,
        "license_version": license_version or detect_mitnc_version(variant, evidence_path),
        "license_variant": variant,
        "cites_spdx_ref": cites_spdx,
        "copyright_holder": copyright_holder,
        "evidence_path": evidence_path,
        "evidence_url": evidence_url,
        "sources": sorted(set(cand.get("sources") or [])),
        "first_seen_at": prev["first_seen_at"] if prev and prev.get("first_seen_at") else now,
        "last_verified_at": now,
    }


def _not_found_aliases(errors: list[dict[str, Any]] | None) -> set[str]:
    missing: set[str] = set()
    for err in errors or []:
        if err.get("type") == "NOT_FOUND":
            path_vals = err.get("path") or []
            if path_vals and isinstance(path_vals[0], str):
                missing.add(path_vals[0])
    return missing


def verify_candidates_graphql(
    client: GitHubClient,
    candidates: dict[str, dict[str, Any]],
    existing_by_key: dict[str, dict[str, Any]],
    batch_size: int = 35,
    max_verify: int | None = None,
    incremental: bool = False,
    metadata_batch_size: int = 50,
) -> list[dict[str, Any]]:
    names = [entry["full_name"] for entry in candidates.values()]
    # Prioritize spec, ecosystem, previously known repos, and code_search hits
    def priority(fn: str) -> tuple[int, str]:
        k = fn.lower()
        if k == SPEC_REPO.lower():
            return (0, k)
        if fn in KNOWN_ECOSYSTEM_REPOS:
            return (1, k)
        if k in existing_by_key:
            return (2, k)
        srcs = " ".join(candidates[k]["sources"])
        if "code_search:" in srcs and "filename:LICENSE" in srcs:
            return (3, k)
        if "code_search:" in srcs:
            return (4, k)
        return (5, k)

    names.sort(key=priority)
    if max_verify is not None:
        names = names[:max_verify]

    now = utc_now_iso()
    verified: list[dict[str, Any]] = []
    full_verify_names: list[str] = []

    if incremental and existing_by_key:
        fast_candidates: list[str] = []
        for fn in names:
            k = fn.lower()
            prev = existing_by_key.get(k)
            if (
                prev
                and prev.get("verification") == "confirmed_license"
                and prev.get("pushed_at")
                and prev.get("evidence_path")
                and prev.get("default_branch")
            ):
                fast_candidates.append(fn)
            else:
                full_verify_names.append(fn)

        log(
            f"Incremental mode: metadata-refreshing {len(fast_candidates)} confirmed_license repos "
            f"(batch_size={metadata_batch_size}); full blob check queued for {len(full_verify_names)} repos."
        )
        reused = 0
        requeued = 0
        carried_on_err = 0
        recheck_grace_sec = 36 * 3600  # Avoid hammering 1,500+ pushed repos every single run

        for start in range(0, len(fast_candidates), metadata_batch_size):
            batch = fast_candidates[start : start + metadata_batch_size]
            res = client.graphql(build_graphql_metadata_query(batch))
            if not res or not isinstance(res.get("data"), dict):
                log(f"  Metadata batch {start}..{start + len(batch)} failed; carrying forward previous records.")
                for fn in batch:
                    prev = existing_by_key.get(fn.lower())
                    if prev:
                        verified.append(dict(prev))
                        carried_on_err += 1
                continue
            data = res["data"]
            not_found = _not_found_aliases(res.get("errors"))
            for idx, requested_name in enumerate(batch):
                alias = f"r{idx}"
                node = data.get(alias)
                prev = existing_by_key.get(requested_name.lower())
                if not node:
                    if alias in not_found:
                        continue
                    if prev:
                        verified.append(dict(prev))
                        carried_on_err += 1
                    continue
                if node.get("isPrivate"):
                    continue
                full_name = node["nameWithOwner"]
                default_branch = (node.get("defaultBranchRef") or {}).get("name") or "main"
                # Fast-path: unchanged push/branch OR recently verified within grace window (still refreshes stars!)
                recently_verified = False
                if prev and prev.get("last_verified_at") and default_branch == prev.get("default_branch"):
                    try:
                        lv_dt = dt.datetime.fromisoformat(str(prev["last_verified_at"]).replace("Z", "+00:00"))
                        age_sec = (dt.datetime.now(dt.timezone.utc) - lv_dt).total_seconds()
                        recently_verified = age_sec < recheck_grace_sec
                    except Exception:
                        recently_verified = False
                if prev and default_branch == prev.get("default_branch") and (
                    node.get("pushedAt") == prev.get("pushed_at") or recently_verified
                ):
                    cand = candidates.get(requested_name.lower()) or candidates.get(full_name.lower()) or {
                        "sources": prev.get("sources") or [],
                        "evidence_paths": [],
                    }
                    # Preserve original last_verified_at when skipping blob check so grace window ages accurately
                    keep_ts = prev.get("last_verified_at") or now
                    rec = _build_record_from_node(
                        node,
                        cand,
                        prev,
                        verification_status=prev["verification"],
                        evidence_path=prev.get("evidence_path"),
                        variant=prev.get("license_variant"),
                        license_version=infer_record_version(prev),
                        cites_spdx=bool(prev.get("cites_spdx_ref")),
                        copyright_holder=prev.get("copyright_holder"),
                        now=keep_ts,
                    )
                    if prev.get("prev_license"):
                        rec["prev_license"] = prev["prev_license"]
                    if prev.get("adopted_at"):
                        rec["adopted_at"] = prev["adopted_at"]
                    if prev.get("upgraded_from_10"):
                        rec["upgraded_from_10"] = True
                    verified.append(rec)
                    reused += 1
                else:
                    full_verify_names.append(full_name)
                    record_candidate(candidates, full_name, "pushed_at_changed")
                    requeued += 1
            if (start // metadata_batch_size) % 10 == 0 or start + metadata_batch_size >= len(fast_candidates):
                log(
                    f"  Metadata checked {min(start + metadata_batch_size, len(fast_candidates))}/{len(fast_candidates)} "
                    f"(reused={reused}, requeued={requeued}, carried_on_err={carried_on_err})"
                )
    else:
        full_verify_names = names

    # Deduplicate full_verify_names while preserving priority order
    seen_full: set[str] = set()
    dedup_full: list[str] = []
    for fn in full_verify_names:
        k = fn.lower()
        if k not in seen_full:
            seen_full.add(k)
            dedup_full.append(fn)
    full_verify_names = dedup_full

    # Keep full blob batch size tight (15 repos/request) to avoid GitHub GraphQL 502/504 timeouts
    effective_batch_size = min(batch_size, 15) if incremental else min(batch_size, 20)
    log(f"Verifying {len(full_verify_names)} candidate repositories via full GraphQL (batch_size={effective_batch_size})...")

    for start in range(0, len(full_verify_names), effective_batch_size):
        batch = full_verify_names[start : start + effective_batch_size]
        query = build_graphql_batch_query(batch)
        res = client.graphql(query)
        if not res or not isinstance(res.get("data"), dict):
            # Fallback: try smaller chunks to isolate problematic repo names
            log(f"  Batch {start}..{start + len(batch)} failed; retrying in chunks of 5")
            for sub_start in range(0, len(batch), 5):
                sub = batch[sub_start : sub_start + 5]
                sub_res = client.graphql(build_graphql_batch_query(sub))
                if sub_res and isinstance(sub_res.get("data"), dict):
                    _process_graphql_batch(sub, sub_res["data"], candidates, existing_by_key, verified, now)
                else:
                    for fn in sub:
                        prev = existing_by_key.get(fn.lower())
                        if prev:
                            verified.append(dict(prev))
            continue
        _process_graphql_batch(batch, res["data"], candidates, existing_by_key, verified, now)
        if (start // effective_batch_size) % 15 == 0 or start + effective_batch_size >= len(full_verify_names):
            log(f"  Verified {min(start + effective_batch_size, len(full_verify_names))}/{len(full_verify_names)} (kept={len(verified)})")

    return verified


def _process_graphql_batch(
    batch: list[str],
    data: dict[str, Any],
    candidates: dict[str, dict[str, Any]],
    existing_by_key: dict[str, dict[str, Any]],
    verified: list[dict[str, Any]],
    now: str,
) -> None:
    for idx, requested_name in enumerate(batch):
        node = data.get(f"r{idx}")
        if not node or node.get("isPrivate"):
            continue
        full_name = node["nameWithOwner"]
        cand = candidates.get(requested_name.lower()) or candidates.get(full_name.lower()) or {
            "sources": [],
            "evidence_paths": [],
        }
        prev = existing_by_key.get(full_name.lower()) or existing_by_key.get(requested_name.lower())

        default_branch = (node.get("defaultBranchRef") or {}).get("name") or "main"
        parent_name = (node.get("parent") or {}).get("nameWithOwner")
        is_spec_fork = bool(node.get("isFork") and parent_name and parent_name.lower() == SPEC_REPO.lower())

        # Check root license blobs first
        lic_candidates = [
            ("LICENSE", (node.get("lic") or {}).get("text")),
            ("LICENSE.md", (node.get("lic_md") or {}).get("text")),
            ("LICENSE.MD", (node.get("lic_MD") or {}).get("text")),
            ("LICENSE.txt", (node.get("lic_txt") or {}).get("text")),
            ("LICENSE-MITNC", (node.get("lic_mitnc") or {}).get("text")),
            ("LICENSE-MITNC-1.1", (node.get("lic_mitnc11") or {}).get("text")),
            ("LICENSE-MITNC-1.0", (node.get("lic_mitnc10") or {}).get("text")),
            ("LICENCE", (node.get("lic_uk") or {}).get("text")),
            ("license", (node.get("lic_lower") or {}).get("text")),
            ("license.txt", (node.get("lic_lower_txt") or {}).get("text")),
        ]

        verification_status = "unverified"
        evidence_path: str | None = None
        variant: str | None = None
        license_version: str | None = None
        cites_spdx = False
        copyright_holder: str | None = None
        fetched_root_lic_texts: dict[str, str] = {}

        for fname, text in lic_candidates:
            if text:
                fetched_root_lic_texts[fname] = text
            ok, var, spdx_hit, ver = classify_license_text(text)
            if ok:
                verification_status = "confirmed_license"
                evidence_path = fname
                variant = var
                license_version = ver
                cites_spdx = spdx_hit
                copyright_holder = extract_copyright_holder(text)
                break

        # Next check if a fetched root license file only contains a badge/link declaration
        if verification_status == "unverified":
            for fname, text in fetched_root_lic_texts.items():
                if classify_metadata_text(text):
                    ver = detect_mitnc_version(text, fname)
                    verification_status = "confirmed_metadata"
                    evidence_path = fname
                    license_version = ver
                    variant = f"MITNC-{ver} (Badge/Link in {fname})"
                    cites_spdx = bool(re.search(r"LicenseRef-MITNC-1\.[01]", text, re.IGNORECASE))
                    break

        # Next check if Code Search found a genuine non-fetched LICENSE* file (e.g. subdirectory)
        if verification_status == "unverified":
            for ep in cand.get("evidence_paths") or []:
                if ep in fetched_root_lic_texts:
                    continue
                if not is_real_license_path(ep):
                    continue
                ver = detect_mitnc_version(ep, " ".join(cand.get("sources") or []))
                license_version = ver
                if "/" in ep:
                    verification_status = "confirmed_subdir"
                    evidence_path = ep
                    variant = f"MITNC-{ver} (Subdir/Package)"
                else:
                    verification_status = "confirmed_license"
                    evidence_path = ep
                    variant = f"MITNC-{ver} (Custom Filename)"
                break

        # Next check metadata files and README
        if verification_status == "unverified":
            meta_candidates = [
                ("pyproject.toml", (node.get("pyproject") or {}).get("text")),
                ("package.json", (node.get("pkgjson") or {}).get("text")),
                ("Cargo.toml", (node.get("cargo") or {}).get("text")),
                ("README.md", (node.get("readme") or {}).get("text")),
            ]
            for fname, text in meta_candidates:
                if classify_metadata_text(text):
                    if fname in ("pyproject.toml", "package.json", "Cargo.toml"):
                        verification_status = "confirmed_metadata"
                    else:
                        # README badge or explicit LicenseRef-MITNC declaration
                        if text and re.search(
                            r"(LicenseRef-MITNC-1\.[01]|img\.shields\.io/badge/License-MITNC|licensed under.{0,40}MITNC)",
                            text,
                            re.IGNORECASE,
                        ):
                            verification_status = "confirmed_metadata"
                    if verification_status == "confirmed_metadata":
                        ver = detect_mitnc_version(text, fname)
                        evidence_path = fname
                        license_version = ver
                        variant = f"MITNC-{ver} ({fname})"
                        cites_spdx = bool(text and re.search(r"LicenseRef-MITNC-1\.[01]", text, re.IGNORECASE))
                        break

        # Skip pure unverified mentions so catalog stays high signal
        if verification_status == "unverified":
            continue

        record = _build_record_from_node(
            node,
            cand,
            prev,
            verification_status=verification_status,
            evidence_path=evidence_path,
            variant=variant,
            license_version=license_version,
            cites_spdx=cites_spdx,
            copyright_holder=copyright_holder,
            now=now,
        )
        verified.append(record)


def deduplicate_and_sort(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_key: dict[str, dict[str, Any]] = {}
    rank = {"confirmed_license": 3, "confirmed_subdir": 2, "confirmed_metadata": 1}
    for rec in records:
        k = rec["full_name"].lower()
        existing = by_key.get(k)
        if existing is None or rank.get(rec["verification"], 0) > rank.get(existing["verification"], 0):
            by_key[k] = rec
    out = list(by_key.values())
    out.sort(key=lambda r: (r["category"] != "spec", -r["stars"], r["full_name"].lower()))
    return out


# Lightweight root LICENSE history + previous-license classification (for Sankey migration chart)
PREV_LICENSE_CACHE = DATA_DIR / "license_migrations.json"

PREV_LICENSE_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("Apache-2.0", re.compile(r"apache\s+license.{0,40}version\s+2\.0|apache-2\.0", re.IGNORECASE | re.DOTALL)),
    ("AGPL-3.0", re.compile(r"gnu\s+affero\s+general\s+public\s+license", re.IGNORECASE)),
    ("LGPL", re.compile(r"gnu\s+lesser\s+general\s+public\s+license", re.IGNORECASE)),
    ("GPL-3.0", re.compile(r"gnu\s+general\s+public\s+license.{0,50}version\s+3", re.IGNORECASE | re.DOTALL)),
    ("GPL-2.0", re.compile(r"gnu\s+general\s+public\s+license.{0,50}version\s+2", re.IGNORECASE | re.DOTALL)),
    ("MPL-2.0", re.compile(r"mozilla\s+public\s+license.{0,40}2\.0", re.IGNORECASE | re.DOTALL)),
    ("BSD-3-Clause", re.compile(r"neither\s+the\s+name\s+of|bsd\s+3-clause", re.IGNORECASE)),
    ("BSD-2-Clause", re.compile(r"redistribution\s+and\s+use\s+in\s+source\s+and\s+binary\s+forms", re.IGNORECASE)),
    ("ISC", re.compile(r"isc\s+license|permission\s+to\s+use,\s+copy,\s+modify,\s+and/or\s+distribute\s+this\s+software\s+for\s+any\s+purpose", re.IGNORECASE)),
    ("Unlicense", re.compile(r"this\s+is\s+free\s+and\s+unencumbered\s+software\s+released\s+into\s+the\s+public\s+domain", re.IGNORECASE)),
    ("CC0-1.0", re.compile(r"cc0\s+1\.0\s+universal|creative\s+commons\s+zero", re.IGNORECASE)),
    ("CC-BY", re.compile(r"creative\s+commons\s+attribution", re.IGNORECASE)),
    ("MulanPSL-2.0", re.compile(r"mulan\s+permissive\s+software\s+license", re.IGNORECASE)),
    ("MIT", re.compile(r"mit\s+license|permission\s+is\s+hereby\s+granted,\s+free\s+of\s+charge,\s+to\s+any\s+person\s+obtaining\s+a\s+copy", re.IGNORECASE)),
]


def classify_previous_license_text(text: str | None) -> str:
    """Classify the pre-MITNC LICENSE blob text into a normalized license bucket."""
    if not text or not text.strip():
        return "None / New"
    # Skip MITNC itself if we accidentally hit an older MITNC revision
    is_mitnc, _, _, _ = classify_license_text(text)
    if is_mitnc:
        return "MITNC"
    for label, pat in PREV_LICENSE_PATTERNS:
        if pat.search(text):
            return label
    return "Other / Custom"


def build_graphql_migration_history_query(items: list[tuple[str, str]]) -> str:
    """Fetch recent commit history of root license file (no blobs yet — fast)."""
    fragments: list[str] = []
    for idx, (full_name, evidence_path) in enumerate(items):
        owner, name = full_name.split("/", 1)
        path_esc = json.dumps(evidence_path)
        fragments.append(
            f"""r{idx}: repository(owner: {json.dumps(owner)}, name: {json.dumps(name)}) {{
  nameWithOwner
  defaultBranchRef {{
    target {{
      ... on Commit {{
        history(first: 6, path: {path_esc}) {{
          nodes {{ oid committedDate messageHeadline }}
        }}
      }}
    }}
  }}
}}"""
        )
    return "query {\n" + "\n".join(fragments) + "\n}"


def build_graphql_blob_at_oid_query(items: list[tuple[str, str, str]]) -> str:
    """Fetch text of evidence_path at specific commit oid (for pre-MITNC license detection)."""
    fragments: list[str] = []
    for idx, (full_name, oid, evidence_path) in enumerate(items):
        owner, name = full_name.split("/", 1)
        expr = json.dumps(f"{oid}:{evidence_path}")
        fragments.append(
            f"""r{idx}: repository(owner: {json.dumps(owner)}, name: {json.dumps(name)}) {{
  obj: object(expression: {expr}) {{ ... on Blob {{ text }} }}
}}"""
        )
    return "query {\n" + "\n".join(fragments) + "\n}"


def load_migration_cache() -> dict[str, dict[str, Any]]:
    if not PREV_LICENSE_CACHE.exists():
        return {}
    try:
        raw = json.loads(PREV_LICENSE_CACHE.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except Exception:
        return {}


def save_migration_cache(cache: dict[str, dict[str, Any]]) -> None:
    PREV_LICENSE_CACHE.write_text(
        json.dumps(cache, separators=(",", ":"), ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def enrich_license_migrations(
    client: GitHubClient,
    records: list[dict[str, Any]],
    *,
    max_probe: int = 800,
    time_budget_sec: float = 180.0,
) -> dict[str, dict[str, Any]]:
    """Incrementally resolve previous LICENSE and adoption date for confirmed_license adopters."""
    cache = load_migration_cache()
    start_ts = time.time()

    # Apply cached fields first
    to_probe: list[tuple[int, int, str, str]] = []
    for r in records:
        if r.get("category") != "adopter" or r.get("verification") != "confirmed_license":
            continue
        k = r["full_name"].lower()
        cached = cache.get(k)
        if cached:
            r["prev_license"] = cached.get("prev")
            r["adopted_at"] = cached.get("adopted_at")
            if cached.get("upgraded_from_10"):
                r["upgraded_from_10"] = True
            continue
        ep = r.get("evidence_path") or "LICENSE"
        is_pre_existing = 0 if (r.get("created_at") or "") < "2026-12-19" else 1
        to_probe.append((is_pre_existing, -int(r.get("stars") or 0), r["full_name"], ep))

    # Prioritize pre-existing high-star repos first for highest-signal Sankey data
    to_probe.sort()
    batch_items = [(fn, ep) for _, _, fn, ep in to_probe[:max_probe]]
    if not batch_items:
        return cache

    log(f"Probing LICENSE migration history for {len(batch_items)} repos (cached={len(cache)}, remaining={len(to_probe) - len(batch_items)})...")
    by_key = {r["full_name"].lower(): r for r in records}

    # Step 1: fetch commit history (40 repos/batch)
    blob_requests: list[tuple[str, str, str, str | None, bool]] = []  # (fn, hist_oid, ep, latest_date, upgraded_from_10)
    for start in range(0, len(batch_items), 40):
        if time.time() - start_ts > time_budget_sec:
            log("  Migration probe time budget reached; will continue next run.")
            break
        chunk = batch_items[start : start + 40]
        res = client.graphql(build_graphql_migration_history_query(chunk))
        if not res or not isinstance(res.get("data"), dict):
            continue
        data = res["data"]
        for idx, (fn, ep) in enumerate(chunk):
            node = data.get(f"r{idx}") or {}
            target = ((node.get("defaultBranchRef") or {}).get("target") or {})
            hist = ((target.get("history") or {}).get("nodes") or [])
            if not hist:
                continue
            k = fn.lower()
            rec = by_key.get(k)
            if not rec:
                continue
            # Identify earliest MITNC-looking commit vs pre-MITNC commit
            adopted_at = hist[0].get("committedDate")
            upgraded_from_10 = False
            # Scan commit headlines from newest to oldest
            mitnc_start_idx = 0
            for i, c in enumerate(hist):
                hl = str(c.get("messageHeadline") or "")
                if re.search(r"mitnc|no[\s_-]*claude|no[\s_-]*capture", hl, re.IGNORECASE):
                    adopted_at = c.get("committedDate")
                    mitnc_start_idx = i
                    if re.search(r"1\.0|no[\s_-]*claude", hl, re.IGNORECASE) and rec.get("license_version") == "1.1":
                        upgraded_from_10 = True
                elif i > 0:
                    break
            # Pick the commit right before the MITNC commit (or oldest fetched if still MITNC)
            prev_idx = mitnc_start_idx + 1
            if prev_idx < len(hist):
                blob_requests.append((fn, hist[prev_idx]["oid"], ep, adopted_at, upgraded_from_10))
            else:
                # Repo started directly with this single LICENSE commit
                created = rec.get("created_at") or ""
                prev_label = "No prior LICENSE" if created >= "2026-12-19" else "Initial commit"
                entry = {"prev": prev_label, "adopted_at": adopted_at, "upgraded_from_10": upgraded_from_10}
                cache[k] = entry
                rec["prev_license"] = prev_label
                rec["adopted_at"] = adopted_at
                if upgraded_from_10:
                    rec["upgraded_from_10"] = True

    # Step 2: fetch pre-MITNC LICENSE blob texts (30 repos/batch)
    for start in range(0, len(blob_requests), 30):
        if time.time() - start_ts > time_budget_sec:
            break
        chunk = blob_requests[start : start + 30]
        res = client.graphql(build_graphql_blob_at_oid_query([(fn, oid, ep) for fn, oid, ep, _, _ in chunk]))
        if not res or not isinstance(res.get("data"), dict):
            continue
        data = res["data"]
        for idx, (fn, oid, ep, adopted_at, upgraded_from_10) in enumerate(chunk):
            node = data.get(f"r{idx}") or {}
            text = ((node.get("obj") or {}).get("text") or "")
            prev_label = classify_previous_license_text(text)
            if prev_label == "MITNC":
                upgraded_from_10 = True
                prev_label = "MITNC-1.0"
            k = fn.lower()
            entry = {"prev": prev_label, "adopted_at": adopted_at, "upgraded_from_10": upgraded_from_10}
            cache[k] = entry
            rec = by_key.get(k)
            if rec:
                rec["prev_license"] = prev_label
                rec["adopted_at"] = adopted_at
                if upgraded_from_10:
                    rec["upgraded_from_10"] = True

    save_migration_cache(cache)
    log(f"  Migration cache updated: total={len(cache)} entries.")
    return cache


def compute_stats(
    records: list[dict[str, Any]],
    existing_keys: set[str],
    now: str,
    candidate_count: int,
    token_source: str,
    code_search_used: bool,
) -> dict[str, Any]:
    spec_record = next((r for r in records if r["category"] == "spec"), None)
    spec_forks = [r for r in records if r["category"] == "spec_fork"]
    ecosystem = [r for r in records if r["category"] == "ecosystem"]
    adopters = [r for r in records if r["category"] == "adopter"]

    active_all = [r for r in records if r["category"] != "spec_fork"]
    lang_counter = Counter(r["language"] for r in adopters if r["language"] and r["language"] != "Unknown")
    verification_counter = Counter(r["verification"] for r in adopters)
    variant_counter = Counter(r["license_variant"] or "Unknown" for r in adopters)
    version_counter = Counter(infer_record_version(r) for r in adopters)
    created_day_counter = Counter((r.get("created_at") or "")[:10] for r in adopters if r.get("created_at"))
    first_seen_counter = Counter((r.get("first_seen_at") or "")[:10] for r in adopters if r.get("first_seen_at"))
    new_repos = [
        r["full_name"]
        for r in adopters
        if r["full_name"].lower() not in existing_keys
    ]

    # Migration & cohort aggregates (unique owners, new vs migrated, previous license flow)
    owner_set = {r["full_name"].split("/", 1)[0].lower() for r in adopters if "/" in r["full_name"]}
    pre_existing_count = sum(1 for r in adopters if (r.get("created_at") or "") < "2026-12-19")
    new_repo_count = len(adopters) - pre_existing_count
    prev_lic_counter = Counter(
        r["prev_license"] for r in adopters if r.get("prev_license") and r["prev_license"] not in ("None / New",)
    )
    migrated_v10_to_v11 = sum(1 for r in adopters if r.get("upgraded_from_10"))
    # Adoption day histogram (from real adopted_at commit date where probed)
    adopted_day_counter = Counter(
        str(r["adopted_at"])[:10] for r in adopters if r.get("adopted_at") and str(r["adopted_at"])[:10] >= "2026-12-18"
    )
    # Sankey flow links: prev_license -> current license_version
    flow_counter: Counter[tuple[str, str]] = Counter()
    for r in adopters:
        prev_l = r.get("prev_license")
        if not prev_l or prev_l == "None / New":
            continue
        tgt = f"MITNC-{infer_record_version(r)}"
        flow_counter[(prev_l, tgt)] += 1
    migration_flows = [
        {"from": src, "to": tgt, "count": cnt}
        for (src, tgt), cnt in flow_counter.most_common()
    ]

    return {
        "generated_at": now,
        "spec_repo": SPEC_REPO,
        "spec_stars": spec_record["stars"] if spec_record else 0,
        "spec_forks": spec_record["forks"] if spec_record else 0,
        "candidate_count": candidate_count,
        "total_verified": len(active_all),
        "adopter_count": len(adopters),
        "unique_owners_count": len(owner_set),
        "pre_existing_repos_count": pre_existing_count,
        "new_repos_count": new_repo_count,
        "migrated_v10_to_v11_count": migrated_v10_to_v11,
        "migration_probed_count": sum(1 for r in adopters if r.get("prev_license")),
        "v1_0_count": version_counter.get("1.0", 0),
        "v1_1_count": version_counter.get("1.1", 0),
        "ecosystem_count": len(ecosystem),
        "spec_fork_count": len(spec_forks),
        "confirmed_license_count": verification_counter.get("confirmed_license", 0),
        "confirmed_subdir_count": verification_counter.get("confirmed_subdir", 0),
        "confirmed_metadata_count": verification_counter.get("confirmed_metadata", 0),
        "adopter_total_stars": sum(r["stars"] for r in adopters),
        "adopter_archived_count": sum(1 for r in adopters if r["is_archived"]),
        "cites_spdx_ref_count": sum(1 for r in adopters if r["cites_spdx_ref"]),
        "new_adopters_this_run": len(new_repos),
        "token_source": token_source,
        "code_search_used": code_search_used,
        "versions": {
            "1.0": version_counter.get("1.0", 0),
            "1.1": version_counter.get("1.1", 0),
        },
        "prev_licenses": [
            {"license": lic, "count": cnt}
            for lic, cnt in prev_lic_counter.most_common()
        ],
        "migration_flows": migration_flows,
        "by_adopted_day": dict(sorted(adopted_day_counter.items())),
        "top_languages": [
            {"language": lang, "count": count}
            for lang, count in lang_counter.most_common(15)
        ],
        "variants": [
            {"variant": var, "count": count}
            for var, count in variant_counter.most_common()
        ],
        "by_first_seen_day": dict(sorted(first_seen_counter.items())),
        "top_created_days": dict(created_day_counter.most_common(10)),
    }


def append_history(stats: dict[str, Any]) -> list[dict[str, Any]]:
    history: list[dict[str, Any]] = []
    if HISTORY_JSON.exists():
        try:
            history = json.loads(HISTORY_JSON.read_text(encoding="utf-8"))
        except Exception:
            history = []
    snapshot = {
        "timestamp": stats["generated_at"],
        "date": stats["generated_at"][:10],
        "spec_stars": stats["spec_stars"],
        "total_verified": stats["total_verified"],
        "adopter_count": stats["adopter_count"],
        "v1_0_count": stats.get("v1_0_count", 0),
        "v1_1_count": stats.get("v1_1_count", 0),
        "confirmed_license_count": stats["confirmed_license_count"],
        "confirmed_subdir_count": stats["confirmed_subdir_count"],
        "confirmed_metadata_count": stats["confirmed_metadata_count"],
        "adopter_total_stars": stats["adopter_total_stars"],
    }
    # Keep at most one snapshot per hour if run frequently, always replacing identical hour
    hour_key = snapshot["timestamp"][:13]
    if history and str(history[-1].get("timestamp", ""))[:13] == hour_key:
        history[-1] = snapshot
    else:
        history.append(snapshot)
    history = history[-365:]
    HISTORY_JSON.write_text(json.dumps(history, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return history


def write_csv(records: list[dict[str, Any]]) -> None:
    fields = [
        "full_name",
        "category",
        "verification",
        "stars",
        "forks",
        "language",
        "license_version",
        "license_variant",
        "cites_spdx_ref",
        "copyright_holder",
        "github_spdx",
        "evidence_path",
        "evidence_url",
        "created_at",
        "pushed_at",
        "first_seen_at",
        "is_archived",
        "is_fork",
        "topics",
        "description",
        "url",
    ]
    with REPOS_CSV.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for r in records:
            if r["category"] == "spec_fork":
                continue
            row = {k: r.get(k, "") for k in fields}
            row["topics"] = ";".join(r.get("topics") or [])
            writer.writerow(row)


def load_existing() -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    existing_by_key: dict[str, dict[str, Any]] = {}
    candidates: dict[str, dict[str, Any]] = {}
    if REPOS_JSON.exists():
        try:
            payload = json.loads(REPOS_JSON.read_text(encoding="utf-8"))
            for r in payload.get("repos") or []:
                fn = r.get("full_name")
                if not fn:
                    continue
                existing_by_key[fn.lower()] = r
                record_candidate(candidates, fn, "existing_catalog", r.get("evidence_path"))
        except Exception as exc:
            log(f"Warning: failed to load existing {REPOS_JSON}: {exc}")
    if DISCOVERY_CACHE.exists():
        try:
            cached = json.loads(DISCOVERY_CACHE.read_text(encoding="utf-8"))
            for entry in cached.get("candidates") or []:
                fn = entry.get("full_name")
                if not fn:
                    continue
                for src in entry.get("sources") or ["cache"]:
                    record_candidate(candidates, fn, src)
                for ep in entry.get("evidence_paths") or []:
                    record_candidate(candidates, fn, "cache", ep)
        except Exception:
            pass
    # Always include canonical spec and known ecosystem repos
    record_candidate(candidates, SPEC_REPO, "seed")
    for fn in KNOWN_ECOSYSTEM_REPOS:
        record_candidate(candidates, fn, "seed")
    return existing_by_key, candidates


def save_discovery_cache(candidates: dict[str, dict[str, Any]], now: str) -> None:
    payload = {
        "updated_at": now,
        "count": len(candidates),
        "candidates": sorted(candidates.values(), key=lambda c: c["full_name"].lower()),
    }
    DISCOVERY_CACHE.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Collect and verify MITNC-1.0 repositories on GitHub.")
    parser.add_argument("--mode", choices=("auto", "full", "quick"), default="auto")
    parser.add_argument("--max-verify", type=int, default=None, help="Cap number of candidates verified (debug/fast runs).")
    parser.add_argument("--skip-code-search", action="store_true")
    parser.add_argument("--skip-repo-search", action="store_true")
    parser.add_argument("--incremental", action="store_true", help="Only re-fetch license blobs for new/changed repos.")
    parser.add_argument("--full-reverify", action="store_true", help="Force full 13-blob GraphQL re-verification for every repo.")
    parser.add_argument("--probe-migrations", type=int, default=400, help="Max repos to probe for previous LICENSE history per run (0 to skip).")
    args = parser.parse_args()

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    token, token_source = get_token()
    if not token:
        log("ERROR: No GitHub token found. Set MITNC_GH_TOKEN, GITHUB_TOKEN, or run `gh auth login`.")
        return 1

    existing_by_key, candidates = load_existing()
    existing_keys = set(existing_by_key.keys())

    mode = args.mode
    if mode == "auto":
        # Default scheduled runs use fast incremental discovery even when MITNC_GH_TOKEN is present,
        # while still querying Code Search for fresh candidates (never spending 45m re-sharding).
        mode = "quick" if (args.incremental and bool(existing_by_key)) else ("full" if token_source in ("MITNC_GH_TOKEN", "gh_cli") else "quick")

    log(f"Starting MITNC (1.0 & 1.1) collection (mode={mode}, token_source={token_source})")
    client = GitHubClient(token)
    if mode == "quick":
        client.fast_fail_code_search_retry_sec = 60.0
    if args.skip_code_search:
        client.code_search_available = False

    incremental = (args.incremental or (mode == "quick" and bool(existing_by_key))) and not args.full_reverify
    log(f"Loaded {len(existing_by_key)} existing records and {len(candidates)} seeded candidates (incremental={incremental}).")

    if not args.skip_repo_search:
        discover_via_repo_search(client, candidates, max_pages=5 if mode == "full" else 3)

    if client.code_search_available and not args.skip_code_search:
        discover_via_code_search(client, candidates, mode=mode)
    code_search_used = client.code_search_hits > 0

    now = utc_now_iso()
    save_discovery_cache(candidates, now)
    log(f"Total unique candidates discovered: {len(candidates)}")

    verified = verify_candidates_graphql(
        client,
        candidates,
        existing_by_key,
        batch_size=35,
        max_verify=args.max_verify,
        incremental=incremental,
    )
    verified = deduplicate_and_sort(verified)
    if args.probe_migrations > 0:
        enrich_license_migrations(client, verified, max_probe=args.probe_migrations)
    stats = compute_stats(
        verified,
        existing_keys=existing_keys,
        now=now,
        candidate_count=len(candidates),
        token_source=token_source,
        code_search_used=code_search_used,
    )

    payload = {
        "schema_version": 2,
        "generated_at": now,
        "license_id": "LicenseRef-MITNC-1.1",
        "supported_versions": ["1.0", "1.1"],
        "spec_url": f"https://github.com/{SPEC_REPO}",
        "stats": stats,
        "repos": verified,
    }
    REPOS_JSON.write_text(json.dumps(payload, separators=(",", ":"), ensure_ascii=False) + "\n", encoding="utf-8")
    STATS_JSON.write_text(json.dumps(stats, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    write_csv(verified)
    append_history(stats)

    log(
        f"Done! requests={client.requests_made} verified={stats['total_verified']} "
        f"adopters={stats['adopter_count']} (v1.0={stats['v1_0_count']}, v1.1={stats['v1_1_count']}) "
        f"confirmed_license={stats['confirmed_license_count']} "
        f"subdir={stats['confirmed_subdir_count']} metadata={stats['confirmed_metadata_count']} "
        f"ecosystem={stats['ecosystem_count']} spec_forks_filtered={stats['spec_fork_count']} "
        f"new={stats['new_adopters_this_run']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
