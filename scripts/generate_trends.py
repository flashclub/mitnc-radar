#!/usr/bin/env python3
"""Generate daily trend charts (separate full-width charts + combined fallback) from data/history.json."""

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
HISTORY_JSON = DATA_DIR / "history.json"
STATS_JSON = DATA_DIR / "stats.json"

# Individual full-width chart dimensions (crisp and spacious in GitHub READMEs)
CHART_W, CHART_H = 1200, 460
# Legacy combined vertical stack dimensions
STACK_W, STACK_H = 1200, 860
SCALE = 2  # Supersample at 2x for razor-sharp curves and typography

# Notable collection/methodology events keyed by UTC date so spikes are never misleading.
ANNOTATION_EVENTS: dict[str, dict[str, str]] = {
    "2026-12-28": {
        "short": "Backfill: +v1.1 & sharded scan",
        "detail": "Added MITNC-1.1 (+1,351) & full sharded Code Search backfill",
        "tag": "+v1.1 & sharded backfill",
    },
}


def get_annotation_events() -> dict[str, dict[str, str]]:
    """Return copy of annotation events for reuse by render.py."""
    return {k: dict(v) for k, v in ANNOTATION_EVENTS.items()}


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
        "eyebrow": find_font(mono, 13 * SCALE),
        "title": find_font(bold_sans, 22 * SCALE),
        "panel_title": find_font(mono, 13 * SCALE),
        "panel_val": find_font(bold_sans, 30 * SCALE),
        "axis": find_font(mono, 12 * SCALE),
        "point": find_font(bold_sans, 13 * SCALE),
        "legend": find_font(regular_sans, 13 * SCALE),
        "note": find_font(bold_sans, 12 * SCALE),
        "foot": find_font(mono, 12 * SCALE),
    }


def aggregate_daily_history(history: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Collapse hourly/intraday snapshots to one latest row per UTC date with deltas."""
    by_day: dict[str, dict[str, Any]] = {}
    for row in history:
        day = str(row.get("date") or str(row.get("timestamp") or "")[:10])
        if not day:
            continue
        prev = by_day.get(day)
        if prev is None or str(row.get("timestamp") or "") >= str(prev.get("timestamp") or ""):
            by_day[day] = dict(row)
            by_day[day]["date"] = day

    days = [by_day[k] for k in sorted(by_day.keys())]
    prev_row: dict[str, Any] | None = None
    for row in days:
        event = ANNOTATION_EVENTS.get(row["date"])
        if event:
            row["event"] = dict(event)
        if prev_row is None:
            row["delta_adopters"] = None
            row["delta_confirmed_license"] = None
            row["delta_spec_stars"] = None
        else:
            row["delta_adopters"] = int(row.get("adopter_count") or 0) - int(prev_row.get("adopter_count") or 0)
            row["delta_confirmed_license"] = int(row.get("confirmed_license_count") or 0) - int(
                prev_row.get("confirmed_license_count") or 0
            )
            row["delta_spec_stars"] = int(row.get("spec_stars") or 0) - int(prev_row.get("spec_stars") or 0)
        prev_row = row
    return days


def _nice_bounds(values: list[int], headroom_frac: float = 0.24) -> tuple[int, int]:
    if not values:
        return 0, 100
    lo = min(values)
    hi = max(values)
    if lo == hi:
        pad = max(int(hi * 0.12), 10)
        return max(0, lo - pad), hi + pad
    span = hi - lo
    pad_lo = max(int(span * 0.18), 10)
    pad_hi = max(int(span * headroom_frac), 10)
    raw_lo = max(0, lo - pad_lo)
    raw_hi = hi + pad_hi
    step_unit = 10 ** max(0, int(math.floor(math.log10(max(raw_hi - raw_lo, 1)))) - 1)
    nice_lo = int(math.floor(raw_lo / step_unit) * step_unit)
    nice_hi = int(math.ceil(raw_hi / step_unit) * step_unit)
    if nice_hi <= nice_lo:
        nice_hi = nice_lo + max(step_unit, 10)
    return nice_lo, nice_hi


def _fmt_k(n: int) -> str:
    if n >= 1000:
        v = n / 1000.0
        return f"{v:.1f}k" if v < 100 else f"{v:.0f}k"
    return str(n)


def _fmt_signed(n: int | None) -> str:
    if n is None:
        return "—"
    return f"+{n:,}" if n >= 0 else f"{n:,}"


def _draw_dashed_line(
    draw: ImageDraw.ImageDraw,
    p0: tuple[int, int],
    p1: tuple[int, int],
    *,
    fill: tuple[int, int, int, int],
    width: int,
    dash: int,
    gap: int,
) -> None:
    dx = p1[0] - p0[0]
    dy = p1[1] - p0[1]
    dist = math.hypot(dx, dy)
    if dist < 1:
        return
    ux, uy = dx / dist, dy / dist
    pos = 0.0
    while pos < dist:
        end = min(pos + dash, dist)
        sx = int(round(p0[0] + ux * pos))
        sy = int(round(p0[1] + uy * pos))
        ex = int(round(p0[0] + ux * end))
        ey = int(round(p0[1] + uy * end))
        draw.line((sx, sy, ex, ey), fill=fill, width=width)
        pos += dash + gap


def _draw_line_panel(
    img: Image.Image,
    fonts: dict[str, Any],
    box: tuple[int, int, int, int],
    *,
    kicker: str,
    headline: str,
    delta_pill: str | None,
    days: list[dict[str, Any]],
    series: list[tuple[str, str, tuple[int, int, int], bool]],
    show_annotations: bool = False,
) -> Image.Image:
    """Draw one spacious dark chart card with grid, ticks, line/area fill, markers, legend, and event callouts."""
    x0, y0, x1, y1 = box
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.rounded_rectangle(
        box,
        radius=16 * SCALE,
        fill=(18, 22, 32, 232),
        outline=(52, 60, 82, 195),
        width=int(1.5 * SCALE),
    )
    img = Image.alpha_composite(img, layer)
    draw = ImageDraw.Draw(img)

    pad_l = 28 * SCALE
    pad_r = 28 * SCALE
    draw.text((x0 + pad_l, y0 + 22 * SCALE), kicker, font=fonts["panel_title"], fill=(148, 163, 184, 255))
    hb = draw.textbbox((x0 + pad_l, y0 + 44 * SCALE), headline, font=fonts["panel_val"])
    draw.text((x0 + pad_l, y0 + 44 * SCALE), headline, font=fonts["panel_val"], fill=(241, 245, 249, 255))

    if delta_pill:
        pb = draw.textbbox((0, 0), delta_pill, font=fonts["axis"])
        pw = (pb[2] - pb[0]) + 20 * SCALE
        ph = 26 * SCALE
        px0 = hb[2] + 14 * SCALE
        py0 = y0 + 49 * SCALE
        pill_layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        pld = ImageDraw.Draw(pill_layer)
        pld.rounded_rectangle(
            (px0, py0, px0 + pw, py0 + ph),
            radius=999,
            fill=(61, 220, 151, 34),
            outline=(61, 220, 151, 130),
            width=SCALE,
        )
        img = Image.alpha_composite(img, pill_layer)
        draw = ImageDraw.Draw(img)
        draw.text((px0 + 10 * SCALE, py0 + 5 * SCALE), delta_pill, font=fonts["axis"], fill=(110, 231, 183, 255))

    # Legend top-right
    lx = x1 - pad_r
    ly = y0 + 24 * SCALE
    for label, _, rgb, _ in reversed(series):
        lb = draw.textbbox((0, 0), label, font=fonts["legend"])
        lw = lb[2] - lb[0]
        lx -= lw
        draw.text((lx, ly), label, font=fonts["legend"], fill=(180, 190, 208, 255))
        lx -= 16 * SCALE
        draw.ellipse((lx, ly + 3 * SCALE, lx + 9 * SCALE, ly + 12 * SCALE), fill=(*rgb, 255))
        lx -= 18 * SCALE

    # Extra legend entry for annotated backfill/methodology marker
    has_events = show_annotations and any(str(r.get("date")) in ANNOTATION_EVENTS for r in days)
    if has_events:
        lbl = "Scope jump"
        lb = draw.textbbox((0, 0), lbl, font=fonts["legend"])
        lw = lb[2] - lb[0]
        lx -= lw
        draw.text((lx, ly), lbl, font=fonts["legend"], fill=(251, 191, 36, 255))
        lx -= 16 * SCALE
        draw.ellipse((lx, ly + 3 * SCALE, lx + 9 * SCALE, ly + 12 * SCALE), fill=(251, 191, 36, 255))

    # Plot area
    plot_l = x0 + 74 * SCALE
    plot_r = x1 - 44 * SCALE
    plot_t = y0 + 106 * SCALE
    plot_b = y1 - 48 * SCALE
    pw = max(plot_r - plot_l, 10)
    ph = max(plot_b - plot_t, 10)

    all_vals: list[int] = []
    for _, key, _, _ in series:
        for row in days:
            all_vals.append(int(row.get(key) or 0))
    y_lo, y_hi = _nice_bounds(all_vals, headroom_frac=0.30 if has_events else 0.24)
    y_span = max(y_hi - y_lo, 1)

    # Horizontal grid + Y ticks (4 steps)
    for i in range(5):
        frac = i / 4.0
        yy = int(plot_b - frac * ph)
        val = int(round(y_lo + frac * y_span))
        draw.line((plot_l, yy, plot_r, yy), fill=(42, 49, 68, 180), width=SCALE)
        lbl = _fmt_k(val)
        lb = draw.textbbox((0, 0), lbl, font=fonts["axis"])
        draw.text((plot_l - (lb[2] - lb[0]) - 12 * SCALE, yy - 8 * SCALE), lbl, font=fonts["axis"], fill=(120, 132, 156, 255))

    n = len(days)
    if n == 0:
        draw.text((plot_l + 20 * SCALE, plot_t + ph // 2), "Waiting for daily snapshots…", font=fonts["legend"], fill=(148, 163, 184, 255))
        return img

    def x_pos(idx: int) -> int:
        if n == 1:
            return plot_l + pw // 2
        pad_x = min(48 * SCALE, pw // max(n * 2, 4))
        return int(plot_l + pad_x + (idx / (n - 1)) * (pw - 2 * pad_x))

    def y_pos(val: int) -> int:
        return int(plot_b - ((val - y_lo) / y_span) * ph)

    # Highlight vertical dashed guide line for methodology/backfill jump dates
    event_indices: list[int] = []
    if has_events:
        guide_layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        gd = ImageDraw.Draw(guide_layer)
        for i, row in enumerate(days):
            if str(row.get("date")) in ANNOTATION_EVENTS:
                event_indices.append(i)
                ex = x_pos(i)
                if i > 0:
                    prev_x = x_pos(i - 1)
                    gd.rectangle((prev_x, plot_t, ex, plot_b), fill=(251, 146, 60, 22))
                _draw_dashed_line(
                    gd,
                    (ex, plot_t),
                    (ex, plot_b),
                    fill=(251, 191, 36, 175),
                    width=int(1.6 * SCALE),
                    dash=6 * SCALE,
                    gap=5 * SCALE,
                )
        img = Image.alpha_composite(img, guide_layer)
        draw = ImageDraw.Draw(img)

    # X-axis date labels (skip cleanly if dense)
    max_x_labels = 12
    step = max(1, math.ceil(n / max_x_labels))
    for i, row in enumerate(days):
        if i % step == 0 or i == n - 1 or i in event_indices:
            xx = x_pos(i)
            day_lbl = str(row["date"])[5:]  # MM-DD
            if i in event_indices:
                day_lbl = f"{day_lbl}*"
                color = (251, 191, 36, 255)
            else:
                color = (148, 163, 184, 255)
            db = draw.textbbox((0, 0), day_lbl, font=fonts["axis"])
            draw.text((xx - (db[2] - db[0]) // 2, plot_b + 14 * SCALE), day_lbl, font=fonts["axis"], fill=color)

    # Draw series (back-to-front so primary stays crisp on top)
    label_points = n <= 14
    primary_key = series[0][1]
    for s_idx, (_, key, rgb, fill_area) in enumerate(reversed(series)):
        pts = [(x_pos(i), y_pos(int(row.get(key) or 0)), int(row.get(key) or 0)) for i, row in enumerate(days)]
        xy = [(p[0], p[1]) for p in pts]
        if fill_area and len(xy) >= 2:
            poly = xy + [(xy[-1][0], plot_b), (xy[0][0], plot_b)]
            area_layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
            ald = ImageDraw.Draw(area_layer)
            ald.polygon(poly, fill=(*rgb, 36))
            img = Image.alpha_composite(img, area_layer)
            draw = ImageDraw.Draw(img)
        if len(xy) >= 2:
            for i in range(len(xy) - 1):
                seg_dashed = show_annotations and key == primary_key and (i + 1) in event_indices
                if seg_dashed:
                    _draw_dashed_line(
                        draw,
                        xy[i],
                        xy[i + 1],
                        fill=(251, 191, 36, 245),
                        width=int(3.0 * SCALE),
                        dash=8 * SCALE,
                        gap=6 * SCALE,
                    )
                else:
                    draw.line((xy[i], xy[i + 1]), fill=(*rgb, 255), width=int(3.0 * SCALE))
        is_primary = s_idx == len(series) - 1
        for i, (px, py, val) in enumerate(pts):
            is_event = is_primary and i in event_indices
            r = int((6.0 if is_event else (5.0 if is_primary else 3.8)) * SCALE)
            fill_rgb = (251, 191, 36) if is_event else rgb
            draw.ellipse((px - r - SCALE, py - r - SCALE, px + r + SCALE, py + r + SCALE), fill=(18, 22, 32, 255))
            draw.ellipse((px - r, py - r, px + r, py + r), fill=(*fill_rgb, 255))
            should_label = is_primary and (label_points or i == 0 or i == n - 1 or is_event)
            if should_label:
                val_txt = f"{val:,}"
                vb = draw.textbbox((0, 0), val_txt, font=fonts["point"])
                tw = vb[2] - vb[0]
                tx = max(plot_l, min(px - tw // 2, plot_r - tw))
                ty = py - 26 * SCALE if py - 26 * SCALE >= plot_t - 4 * SCALE else py + 12 * SCALE
                draw.text((tx, ty), val_txt, font=fonts["point"], fill=(254, 243, 199, 255) if is_event else (241, 245, 249, 255))

    # Draw callout badge pointing to each scope-jump segment
    if has_events:
        for i in event_indices:
            row = days[i]
            event = ANNOTATION_EVENTS[str(row["date"])]
            val = int(row.get(primary_key) or 0)
            px = x_pos(i)
            py = y_pos(val)
            prev_px = x_pos(i - 1) if i > 0 else px
            prev_val = int(days[i - 1].get(primary_key) or val) if i > 0 else val
            prev_py = y_pos(prev_val)
            mid_x = (prev_px + px) // 2
            mid_y = (prev_py + py) // 2

            note_txt = event["short"]
            nb = draw.textbbox((0, 0), note_txt, font=fonts["note"])
            nw = (nb[2] - nb[0]) + 22 * SCALE
            nh = (nb[3] - nb[1]) + 14 * SCALE
            # Place callout cleanly to the left of the jump segment in open sky area
            bx1 = min(px - 22 * SCALE, plot_r - 12 * SCALE)
            bx0 = max(plot_l + 12 * SCALE, bx1 - nw)
            bx1 = bx0 + nw
            by0 = max(plot_t + 10 * SCALE, min(mid_y - nh - 26 * SCALE, plot_b - nh - 16 * SCALE))
            by1 = by0 + nh

            call_layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
            cd = ImageDraw.Draw(call_layer)
            cd.line((bx1, (by0 + by1) // 2, mid_x, mid_y), fill=(251, 191, 36, 185), width=int(1.6 * SCALE))
            cd.rounded_rectangle(
                (bx0, by0, bx1, by1),
                radius=8 * SCALE,
                fill=(42, 30, 12, 238),
                outline=(251, 191, 36, 200),
                width=int(1.4 * SCALE),
            )
            img = Image.alpha_composite(img, call_layer)
            draw = ImageDraw.Draw(img)
            draw.text((bx0 + 11 * SCALE, by0 + 6 * SCALE), note_txt, font=fonts["note"], fill=(254, 243, 199, 255))

    return img


def _render_single_chart_png(
    days: list[dict[str, Any]],
    stats: dict[str, Any],
    out_path: Path,
    *,
    title: str,
    kicker: str,
    headline: str,
    delta_pill: str | None,
    series: list[tuple[str, str, tuple[int, int, int], bool]],
    foot_left: str,
    show_annotations: bool = False,
) -> None:
    cw, ch = CHART_W * SCALE, CHART_H * SCALE
    img = Image.new("RGBA", (cw, ch), (11, 13, 18, 255))

    border = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ImageDraw.Draw(border).rounded_rectangle(
        (16 * SCALE, 16 * SCALE, cw - 16 * SCALE, ch - 16 * SCALE),
        radius=20 * SCALE,
        outline=(44, 52, 72, 190),
        width=int(1.5 * SCALE),
    )
    img = Image.alpha_composite(img, border)

    fonts = load_fonts()
    draw = ImageDraw.Draw(img)
    draw.text((40 * SCALE, 32 * SCALE), title, font=fonts["title"], fill=(241, 245, 249, 255))
    gen = str(stats.get("generated_at") or "").replace("T", " ").replace("Z", "")[:16]
    right_hdr = f"UPDATED {gen} UTC  ·  EVERY 12H"
    rb = draw.textbbox((0, 0), right_hdr, font=fonts["eyebrow"])
    draw.text((cw - 40 * SCALE - (rb[2] - rb[0]), 38 * SCALE), right_hdr, font=fonts["eyebrow"], fill=(148, 163, 184, 255))

    panel_box = (40 * SCALE, 78 * SCALE, cw - 40 * SCALE, 396 * SCALE)
    img = _draw_line_panel(
        img,
        fonts,
        panel_box,
        kicker=kicker,
        headline=headline,
        delta_pill=delta_pill,
        days=days,
        series=series,
        show_annotations=show_annotations,
    )

    draw = ImageDraw.Draw(img)
    draw.text((40 * SCALE, ch - 44 * SCALE), foot_left, font=fonts["foot"], fill=(138, 150, 174, 255))
    foot_right = "data/history.json"
    frb = draw.textbbox((0, 0), foot_right, font=fonts["foot"])
    draw.text((cw - 40 * SCALE - (frb[2] - frb[0]), ch - 44 * SCALE), foot_right, font=fonts["foot"], fill=(104, 116, 140, 255))

    out_img = img.convert("RGB").resize((CHART_W, CHART_H), Image.Resampling.LANCZOS)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_img.save(out_path, format="PNG", optimize=True)


def render_trends_png(days: list[dict[str, Any]], stats: dict[str, Any], out_path: Path) -> None:
    """Stacked vertical combined chart (legacy docs/trends.png) with full-width panels."""
    cw, ch = STACK_W * SCALE, STACK_H * SCALE
    img = Image.new("RGBA", (cw, ch), (11, 13, 18, 255))
    border = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ImageDraw.Draw(border).rounded_rectangle(
        (16 * SCALE, 16 * SCALE, cw - 16 * SCALE, ch - 16 * SCALE),
        radius=20 * SCALE,
        outline=(44, 52, 72, 190),
        width=int(1.5 * SCALE),
    )
    img = Image.alpha_composite(img, border)

    fonts = load_fonts()
    draw = ImageDraw.Draw(img)
    draw.text((40 * SCALE, 30 * SCALE), "MITNC Radar · Daily Growth Trends (UTC)", font=fonts["title"], fill=(241, 245, 249, 255))
    gen = str(stats.get("generated_at") or "").replace("T", " ").replace("Z", "")[:16]
    right_hdr = f"UPDATED {gen} UTC  ·  EVERY 12H"
    rb = draw.textbbox((0, 0), right_hdr, font=fonts["eyebrow"])
    draw.text((cw - 40 * SCALE - (rb[2] - rb[0]), 36 * SCALE), right_hdr, font=fonts["eyebrow"], fill=(148, 163, 184, 255))

    latest = days[-1] if days else {}
    latest_adopters = int(latest.get("adopter_count") or stats.get("adopter_count") or 0)
    latest_spec = int(latest.get("spec_stars") or stats.get("spec_stars") or 0)
    d_adopt = latest.get("delta_adopters")
    d_spec = latest.get("delta_spec_stars")

    img = _draw_line_panel(
        img,
        fonts,
        (40 * SCALE, 76 * SCALE, cw - 40 * SCALE, 434 * SCALE),
        kicker="VERIFIED ADOPTERS (MITNC 1.0 + 1.1)",
        headline=f"{latest_adopters:,}",
        delta_pill=f"{_fmt_signed(d_adopt)} vs prev day" if d_adopt is not None else "Day 1 baseline",
        days=days,
        series=[
            ("Total Verified", "adopter_count", (255, 92, 92), True),
            ("Root LICENSE", "confirmed_license_count", (61, 220, 151), False),
        ],
        show_annotations=True,
    )

    img = _draw_line_panel(
        img,
        fonts,
        (40 * SCALE, 456 * SCALE, cw - 40 * SCALE, 796 * SCALE),
        kicker="CANONICAL SPEC STARS (the-shop/mitnc)",
        headline=f"{latest_spec:,}",
        delta_pill=f"{_fmt_signed(d_spec)} vs prev day" if d_spec is not None else "Day 1 baseline",
        days=days,
        series=[
            ("Spec Stars", "spec_stars", (251, 191, 36), True),
        ],
        show_annotations=False,
    )

    draw = ImageDraw.Draw(img)
    foot_left = (
        f"*Dashed segment on 12-28 marks scope expansion (+v1.1 & sharded Code Search backfill)  ·  "
        f"Combined adopter stars: {int(stats.get('adopter_total_stars') or 0):,}"
    )
    draw.text((40 * SCALE, ch - 44 * SCALE), foot_left, font=fonts["foot"], fill=(138, 150, 174, 255))
    foot_right = "data/history.json"
    frb = draw.textbbox((0, 0), foot_right, font=fonts["foot"])
    draw.text((cw - 40 * SCALE - (frb[2] - frb[0]), ch - 44 * SCALE), foot_right, font=fonts["foot"], fill=(104, 116, 140, 255))

    out_img = img.convert("RGB").resize((STACK_W, STACK_H), Image.Resampling.LANCZOS)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_img.save(out_path, format="PNG", optimize=True)


def _svg_polyline(
    days: list[dict[str, Any]],
    key: str,
    x0: float,
    y0: float,
    w: float,
    h: float,
    y_lo: int,
    y_hi: int,
) -> tuple[str, str, list[tuple[float, float, int]]]:
    n = len(days)
    y_span = max(y_hi - y_lo, 1)
    pts: list[tuple[float, float, int]] = []
    for i, row in enumerate(days):
        if n == 1:
            px = x0 + w / 2.0
        else:
            pad_x = min(48.0, w / max(n * 2, 4))
            px = x0 + pad_x + (i / (n - 1)) * (w - 2 * pad_x)
        val = int(row.get(key) or 0)
        py = y0 + h - ((val - y_lo) / y_span) * h
        pts.append((px, py, val))
    line_str = " ".join(f"{px:.1f},{py:.1f}" for px, py, _ in pts)
    area_str = f"{pts[0][0]:.1f},{y0 + h:.1f} {line_str} {pts[-1][0]:.1f},{y0 + h:.1f}" if len(pts) >= 2 else ""
    return line_str, area_str, pts


def _render_single_chart_svg(
    days: list[dict[str, Any]],
    stats: dict[str, Any],
    out_path: Path,
    *,
    title: str,
    kicker: str,
    headline: str,
    series: list[tuple[str, str, str, bool]],
    foot_left: str,
    show_annotations: bool = False,
) -> None:
    gen = html.escape(str(stats.get("generated_at") or "").replace("T", " ").replace("Z", "")[:16]) + " UTC"
    has_events = show_annotations and any(str(r.get("date")) in ANNOTATION_EVENTS for r in days)
    vals = [int(r.get(k) or 0) for _, k, _, _ in series for r in days]
    y_lo, y_hi = _nice_bounds(vals, headroom_frac=0.30 if has_events else 0.24)
    ox, oy, ow, oh = 40, 78, 1120, 318
    px0, py0, pw, ph = ox + 74, oy + 106, ow - 118, oh - 154

    parts = [
        f'<rect x="{ox}" y="{oy}" width="{ow}" height="{oh}" rx="16" fill="#121620" stroke="#343c52" stroke-width="1.5"/>',
        f'<text x="{ox + 28}" y="{oy + 34}" fill="#94a3b8" font-size="12" font-weight="700" font-family="ui-monospace, monospace">{html.escape(kicker)}</text>',
        f'<text x="{ox + 28}" y="{oy + 72}" fill="#f1f5f9" font-size="30" font-weight="800" font-family="system-ui, sans-serif">{html.escape(headline)}</text>',
    ]
    for i in range(5):
        frac = i / 4.0
        yy = py0 + ph - frac * ph
        v = int(round(y_lo + frac * (y_hi - y_lo)))
        parts.append(f'<line x1="{px0}" y1="{yy:.1f}" x2="{px0 + pw}" y2="{yy:.1f}" stroke="#2a3144" stroke-width="1"/>')
        parts.append(f'<text x="{px0 - 12}" y="{yy + 4:.1f}" text-anchor="end" fill="#78849c" font-size="11" font-family="ui-monospace, monospace">{_fmt_k(v)}</text>')

    event_indices = [i for i, r in enumerate(days) if has_events and str(r.get("date")) in ANNOTATION_EVENTS]
    n = len(days)

    def _x(i: int) -> float:
        if n == 1:
            return px0 + pw / 2.0
        pad_x = min(48.0, pw / max(n * 2, 4))
        return px0 + pad_x + (i / (n - 1)) * (pw - 2 * pad_x)

    def _y(val: int) -> float:
        return py0 + ph - ((val - y_lo) / max(y_hi - y_lo, 1)) * ph

    for i in event_indices:
        ex = _x(i)
        if i > 0:
            prev_x = _x(i - 1)
            parts.append(f'<rect x="{prev_x:.1f}" y="{py0}" width="{ex - prev_x:.1f}" height="{ph}" fill="#fb923c" fill-opacity="0.09"/>')
        parts.append(f'<line x1="{ex:.1f}" y1="{py0}" x2="{ex:.1f}" y2="{py0 + ph}" stroke="#fbbf24" stroke-opacity="0.7" stroke-width="1.5" stroke-dasharray="6,5"/>')

    primary_key = series[0][1]
    for idx, (_, k, color, fill_area) in enumerate(reversed(series)):
        if not days:
            continue
        line_str, area_str, pts = _svg_polyline(days, k, px0, py0, pw, ph, y_lo, y_hi)
        if fill_area and area_str:
            parts.append(f'<polygon points="{area_str}" fill="{color}" fill-opacity="0.14"/>')
        for i in range(len(pts) - 1):
            x1, y1_p, _ = pts[i]
            x2, y2_p, _ = pts[i + 1]
            if has_events and k == primary_key and (i + 1) in event_indices:
                parts.append(f'<line x1="{x1:.1f}" y1="{y1_p:.1f}" x2="{x2:.1f}" y2="{y2_p:.1f}" stroke="#fbbf24" stroke-width="3" stroke-dasharray="8,6"/>')
            else:
                parts.append(f'<line x1="{x1:.1f}" y1="{y1_p:.1f}" x2="{x2:.1f}" y2="{y2_p:.1f}" stroke="{color}" stroke-width="3"/>')
        for i, (cx, cy, val) in enumerate(pts):
            is_ev = idx == len(series) - 1 and i in event_indices
            c_fill = "#fbbf24" if is_ev else color
            parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{5.8 if is_ev else 4.6}" fill="{c_fill}" stroke="#121620" stroke-width="1.8"><title>{html.escape(str(days[i]["date"]))}: {val:,}</title></circle>')
            if idx == len(series) - 1 and (len(pts) <= 14 or i == 0 or i == len(pts) - 1 or is_ev):
                parts.append(f'<text x="{cx:.1f}" y="{max(py0 + 8, cy - 13):.1f}" text-anchor="middle" fill="{"#fef3c7" if is_ev else "#f1f5f9"}" font-size="12" font-weight="700" font-family="system-ui, sans-serif">{val:,}</text>')

    for i in event_indices:
        event = ANNOTATION_EVENTS[str(days[i]["date"])]
        px = _x(i)
        py = _y(int(days[i].get(primary_key) or 0))
        prev_px = _x(i - 1) if i > 0 else px
        prev_py = _y(int(days[i - 1].get(primary_key) or 0)) if i > 0 else py
        mx, my = (prev_px + px) / 2.0, (prev_py + py) / 2.0
        bx = max(px0 + 12, px - 246)
        by = max(py0 + 10, my - 56)
        parts.append(f'<line x1="{bx + 224:.1f}" y1="{by + 15:.1f}" x2="{mx:.1f}" y2="{my:.1f}" stroke="#fbbf24" stroke-width="1.5"/>')
        parts.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="224" height="30" rx="8" fill="#2a1e0c" stroke="#fbbf24" stroke-width="1.4"/>')
        parts.append(f'<text x="{bx + 112:.1f}" y="{by + 19:.1f}" text-anchor="middle" fill="#fef3c7" font-size="11.5" font-weight="700" font-family="system-ui, sans-serif">{html.escape(event["short"])}</text>')

    for i, row in enumerate(days):
        if n <= 12 or i % max(1, math.ceil(n / 12)) == 0 or i == n - 1 or i in event_indices:
            lbl = str(row["date"])[5:] + ("*" if i in event_indices else "")
            fill = "#fbbf24" if i in event_indices else "#94a3b8"
            parts.append(f'<text x="{_x(i):.1f}" y="{py0 + ph + 24}" text-anchor="middle" fill="{fill}" font-size="11.5" font-family="ui-monospace, monospace">{html.escape(lbl)}</text>')

    body = "\n  ".join(parts)
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{CHART_W}" height="{CHART_H}" viewBox="0 0 {CHART_W} {CHART_H}">
  <rect width="{CHART_W}" height="{CHART_H}" fill="#0b0d12"/>
  <rect x="16" y="16" width="{CHART_W - 32}" height="{CHART_H - 32}" rx="20" fill="none" stroke="#2c3448" stroke-width="1.5"/>
  <text x="40" y="52" fill="#f1f5f9" font-size="22" font-weight="800" font-family="system-ui, sans-serif">{html.escape(title)}</text>
  <text x="{CHART_W - 40}" y="52" text-anchor="end" fill="#94a3b8" font-size="12" font-family="ui-monospace, monospace">UPDATED {gen} · EVERY 12H</text>
  {body}
  <text x="40" y="{CHART_H - 32}" fill="#8a96ae" font-size="12" font-family="ui-monospace, monospace">{html.escape(foot_left)}</text>
  <text x="{CHART_W - 40}" y="{CHART_H - 32}" text-anchor="end" fill="#68748c" font-size="12" font-family="ui-monospace, monospace">data/history.json</text>
</svg>
"""
    out_path.write_text(svg, encoding="utf-8")


def generate_trends(history: list[dict[str, Any]] | None = None, stats: dict[str, Any] | None = None) -> dict[str, Path]:
    if history is None:
        history = json.loads(HISTORY_JSON.read_text(encoding="utf-8")) if HISTORY_JSON.exists() else []
    if stats is None:
        stats = json.loads(STATS_JSON.read_text(encoding="utf-8")) if STATS_JSON.exists() else {}
    days = aggregate_daily_history(history)
    latest = days[-1] if days else {}
    latest_adopters = int(latest.get("adopter_count") or stats.get("adopter_count") or 0)
    latest_spec = int(latest.get("spec_stars") or stats.get("spec_stars") or 0)
    d_adopt = latest.get("delta_adopters")
    d_spec = latest.get("delta_spec_stars")
    v10 = int(stats.get("v1_0_count") or (stats.get("versions") or {}).get("1.0") or 0)
    v11 = int(stats.get("v1_1_count") or (stats.get("versions") or {}).get("1.1") or 0)

    adopters_png = DOCS_DIR / "trends-adopters.png"
    adopters_svg = DOCS_DIR / "trends-adopters.svg"
    spec_png = DOCS_DIR / "trends-spec.png"
    spec_svg = DOCS_DIR / "trends-spec.svg"
    legacy_png = DOCS_DIR / "trends.png"
    legacy_svg = DOCS_DIR / "trends.svg"

    adopt_foot = f"*12-28 dashed jump = scope expansion (+v1.1 & sharded Code Search backfill)  ·  v1.0: {v10:,}  ·  v1.1: {v11:,}"
    spec_foot = f"Days tracked: {len(days)}  ·  Combined verified adopter stars: {int(stats.get('adopter_total_stars') or 0):,}"

    _render_single_chart_png(
        days,
        stats,
        adopters_png,
        title="MITNC Radar · Verified Adopters Trend (UTC)",
        kicker="VERIFIED ADOPTERS (MITNC 1.0 + 1.1)",
        headline=f"{latest_adopters:,}",
        delta_pill=f"{_fmt_signed(d_adopt)} vs prev day" if d_adopt is not None else "Day 1 baseline",
        series=[
            ("Total Verified", "adopter_count", (255, 92, 92), True),
            ("Root LICENSE", "confirmed_license_count", (61, 220, 151), False),
        ],
        foot_left=adopt_foot,
        show_annotations=True,
    )
    _render_single_chart_svg(
        days,
        stats,
        adopters_svg,
        title="MITNC Radar · Verified Adopters Trend (UTC)",
        kicker="VERIFIED ADOPTERS (MITNC 1.0 + 1.1)",
        headline=f"{latest_adopters:,}",
        series=[
            ("Total Verified", "adopter_count", "#ff5c5c", True),
            ("Root LICENSE", "confirmed_license_count", "#3ddc97", False),
        ],
        foot_left=adopt_foot,
        show_annotations=True,
    )

    _render_single_chart_png(
        days,
        stats,
        spec_png,
        title="MITNC Radar · Canonical Spec Stars (the-shop/mitnc)",
        kicker="CANONICAL SPEC STARS (the-shop/mitnc)",
        headline=f"{latest_spec:,}",
        delta_pill=f"{_fmt_signed(d_spec)} vs prev day" if d_spec is not None else "Day 1 baseline",
        series=[
            ("Spec Stars", "spec_stars", (251, 191, 36), True),
        ],
        foot_left=spec_foot,
        show_annotations=False,
    )
    _render_single_chart_svg(
        days,
        stats,
        spec_svg,
        title="MITNC Radar · Canonical Spec Stars (the-shop/mitnc)",
        kicker="CANONICAL SPEC STARS (the-shop/mitnc)",
        headline=f"{latest_spec:,}",
        series=[
            ("Spec Stars", "spec_stars", "#fbbf24", True),
        ],
        foot_left=spec_foot,
        show_annotations=False,
    )

    # Also keep stacked vertical docs/trends.png & copy SVG fallback
    render_trends_png(days, stats, legacy_png)
    legacy_svg.write_text(adopters_svg.read_text(encoding="utf-8"), encoding="utf-8")

    return {
        "adopters_png": adopters_png,
        "adopters_svg": adopters_svg,
        "spec_png": spec_png,
        "spec_svg": spec_svg,
        "trends_png": legacy_png,
        "trends_svg": legacy_svg,
    }


def main() -> int:
    paths = generate_trends()
    for name, p in paths.items():
        print(f"Generated {name}: {p} ({p.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
