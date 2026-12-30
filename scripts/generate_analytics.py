#!/usr/bin/env python3
"""Generate broadcast-ready analytics charts for README & OG sharing:
- docs/sankey-migration.png (+ .svg): Previous OSS license -> MITNC 1.0 / 1.1 flow
- docs/analytics-breakdown.png (+ .svg): 2x2 grid (Cohort, Versions, Top Languages, Adoption by Day)
"""

from __future__ import annotations

import html
import json
import math
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DOCS_DIR = ROOT / "docs"
STATS_JSON = DATA_DIR / "stats.json"
REPOS_JSON = DATA_DIR / "repos.json"

SCALE = 2
W, H = 1200, 560

LIC_COLORS: dict[str, tuple[int, int, int]] = {
    "MIT": (96, 165, 250),           # Blue
    "Apache-2.0": (251, 146, 60),    # Orange
    "GPL-3.0": (52, 211, 153),       # Emerald
    "GPL-2.0": (45, 212, 191),       # Teal
    "BSD-3-Clause": (167, 139, 250), # Purple
    "BSD-2-Clause": (192, 132, 252), # Violet
    "AGPL-3.0": (244, 114, 182),     # Pink
    "MPL-2.0": (250, 204, 21),       # Yellow
    "ISC": (56, 189, 248),           # Sky
    "MITNC-1.0": (255, 92, 92),      # Crimson
    "MITNC-1.1": (251, 146, 60),     # Amber-Orange
    "LGPL": (134, 239, 172),
    "Unlicense": (148, 163, 184),
    "Other / Custom": (148, 163, 184),
    "Initial commit": (100, 116, 139),
    "No prior LICENSE": (100, 116, 139),
}


def find_font(candidates: list[tuple[str, int | None]], size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path_str, index in candidates:
        p = Path(path_str)
        if p.exists():
            try:
                if index is not None:
                    return ImageFont.truetype(str(p), size=size, index=index)
                return ImageFont.truetype(str(p), size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def load_fonts() -> dict[str, Any]:
    bold_sans = [
        ("/System/Library/Fonts/HelveticaNeue.ttc", 1),
        ("/System/Library/Fonts/Avenir Next.ttc", 2),
        ("/System/Library/Fonts/Helvetica.ttc", 1),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", None),
        ("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", None),
        ("/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf", None),
    ]
    regular_sans = [
        ("/System/Library/Fonts/HelveticaNeue.ttc", 0),
        ("/System/Library/Fonts/Avenir Next.ttc", 0),
        ("/System/Library/Fonts/Helvetica.ttc", 0),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", None),
        ("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", None),
    ]
    mono = [
        ("/System/Library/Fonts/Menlo.ttc", 0),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", None),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", None),
        ("/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf", None),
    ]
    return {
        "eyebrow": find_font(mono, 12 * SCALE),
        "title": find_font(bold_sans, 23 * SCALE),
        "sub": find_font(regular_sans, 13 * SCALE),
        "node": find_font(bold_sans, 13 * SCALE),
        "val": find_font(mono, 12 * SCALE),
        "panel_title": find_font(mono, 12 * SCALE),
        "kpi": find_font(bold_sans, 28 * SCALE),
        "small": find_font(regular_sans, 12 * SCALE),
        "foot": find_font(mono, 11 * SCALE),
    }


def _hex(rgb: tuple[int, int, int]) -> str:
    return f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"


def _bezier_ribbon(
    x0: float,
    y0_top: float,
    y0_bot: float,
    x1: float,
    y1_top: float,
    y1_bot: float,
    steps: int = 36,
) -> list[tuple[float, float]]:
    cx = (x0 + x1) / 2.0
    top_pts: list[tuple[float, float]] = []
    bot_pts: list[tuple[float, float]] = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1.0 - t
        # Cubic bezier with horizontal tangents at endpoints
        x = (mt**3) * x0 + 3 * (mt**2) * t * cx + 3 * mt * (t**2) * cx + (t**3) * x1
        yt = (mt**3) * y0_top + 3 * (mt**2) * t * y0_top + 3 * mt * (t**2) * y1_top + (t**3) * y1_top
        yb = (mt**3) * y0_bot + 3 * (mt**2) * t * y0_bot + 3 * mt * (t**2) * y1_bot + (t**3) * y1_bot
        top_pts.append((x, yt))
        bot_pts.append((x, yb))
    return top_pts + list(reversed(bot_pts))


def _prepare_sankey_data(stats: dict[str, Any]) -> tuple[list[tuple[str, int]], list[tuple[str, int]], list[dict[str, Any]]]:
    raw_flows = stats.get("migration_flows") or []
    # Keep top 8 known previous licenses (skip "Initial commit" / "No prior LICENSE" only if enough real migrations exist)
    real_flows = [
        f
        for f in raw_flows
        if f.get("from") not in ("Initial commit", "No prior LICENSE", "None / New")
        and not (str(f.get("from") or "") == str(f.get("to") or ""))
    ]
    use_flows = real_flows if sum(int(f.get("count") or 0) for f in real_flows) >= 20 else raw_flows

    src_totals: dict[str, int] = {}
    for f in use_flows:
        src = str(f.get("from") or "Other / Custom")
        src_totals[src] = src_totals.get(src, 0) + int(f.get("count") or 0)

    top_srcs = sorted(src_totals.items(), key=lambda kv: -kv[1])[:7]
    keep_src_names = {k for k, _ in top_srcs}

    agg: dict[tuple[str, str], int] = {}
    for f in use_flows:
        src = str(f.get("from") or "Other / Custom")
        if src not in keep_src_names:
            src = "Other / Custom"
        tgt = str(f.get("to") or "MITNC-1.0")
        agg[(src, tgt)] = agg.get((src, tgt), 0) + int(f.get("count") or 0)

    left_totals: dict[str, int] = {}
    right_totals: dict[str, int] = {}
    flows: list[dict[str, Any]] = []
    for (src, tgt), cnt in sorted(agg.items(), key=lambda kv: -kv[1]):
        if cnt <= 0:
            continue
        left_totals[src] = left_totals.get(src, 0) + cnt
        right_totals[tgt] = right_totals.get(tgt, 0) + cnt
        flows.append({"from": src, "to": tgt, "count": cnt})

    left_nodes = sorted(left_totals.items(), key=lambda kv: -kv[1])
    right_nodes = sorted(right_totals.items(), key=lambda kv: kv[0])
    return left_nodes, right_nodes, flows


def render_sankey_png(stats: dict[str, Any], out_path: Path) -> None:
    cw, ch = W * SCALE, H * SCALE
    img = Image.new("RGBA", (cw, ch), (11, 13, 18, 255))
    fonts = load_fonts()

    # Outer border
    layer = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ImageDraw.Draw(layer).rounded_rectangle(
        (16 * SCALE, 16 * SCALE, cw - 16 * SCALE, ch - 16 * SCALE),
        radius=20 * SCALE,
        outline=(44, 52, 72, 195),
        width=int(1.5 * SCALE),
    )
    img = Image.alpha_composite(img, layer)
    draw = ImageDraw.Draw(img)

    draw.text((40 * SCALE, 32 * SCALE), "MITNC Radar · License Migration Flow (Sankey)", font=fonts["title"], fill=(241, 245, 249, 255))
    gen = str(stats.get("generated_at") or "").replace("T", " ").replace("Z", "")[:16]
    rh = f"UPDATED {gen} UTC"
    rb = draw.textbbox((0, 0), rh, font=fonts["eyebrow"])
    draw.text((cw - 40 * SCALE - (rb[2] - rb[0]), 40 * SCALE), rh, font=fonts["eyebrow"], fill=(148, 163, 184, 255))

    left_nodes, right_nodes, flows = _prepare_sankey_data(stats)
    total_flow = sum(v for _, v in left_nodes)
    probed = int(stats.get("migration_probed_count") or 0)
    v10_to_v11 = int(stats.get("migrated_v10_to_v11_count") or 0)

    sub_txt = (
        f"Real git-history audit of pre-MITNC LICENSE files ({total_flow:,} relicensed repos from {probed:,} top probed · "
        f"{v10_to_v11:,} verified v1.0 -> v1.1 upgrades)"
    )
    draw.text((40 * SCALE, 66 * SCALE), sub_txt, font=fonts["sub"], fill=(152, 162, 184, 255))

    # Plot card
    px0, py0, px1, py1 = 40 * SCALE, 100 * SCALE, cw - 40 * SCALE, ch - 60 * SCALE
    card_layer = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ImageDraw.Draw(card_layer).rounded_rectangle(
        (px0, py0, px1, py1),
        radius=16 * SCALE,
        fill=(18, 22, 32, 232),
        outline=(52, 60, 82, 190),
        width=int(1.5 * SCALE),
    )
    img = Image.alpha_composite(img, card_layer)
    draw = ImageDraw.Draw(img)

    if total_flow == 0 or not left_nodes or not right_nodes:
        draw.text((px0 + 40 * SCALE, (py0 + py1) // 2), "Migration history probe pending — run scripts/collect.py --probe-migrations 600", font=fonts["node"], fill=(148, 163, 184, 255))
    else:
        bar_w = 24 * SCALE
        left_x = px0 + 215 * SCALE
        right_x = px1 - 215 * SCALE - bar_w
        inner_t = py0 + 30 * SCALE
        inner_b = py1 - 30 * SCALE
        avail_h = inner_b - inner_t
        gap_l = 14 * SCALE
        gap_r = 28 * SCALE

        # Ensure every node has enough vertical height for its 2-line label (min 28px),
        # then normalize heights proportionally to fit exactly inside avail_h.
        min_l_h = 26 * SCALE
        raw_l = [max((avail_h - gap_l * max(len(left_nodes) - 1, 0)) * (cnt / total_flow), min_l_h) for _, cnt in left_nodes]
        scale_l = (avail_h - gap_l * max(len(left_nodes) - 1, 0)) / max(sum(raw_l), 1.0)
        left_pos: dict[str, tuple[float, float]] = {}
        cur_y = float(inner_t)
        for (name, _), rh in zip(left_nodes, raw_l):
            nh = rh * scale_l
            left_pos[name] = (cur_y, cur_y + nh)
            cur_y += nh + gap_l

        min_r_h = 44 * SCALE
        raw_r = [max((avail_h - gap_r * max(len(right_nodes) - 1, 0)) * (cnt / total_flow), min_r_h) for _, cnt in right_nodes]
        scale_r = (avail_h - gap_r * max(len(right_nodes) - 1, 0)) / max(sum(raw_r), 1.0)
        right_pos: dict[str, tuple[float, float]] = {}
        cur_y = float(inner_t)
        for (name, _), rh in zip(right_nodes, raw_r):
            nh = rh * scale_r
            right_pos[name] = (cur_y, cur_y + nh)
            cur_y += nh + gap_r

        # Normalize flow slices so ribbons sit tightly inside each node's actual height
        l_offsets = {name: left_pos[name][0] for name, _ in left_nodes}
        r_offsets = {name: right_pos[name][0] for name, _ in right_nodes}
        l_totals = dict(left_nodes)
        r_totals = dict(right_nodes)

        # Draw ribbons on transparent overlay for smooth blending (largest first so thin strands stay crisp)
        ribbon_layer = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        rd = ImageDraw.Draw(ribbon_layer)
        for f in sorted(flows, key=lambda x: -x["count"]):
            src, tgt, cnt = f["from"], f["to"], f["count"]
            if src not in left_pos or tgt not in right_pos:
                continue
            lh = (left_pos[src][1] - left_pos[src][0]) * (cnt / max(l_totals[src], 1))
            rh = (right_pos[tgt][1] - right_pos[tgt][0]) * (cnt / max(r_totals[tgt], 1))
            y0t, y0b = l_offsets[src], l_offsets[src] + lh
            y1t, y1b = r_offsets[tgt], r_offsets[tgt] + rh
            l_offsets[src] = y0b
            r_offsets[tgt] = y1b
            poly = _bezier_ribbon(left_x + bar_w, y0t, y0b, right_x, y1t, y1b)
            rgb = LIC_COLORS.get(src, (148, 163, 184))
            rd.polygon(poly, fill=(*rgb, 132))
        img = Image.alpha_composite(img, ribbon_layer)
        draw = ImageDraw.Draw(img)

        # Draw left & right nodes + collision-free single-line/compact labels
        for name, cnt in left_nodes:
            y0, y1 = left_pos[name]
            rgb = LIC_COLORS.get(name, (148, 163, 184))
            draw.rounded_rectangle((left_x, int(y0), left_x + bar_w, int(y1)), radius=5 * SCALE, fill=(*rgb, 255))
            pct = cnt / total_flow * 100
            cy = (y0 + y1) / 2.0
            if (y1 - y0) >= 34 * SCALE:
                lb = draw.textbbox((0, 0), name, font=fonts["node"])
                sb = draw.textbbox((0, 0), f"{cnt:,} ({pct:.1f}%)", font=fonts["val"])
                draw.text((left_x - 14 * SCALE - (lb[2] - lb[0]), int(cy - 15 * SCALE)), name, font=fonts["node"], fill=(241, 245, 249, 255))
                draw.text((left_x - 14 * SCALE - (sb[2] - sb[0]), int(cy + 2 * SCALE)), f"{cnt:,} ({pct:.1f}%)", font=fonts["val"], fill=(148, 163, 184, 255))
            else:
                compact = f"{name}  {cnt:,}"
                cb = draw.textbbox((0, 0), compact, font=fonts["val"])
                draw.text((left_x - 14 * SCALE - (cb[2] - cb[0]), int(cy - 8 * SCALE)), compact, font=fonts["val"], fill=(226, 232, 240, 255))

        for name, cnt in right_nodes:
            y0, y1 = right_pos[name]
            rgb = LIC_COLORS.get(name, (255, 92, 92))
            draw.rounded_rectangle((right_x, int(y0), right_x + bar_w, int(y1)), radius=5 * SCALE, fill=(*rgb, 255))
            pct = cnt / total_flow * 100
            lbl = name
            sub = f"{cnt:,} ({pct:.1f}%)"
            cy = (y0 + y1) / 2.0
            draw.text((right_x + bar_w + 14 * SCALE, int(cy - 14 * SCALE)), lbl, font=fonts["node"], fill=(241, 245, 249, 255))
            draw.text((right_x + bar_w + 14 * SCALE, int(cy + 3 * SCALE)), sub, font=fonts["val"], fill=(*rgb, 255))

    foot_left = "Source: root LICENSE git history via GitHub GraphQL · Sample expands every scheduled run"
    draw.text((40 * SCALE, ch - 40 * SCALE), foot_left, font=fonts["foot"], fill=(138, 150, 174, 255))
    fr = "data/license_migrations.json"
    frb = draw.textbbox((0, 0), fr, font=fonts["foot"])
    draw.text((cw - 40 * SCALE - (frb[2] - frb[0]), ch - 40 * SCALE), fr, font=fonts["foot"], fill=(104, 116, 140, 255))

    out_img = img.convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_img.save(out_path, format="PNG", optimize=True)


def render_sankey_svg(stats: dict[str, Any], out_path: Path) -> None:
    left_nodes, right_nodes, flows = _prepare_sankey_data(stats)
    total_flow = sum(v for _, v in left_nodes)
    gen = html.escape(str(stats.get("generated_at") or "").replace("T", " ").replace("Z", "")[:16]) + " UTC"
    parts = []
    if total_flow > 0 and left_nodes and right_nodes:
        bar_w = 24
        left_x = 250
        right_x = 926
        inner_t, inner_b = 136, 470
        avail_h = inner_b - inner_t
        gap_l, gap_r = 14, 28
        usable_l = avail_h - gap_l * max(len(left_nodes) - 1, 0)
        usable_r = avail_h - gap_r * max(len(right_nodes) - 1, 0)

        left_pos: dict[str, tuple[float, float]] = {}
        cy = float(inner_t)
        for name, cnt in left_nodes:
            nh = max(usable_l * (cnt / total_flow), 14)
            left_pos[name] = (cy, cy + nh)
            cy += nh + gap_l

        right_pos: dict[str, tuple[float, float]] = {}
        cy = float(inner_t)
        for name, cnt in right_nodes:
            nh = max(usable_r * (cnt / total_flow), 28)
            right_pos[name] = (cy, cy + nh)
            cy += nh + gap_r

        l_off = {n: left_pos[n][0] for n, _ in left_nodes}
        r_off = {n: right_pos[n][0] for n, _ in right_nodes}
        l_tot = dict(left_nodes)
        r_tot = dict(right_nodes)

        for f in flows:
            src, tgt, cnt = f["from"], f["to"], f["count"]
            if src not in left_pos or tgt not in right_pos:
                continue
            lh = (left_pos[src][1] - left_pos[src][0]) * (cnt / max(l_tot[src], 1))
            rh = (right_pos[tgt][1] - right_pos[tgt][0]) * (cnt / max(r_tot[tgt], 1))
            y0t, y0b = l_off[src], l_off[src] + lh
            y1t, y1b = r_off[tgt], r_off[tgt] + rh
            l_off[src], r_off[tgt] = y0b, y1b
            x0, x1 = left_x + bar_w, right_x
            mx = (x0 + x1) / 2.0
            col = _hex(LIC_COLORS.get(src, (148, 163, 184)))
            d = f"M{x0},{y0t:.1f} C{mx},{y0t:.1f} {mx},{y1t:.1f} {x1},{y1t:.1f} L{x1},{y1b:.1f} C{mx},{y1b:.1f} {mx},{y0b:.1f} {x0},{y0b:.1f} Z"
            parts.append(f'<path d="{d}" fill="{col}" fill-opacity="0.45"><title>{html.escape(src)} → {html.escape(tgt)}: {cnt:,}</title></path>')

        for name, cnt in left_nodes:
            y0, y1 = left_pos[name]
            col = _hex(LIC_COLORS.get(name, (148, 163, 184)))
            mid = (y0 + y1) / 2.0
            parts.append(f'<rect x="{left_x}" y="{y0:.1f}" width="{bar_w}" height="{y1 - y0:.1f}" rx="5" fill="{col}"/>')
            parts.append(f'<text x="{left_x - 12}" y="{mid - 2:.1f}" text-anchor="end" fill="#f1f5f9" font-size="13" font-weight="700" font-family="system-ui, sans-serif">{html.escape(name)}</text>')
            parts.append(f'<text x="{left_x - 12}" y="{mid + 14:.1f}" text-anchor="end" fill="#94a3b8" font-size="11" font-family="ui-monospace, monospace">{cnt:,} ({cnt/total_flow*100:.1f}%)</text>')

        for name, cnt in right_nodes:
            y0, y1 = right_pos[name]
            col = _hex(LIC_COLORS.get(name, (255, 92, 92)))
            mid = (y0 + y1) / 2.0
            parts.append(f'<rect x="{right_x}" y="{y0:.1f}" width="{bar_w}" height="{y1 - y0:.1f}" rx="5" fill="{col}"/>')
            parts.append(f'<text x="{right_x + bar_w + 12}" y="{mid - 2:.1f}" fill="#f1f5f9" font-size="13" font-weight="700" font-family="system-ui, sans-serif">{html.escape(name)}</text>')
            parts.append(f'<text x="{right_x + bar_w + 12}" y="{mid + 14:.1f}" fill="{col}" font-size="11" font-family="ui-monospace, monospace">{cnt:,} ({cnt/total_flow*100:.1f}%)</text>')

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
  <rect width="{W}" height="{H}" fill="#0b0d12"/>
  <rect x="16" y="16" width="{W - 32}" height="{H - 32}" rx="20" fill="none" stroke="#2c3448" stroke-width="1.5"/>
  <text x="40" y="52" fill="#f1f5f9" font-size="22" font-weight="800" font-family="system-ui, sans-serif">MITNC Radar · License Migration Flow (Sankey)</text>
  <text x="{W - 40}" y="52" text-anchor="end" fill="#94a3b8" font-size="12" font-family="ui-monospace, monospace">UPDATED {gen}</text>
  <rect x="40" y="100" width="1120" height="400" rx="16" fill="#121620" stroke="#343c52" stroke-width="1.5"/>
  {"".join(parts)}
</svg>
"""
    out_path.write_text(svg, encoding="utf-8")


def render_breakdown_png(stats: dict[str, Any], out_path: Path) -> None:
    """2x2 media-ready dashboard: Pre-existing vs New, Version Share, Top Languages, Daily Created Cohort."""
    bw, bh = 1200, 620
    cw, ch = bw * SCALE, bh * SCALE
    img = Image.new("RGBA", (cw, ch), (11, 13, 18, 255))
    fonts = load_fonts()

    border = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ImageDraw.Draw(border).rounded_rectangle(
        (16 * SCALE, 16 * SCALE, cw - 16 * SCALE, ch - 16 * SCALE),
        radius=20 * SCALE,
        outline=(44, 52, 72, 195),
        width=int(1.5 * SCALE),
    )
    img = Image.alpha_composite(img, border)
    draw = ImageDraw.Draw(img)

    draw.text((40 * SCALE, 30 * SCALE), "MITNC Radar · Ecosystem Breakdown", font=fonts["title"], fill=(241, 245, 249, 255))
    gen = str(stats.get("generated_at") or "").replace("T", " ").replace("Z", "")[:16]
    rh = f"UPDATED {gen} UTC"
    rb = draw.textbbox((0, 0), rh, font=fonts["eyebrow"])
    draw.text((cw - 40 * SCALE - (rb[2] - rb[0]), 38 * SCALE), rh, font=fonts["eyebrow"], fill=(148, 163, 184, 255))

    def card(box: tuple[int, int, int, int]) -> None:
        nonlocal img, draw
        cl = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        ImageDraw.Draw(cl).rounded_rectangle(box, radius=16 * SCALE, fill=(18, 22, 32, 232), outline=(52, 60, 82, 190), width=int(1.5 * SCALE))
        img = Image.alpha_composite(img, cl)
        draw = ImageDraw.Draw(img)

    p1 = (40 * SCALE, 80 * SCALE, 588 * SCALE, 326 * SCALE)
    p2 = (612 * SCALE, 80 * SCALE, cw - 40 * SCALE, 326 * SCALE)
    p3 = (40 * SCALE, 348 * SCALE, 588 * SCALE, ch - 46 * SCALE)
    p4 = (612 * SCALE, 348 * SCALE, cw - 40 * SCALE, ch - 46 * SCALE)

    adopters = max(int(stats.get("adopter_count") or 1), 1)
    pre = int(stats.get("pre_existing_repos_count") or 0)
    new_r = int(stats.get("new_repos_count") or max(adopters - pre, 0))
    owners = int(stats.get("unique_owners_count") or 0)
    v10 = int(stats.get("v1_0_count") or 0)
    v11 = int(stats.get("v1_1_count") or 0)
    v10_to_11 = int(stats.get("migrated_v10_to_v11_count") or 0)

    # Panel 1: Pre-existing vs New repos (stacked donut-free horizontal bar + unique owners)
    card(p1)
    draw.text((p1[0] + 24 * SCALE, p1[1] + 20 * SCALE), "MIGRATED VS NEW REPOSITORIES", font=fonts["panel_title"], fill=(148, 163, 184, 255))
    draw.text((p1[0] + 24 * SCALE, p1[1] + 46 * SCALE), f"{owners:,} unique owners", font=fonts["kpi"], fill=(241, 245, 249, 255))
    bar_x0, bar_y0, bar_w = p1[0] + 24 * SCALE, p1[1] + 106 * SCALE, (p1[2] - p1[0]) - 48 * SCALE
    bar_h = 26 * SCALE
    pre_w = int(bar_w * (pre / adopters))
    draw.rounded_rectangle((bar_x0, bar_y0, bar_x0 + bar_w, bar_y0 + bar_h), radius=999, fill=(32, 38, 54, 255))
    draw.rounded_rectangle((bar_x0, bar_y0, bar_x0 + max(pre_w, 16), bar_y0 + bar_h), radius=999, fill=(96, 165, 250, 255))
    draw.rounded_rectangle((bar_x0 + pre_w + 4 * SCALE, bar_y0, bar_x0 + bar_w, bar_y0 + bar_h), radius=999, fill=(255, 92, 92, 255))
    draw.text((bar_x0, bar_y0 + 44 * SCALE), f"● Pre-existing (< Dec 19): {pre:,} ({pre/adopters*100:.1f}%)", font=fonts["node"], fill=(147, 197, 253, 255))
    draw.text((bar_x0, bar_y0 + 72 * SCALE), f"● Created >= Dec 19: {new_r:,} ({new_r/adopters*100:.1f}%)", font=fonts["node"], fill=(252, 165, 165, 255))
    avg = adopters / max(owners, 1)
    draw.text((bar_x0, bar_y0 + 100 * SCALE), f"Average {avg:.2f} repos per owner", font=fonts["small"], fill=(148, 163, 184, 255))

    # Panel 2: MITNC-1.0 vs MITNC-1.1
    card(p2)
    draw.text((p2[0] + 24 * SCALE, p2[1] + 20 * SCALE), "LICENSE VERSION SPLIT", font=fonts["panel_title"], fill=(148, 163, 184, 255))
    draw.text((p2[0] + 24 * SCALE, p2[1] + 46 * SCALE), f"{v11/adopters*100:.1f}% on v1.1", font=fonts["kpi"], fill=(251, 146, 60, 255))
    bx0, by0, bw2 = p2[0] + 24 * SCALE, p2[1] + 106 * SCALE, (p2[2] - p2[0]) - 48 * SCALE
    v10_w = int(bw2 * (v10 / adopters))
    draw.rounded_rectangle((bx0, by0, bx0 + bw2, by0 + bar_h), radius=999, fill=(32, 38, 54, 255))
    draw.rounded_rectangle((bx0, by0, bx0 + max(v10_w, 16), by0 + bar_h), radius=999, fill=(255, 92, 92, 255))
    draw.rounded_rectangle((bx0 + v10_w + 4 * SCALE, by0, bx0 + bw2, by0 + bar_h), radius=999, fill=(251, 146, 60, 255))
    draw.text((bx0, by0 + 44 * SCALE), f"● MITNC-1.0 (NO CLAUDE): {v10:,} ({v10/adopters*100:.1f}%)", font=fonts["node"], fill=(252, 165, 165, 255))
    draw.text((bx0, by0 + 72 * SCALE), f"● MITNC-1.1 (No Capture): {v11:,} ({v11/adopters*100:.1f}%)", font=fonts["node"], fill=(253, 186, 116, 255))
    draw.text((bx0, by0 + 100 * SCALE), f"Verified v1.0 -> v1.1 upgrades (probed): {v10_to_11:,}", font=fonts["small"], fill=(148, 163, 184, 255))

    # Panel 3: Top 6 Languages bar chart
    card(p3)
    draw.text((p3[0] + 24 * SCALE, p3[1] + 18 * SCALE), "TOP PROGRAMMING LANGUAGES", font=fonts["panel_title"], fill=(148, 163, 184, 255))
    langs = (stats.get("top_languages") or [])[:6]
    max_l = max((int(x["count"]) for x in langs), default=1)
    l_cols = [(53, 114, 165), (241, 224, 90), (49, 120, 198), (222, 165, 132), (0, 173, 216), (227, 76, 38)]
    ry = p3[1] + 48 * SCALE
    lbar_x = p3[0] + 130 * SCALE
    lbar_w = (p3[2] - p3[0]) - 220 * SCALE
    for i, item in enumerate(langs):
        name = str(item["language"])
        cnt = int(item["count"])
        draw.text((p3[0] + 24 * SCALE, ry), name, font=fonts["small"], fill=(226, 232, 240, 255))
        draw.rounded_rectangle((lbar_x, ry + 3 * SCALE, lbar_x + lbar_w, ry + 13 * SCALE), radius=999, fill=(32, 38, 54, 255))
        fw = max(int(lbar_w * (cnt / max_l)), 10 * SCALE)
        draw.rounded_rectangle((lbar_x, ry + 3 * SCALE, lbar_x + fw, ry + 13 * SCALE), radius=999, fill=(*l_cols[i % len(l_cols)], 255))
        draw.text((lbar_x + lbar_w + 12 * SCALE, ry), f"{cnt:,}", font=fonts["val"], fill=(148, 163, 184, 255))
        ry += 28 * SCALE

    # Panel 4: Recent daily created repos (bar chart)
    card(p4)
    draw.text((p4[0] + 24 * SCALE, p4[1] + 18 * SCALE), "NEW REPOS BY CREATION DATE (UTC)", font=fonts["panel_title"], fill=(148, 163, 184, 255))
    created = sorted((stats.get("top_created_days") or {}).items(), key=lambda kv: kv[0])[-10:]
    if created:
        max_c = max(int(v) for _, v in created) or 1
        gx0 = p4[0] + 32 * SCALE
        gx1 = p4[2] - 28 * SCALE
        gy0 = p4[1] + 58 * SCALE
        gy1 = p4[3] - 40 * SCALE
        slot_w = (gx1 - gx0) / max(len(created), 1)
        bw_col = max(int(slot_w * 0.62), 10 * SCALE)
        for i, (day, val) in enumerate(created):
            v = int(val)
            ch_h = max(int((gy1 - gy0) * (v / max_c)), 4 * SCALE)
            cx = int(gx0 + i * slot_w + slot_w / 2)
            draw.rounded_rectangle((cx - bw_col // 2, gy1 - ch_h, cx + bw_col // 2, gy1), radius=5 * SCALE, fill=(61, 220, 151, 235))
            vb = draw.textbbox((0, 0), str(v), font=fonts["foot"])
            draw.text((cx - (vb[2] - vb[0]) // 2, gy1 - ch_h - 16 * SCALE), str(v), font=fonts["foot"], fill=(226, 232, 240, 255))
            db = draw.textbbox((0, 0), day[5:], font=fonts["foot"])
            draw.text((cx - (db[2] - db[0]) // 2, gy1 + 8 * SCALE), day[5:], font=fonts["foot"], fill=(148, 163, 184, 255))

    draw.text((40 * SCALE, ch - 30 * SCALE), "Verified via GitHub GraphQL · flashclub.github.io/mitnc-radar", font=fonts["foot"], fill=(138, 150, 174, 255))

    out_img = img.convert("RGB").resize((bw, bh), Image.Resampling.LANCZOS)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_img.save(out_path, format="PNG", optimize=True)


def generate_analytics_charts(stats: dict[str, Any] | None = None) -> dict[str, Path]:
    if stats is None:
        if STATS_JSON.exists():
            stats = json.loads(STATS_JSON.read_text(encoding="utf-8"))
        else:
            stats = json.loads(REPOS_JSON.read_text(encoding="utf-8"))["stats"]
    sankey_png = DOCS_DIR / "sankey-migration.png"
    sankey_svg = DOCS_DIR / "sankey-migration.svg"
    breakdown_png = DOCS_DIR / "analytics-breakdown.png"
    render_sankey_png(stats, sankey_png)
    render_sankey_svg(stats, sankey_svg)
    render_breakdown_png(stats, breakdown_png)
    return {
        "sankey_png": sankey_png,
        "sankey_svg": sankey_svg,
        "breakdown_png": breakdown_png,
    }


def main() -> int:
    paths = generate_analytics_charts()
    for k, p in paths.items():
        print(f"Generated {k}: {p} ({p.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
