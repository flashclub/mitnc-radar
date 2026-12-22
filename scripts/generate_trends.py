#!/usr/bin/env python3
"""Generate daily trend charts (docs/trends.png + docs/trends.svg) from data/history.json."""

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

W, H = 1200, 460
SCALE = 2  # Supersample at 2400x920 for razor-sharp curves and text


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
        "title": find_font(bold_sans, 20 * SCALE),
        "panel_title": find_font(mono, 12 * SCALE),
        "panel_val": find_font(bold_sans, 26 * SCALE),
        "axis": find_font(mono, 11 * SCALE),
        "point": find_font(bold_sans, 12 * SCALE),
        "legend": find_font(regular_sans, 12 * SCALE),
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


def _nice_bounds(values: list[int]) -> tuple[int, int]:
    if not values:
        return 0, 100
    lo = min(values)
    hi = max(values)
    if lo == hi:
        pad = max(int(hi * 0.12), 10)
        return max(0, lo - pad), hi + pad
    span = hi - lo
    pad = max(int(span * 0.25), 10)
    raw_lo = max(0, lo - pad)
    raw_hi = hi + pad
    # Snap step nicely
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
) -> Image.Image:
    """Draw one dark chart card with grid, ticks, line/area fill, markers, and legend."""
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

    pad_l = 24 * SCALE
    pad_r = 24 * SCALE
    draw.text((x0 + pad_l, y0 + 20 * SCALE), kicker, font=fonts["panel_title"], fill=(148, 163, 184, 255))
    hb = draw.textbbox((x0 + pad_l, y0 + 40 * SCALE), headline, font=fonts["panel_val"])
    draw.text((x0 + pad_l, y0 + 40 * SCALE), headline, font=fonts["panel_val"], fill=(241, 245, 249, 255))

    if delta_pill:
        pb = draw.textbbox((0, 0), delta_pill, font=fonts["axis"])
        pw = (pb[2] - pb[0]) + 18 * SCALE
        ph = 24 * SCALE
        px0 = hb[2] + 12 * SCALE
        py0 = y0 + 44 * SCALE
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
        draw.text((px0 + 9 * SCALE, py0 + 5 * SCALE), delta_pill, font=fonts["axis"], fill=(110, 231, 183, 255))

    # Legend top-right
    lx = x1 - pad_r
    ly = y0 + 22 * SCALE
    for label, _, rgb, _ in reversed(series):
        lb = draw.textbbox((0, 0), label, font=fonts["legend"])
        lw = lb[2] - lb[0]
        lx -= lw
        draw.text((lx, ly), label, font=fonts["legend"], fill=(180, 190, 208, 255))
        lx -= 16 * SCALE
        draw.ellipse((lx, ly + 3 * SCALE, lx + 9 * SCALE, ly + 12 * SCALE), fill=(*rgb, 255))
        lx -= 14 * SCALE

    # Plot area
    plot_l = x0 + 62 * SCALE
    plot_r = x1 - 30 * SCALE
    plot_t = y0 + 98 * SCALE
    plot_b = y1 - 44 * SCALE
    pw = max(plot_r - plot_l, 10)
    ph = max(plot_b - plot_t, 10)

    all_vals: list[int] = []
    for _, key, _, _ in series:
        for row in days:
            all_vals.append(int(row.get(key) or 0))
    y_lo, y_hi = _nice_bounds(all_vals)
    y_span = max(y_hi - y_lo, 1)

    # Horizontal grid + Y ticks (4 steps)
    for i in range(5):
        frac = i / 4.0
        yy = int(plot_b - frac * ph)
        val = int(round(y_lo + frac * y_span))
        draw.line((plot_l, yy, plot_r, yy), fill=(42, 49, 68, 180), width=SCALE)
        lbl = _fmt_k(val)
        lb = draw.textbbox((0, 0), lbl, font=fonts["axis"])
        draw.text((plot_l - (lb[2] - lb[0]) - 10 * SCALE, yy - 7 * SCALE), lbl, font=fonts["axis"], fill=(120, 132, 156, 255))

    n = len(days)
    if n == 0:
        draw.text((plot_l + 20 * SCALE, plot_t + ph // 2), "Waiting for daily snapshots…", font=fonts["legend"], fill=(148, 163, 184, 255))
        return img

    def x_pos(idx: int) -> int:
        if n == 1:
            return plot_l + pw // 2
        pad_x = min(36 * SCALE, pw // max(n * 2, 4))
        return int(plot_l + pad_x + (idx / (n - 1)) * (pw - 2 * pad_x))

    def y_pos(val: int) -> int:
        return int(plot_b - ((val - y_lo) / y_span) * ph)

    # X-axis date labels (skip cleanly if dense)
    max_x_labels = 8
    step = max(1, math.ceil(n / max_x_labels))
    for i, row in enumerate(days):
        if i % step == 0 or i == n - 1:
            xx = x_pos(i)
            day_lbl = str(row["date"])[5:]  # MM-DD
            db = draw.textbbox((0, 0), day_lbl, font=fonts["axis"])
            draw.text((xx - (db[2] - db[0]) // 2, plot_b + 12 * SCALE), day_lbl, font=fonts["axis"], fill=(148, 163, 184, 255))

    # Draw series (back-to-front so primary stays crisp on top)
    label_points = n <= 10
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
            draw.line(xy, fill=(*rgb, 255), width=int(2.8 * SCALE), joint="curve")
        is_primary = s_idx == len(series) - 1
        for i, (px, py, val) in enumerate(pts):
            r = int((4.8 if is_primary else 3.6) * SCALE)
            draw.ellipse((px - r - SCALE, py - r - SCALE, px + r + SCALE, py + r + SCALE), fill=(18, 22, 32, 255))
            draw.ellipse((px - r, py - r, px + r, py + r), fill=(*rgb, 255))
            should_label = is_primary and (label_points or i == 0 or i == n - 1)
            if should_label:
                val_txt = f"{val:,}"
                vb = draw.textbbox((0, 0), val_txt, font=fonts["point"])
                tw = vb[2] - vb[0]
                tx = max(plot_l, min(px - tw // 2, plot_r - tw))
                ty = py - 24 * SCALE if py - 24 * SCALE >= plot_t - 6 * SCALE else py + 10 * SCALE
                draw.text((tx, ty), val_txt, font=fonts["point"], fill=(241, 245, 249, 255))

    return img


def render_trends_png(days: list[dict[str, Any]], stats: dict[str, Any], out_path: Path) -> None:
    cw, ch = W * SCALE, H * SCALE
    img = Image.new("RGBA", (cw, ch), (11, 13, 18, 255))

    # Subtle outer border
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

    # Header
    draw.text((40 * SCALE, 32 * SCALE), "MITNC Radar · Daily Growth Trends (UTC)", font=fonts["title"], fill=(241, 245, 249, 255))
    gen = str(stats.get("generated_at") or "").replace("T", " ").replace("Z", "")[:16]
    right_hdr = f"UPDATED {gen} UTC  ·  EVERY 12H"
    rb = draw.textbbox((0, 0), right_hdr, font=fonts["eyebrow"])
    draw.text((cw - 40 * SCALE - (rb[2] - rb[0]), 38 * SCALE), right_hdr, font=fonts["eyebrow"], fill=(148, 163, 184, 255))

    latest = days[-1] if days else {}
    latest_adopters = int(latest.get("adopter_count") or stats.get("adopter_count") or 0)
    latest_spec = int(latest.get("spec_stars") or stats.get("spec_stars") or 0)
    d_adopt = latest.get("delta_adopters")
    d_spec = latest.get("delta_spec_stars")

    left_box = (40 * SCALE, 76 * SCALE, 588 * SCALE, 388 * SCALE)
    right_box = (612 * SCALE, 76 * SCALE, cw - 40 * SCALE, 388 * SCALE)

    img = _draw_line_panel(
        img,
        fonts,
        left_box,
        kicker="VERIFIED ADOPTERS (DAILY SNAPSHOT)",
        headline=f"{latest_adopters:,}",
        delta_pill=f"{_fmt_signed(d_adopt)} vs prev day" if d_adopt is not None else "Day 1 baseline",
        days=days,
        series=[
            ("Total Verified", "adopter_count", (255, 92, 92), True),
            ("Root LICENSE", "confirmed_license_count", (61, 220, 151), False),
        ],
    )

    img = _draw_line_panel(
        img,
        fonts,
        right_box,
        kicker="CANONICAL SPEC STARS (the-shop/mitnc)",
        headline=f"{latest_spec:,}",
        delta_pill=f"{_fmt_signed(d_spec)} vs prev day" if d_spec is not None else "Day 1 baseline",
        days=days,
        series=[
            ("Spec Stars", "spec_stars", (251, 191, 36), True),
        ],
    )

    # Footer summary
    draw = ImageDraw.Draw(img)
    by_day = stats.get("by_first_seen_day") or {}
    latest_day = latest.get("date") or ""
    new_today = by_day.get(latest_day, stats.get("new_adopters_this_run", 0))
    foot_left = (
        f"Days tracked: {len(days)}  ·  "
        f"New indexed ({latest_day or 'latest'}): +{int(new_today):,}  ·  "
        f"Combined adopter stars: {int(stats.get('adopter_total_stars') or 0):,}"
    )
    draw.text((40 * SCALE, ch - 46 * SCALE), foot_left, font=fonts["foot"], fill=(138, 150, 174, 255))
    foot_right = "data/history.json"
    frb = draw.textbbox((0, 0), foot_right, font=fonts["foot"])
    draw.text((cw - 40 * SCALE - (frb[2] - frb[0]), ch - 46 * SCALE), foot_right, font=fonts["foot"], fill=(104, 116, 140, 255))

    out_img = img.convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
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
            pad_x = min(36.0, w / max(n * 2, 4))
            px = x0 + pad_x + (i / (n - 1)) * (w - 2 * pad_x)
        val = int(row.get(key) or 0)
        py = y0 + h - ((val - y_lo) / y_span) * h
        pts.append((px, py, val))
    line_str = " ".join(f"{px:.1f},{py:.1f}" for px, py, _ in pts)
    area_str = f"{pts[0][0]:.1f},{y0 + h:.1f} {line_str} {pts[-1][0]:.1f},{y0 + h:.1f}" if len(pts) >= 2 else ""
    return line_str, area_str, pts


def render_trends_svg(days: list[dict[str, Any]], stats: dict[str, Any], out_path: Path) -> None:
    latest = days[-1] if days else {}
    latest_adopters = int(latest.get("adopter_count") or stats.get("adopter_count") or 0)
    latest_spec = int(latest.get("spec_stars") or stats.get("spec_stars") or 0)
    gen = html.escape(str(stats.get("generated_at") or "").replace("T", " ").replace("Z", "")[:16]) + " UTC"

    def panel(ox: int, kicker: str, headline: str, keys: list[tuple[str, str, bool]]) -> str:
        vals = [int(r.get(k) or 0) for k, _, _ in keys for r in days]
        y_lo, y_hi = _nice_bounds(vals)
        px0, py0, pw, ph = ox + 62, 174, 456, 170
        parts = [
            f'<rect x="{ox}" y="76" width="548" height="312" rx="16" fill="#121620" stroke="#343c52" stroke-width="1.5"/>',
            f'<text x="{ox + 24}" y="106" fill="#94a3b8" font-size="11" font-weight="700" font-family="ui-monospace, monospace">{html.escape(kicker)}</text>',
            f'<text x="{ox + 24}" y="142" fill="#f1f5f9" font-size="26" font-weight="800" font-family="system-ui, sans-serif">{html.escape(headline)}</text>',
        ]
        for i in range(5):
            frac = i / 4.0
            yy = py0 + ph - frac * ph
            v = int(round(y_lo + frac * (y_hi - y_lo)))
            parts.append(f'<line x1="{px0}" y1="{yy:.1f}" x2="{px0 + pw}" y2="{yy:.1f}" stroke="#2a3144" stroke-width="1"/>')
            parts.append(f'<text x="{px0 - 10}" y="{yy + 4:.1f}" text-anchor="end" fill="#78849c" font-size="11" font-family="ui-monospace, monospace">{_fmt_k(v)}</text>')
        for idx, (k, color, fill_area) in enumerate(reversed(keys)):
            if not days:
                continue
            line_str, area_str, pts = _svg_polyline(days, k, px0, py0, pw, ph, y_lo, y_hi)
            if fill_area and area_str:
                parts.append(f'<polygon points="{area_str}" fill="{color}" fill-opacity="0.14"/>')
            if len(pts) >= 2:
                parts.append(f'<polyline fill="none" stroke="{color}" stroke-width="2.6" points="{line_str}"/>')
            for i, (cx, cy, val) in enumerate(pts):
                parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="4.2" fill="{color}" stroke="#121620" stroke-width="1.5"/>')
                if idx == len(keys) - 1 and (len(pts) <= 10 or i == 0 or i == len(pts) - 1):
                    parts.append(f'<text x="{cx:.1f}" y="{max(py0 + 8, cy - 12):.1f}" text-anchor="middle" fill="#f1f5f9" font-size="11" font-weight="700" font-family="system-ui, sans-serif">{val:,}</text>')
        for i, row in enumerate(days):
            if len(days) <= 8 or i % max(1, math.ceil(len(days) / 8)) == 0 or i == len(days) - 1:
                cx = px0 + pw / 2.0 if len(days) == 1 else px0 + min(36.0, pw / max(len(days) * 2, 4)) + (i / (len(days) - 1)) * (pw - 2 * min(36.0, pw / max(len(days) * 2, 4)))
                parts.append(f'<text x="{cx:.1f}" y="{py0 + ph + 20}" text-anchor="middle" fill="#94a3b8" font-size="11" font-family="ui-monospace, monospace">{html.escape(str(row["date"])[5:])}</text>')
        return "\n  ".join(parts)

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
  <rect width="{W}" height="{H}" fill="#0b0d12"/>
  <rect x="16" y="16" width="{W - 32}" height="{H - 32}" rx="20" fill="none" stroke="#2c3448" stroke-width="1.5"/>
  <text x="40" y="52" fill="#f1f5f9" font-size="20" font-weight="800" font-family="system-ui, sans-serif">MITNC Radar · Daily Growth Trends (UTC)</text>
  <text x="{W - 40}" y="52" text-anchor="end" fill="#94a3b8" font-size="12" font-family="ui-monospace, monospace">UPDATED {gen} · EVERY 12H</text>
  {panel(40, "VERIFIED ADOPTERS (DAILY SNAPSHOT)", f"{latest_adopters:,}", [("adopter_count", "#ff5c5c", True), ("confirmed_license_count", "#3ddc97", False)])}
  {panel(612, "CANONICAL SPEC STARS (the-shop/mitnc)", f"{latest_spec:,}", [("spec_stars", "#fbbf24", True)])}
  <text x="40" y="{H - 34}" fill="#8a96ae" font-size="12" font-family="ui-monospace, monospace">Days tracked: {len(days)} · Combined adopter stars: {int(stats.get("adopter_total_stars") or 0):,}</text>
  <text x="{W - 40}" y="{H - 34}" text-anchor="end" fill="#68748c" font-size="12" font-family="ui-monospace, monospace">data/history.json</text>
</svg>
"""
    out_path.write_text(svg, encoding="utf-8")


def generate_trends(history: list[dict[str, Any]] | None = None, stats: dict[str, Any] | None = None) -> tuple[Path, Path]:
    if history is None:
        history = json.loads(HISTORY_JSON.read_text(encoding="utf-8")) if HISTORY_JSON.exists() else []
    if stats is None:
        stats = json.loads(STATS_JSON.read_text(encoding="utf-8")) if STATS_JSON.exists() else {}
    days = aggregate_daily_history(history)
    png_path = DOCS_DIR / "trends.png"
    svg_path = DOCS_DIR / "trends.svg"
    render_trends_png(days, stats, png_path)
    render_trends_svg(days, stats, svg_path)
    return png_path, svg_path


def main() -> int:
    png_path, svg_path = generate_trends()
    print(f"Generated {png_path} ({png_path.stat().st_size:,} bytes) and {svg_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
