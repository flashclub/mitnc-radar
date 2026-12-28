#!/usr/bin/env python3
"""Generate a crisp 1200x630 live-data Open Graph card (docs/og.png + docs/og.svg)."""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DOCS_DIR = ROOT / "docs"
STATS_JSON = DATA_DIR / "stats.json"
REPOS_JSON = DATA_DIR / "repos.json"

W, H = 1200, 630
SCALE = 2  # Supersample at 2400x1260 for razor-sharp typography and curves

LANG_COLORS = {
    "Python": "#3572A5",
    "JavaScript": "#f1e05a",
    "TypeScript": "#3178c6",
    "Rust": "#dea584",
    "Go": "#00ADD8",
    "HTML": "#e34c26",
    "C++": "#f34b7d",
    "C#": "#178600",
    "Swift": "#F05138",
    "Shell": "#89e051",
    "Java": "#b07219",
    "Kotlin": "#A97BFF",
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
    # Bold sans candidates (macOS + Linux Ubuntu/Debian)
    bold_sans = [
        ("/System/Library/Fonts/HelveticaNeue.ttc", 1),
        ("/System/Library/Fonts/Avenir Next.ttc", 2),
        ("/System/Library/Fonts/Helvetica.ttc", 1),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", None),
        ("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", None),
        ("/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf", None),
    ]
    heavy_sans = [
        ("/System/Library/Fonts/Avenir Next.ttc", 8),  # Heavy
        ("/System/Library/Fonts/HelveticaNeue.ttc", 10),  # CondensedBlack/Bold fallback
        ("/System/Library/Fonts/HelveticaNeue.ttc", 1),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", None),
        ("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", None),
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
        "eyebrow": find_font(mono, 14 * SCALE),
        "title": find_font(bold_sans, 34 * SCALE),
        "giant": find_font(heavy_sans, 148 * SCALE),
        "subtitle": find_font(bold_sans, 24 * SCALE),
        "desc": find_font(regular_sans, 18 * SCALE),
        "kpi_val": find_font(bold_sans, 30 * SCALE),
        "kpi_lbl": find_font(regular_sans, 14 * SCALE),
        "panel_title": find_font(mono, 14 * SCALE),
        "lang_name": find_font(bold_sans, 16 * SCALE),
        "lang_val": find_font(mono, 15 * SCALE),
        "foot": find_font(mono, 13 * SCALE),
    }


def make_radial_glow(size: tuple[int, int], center: tuple[int, int], radius: int, rgb: tuple[int, int, int], max_alpha: int) -> Image.Image:
    gw, gh = size
    cx, cy = center
    overlay = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    steps = 36
    for i in range(steps, 0, -1):
        frac = i / steps
        r = int(radius * frac)
        alpha = int(max_alpha * (1.0 - frac) ** 2.1)
        if alpha <= 0:
            continue
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(rgb[0], rgb[1], rgb[2], alpha))
    return overlay


def draw_gradient_text(
    base: Image.Image,
    xy: tuple[int, int],
    text: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    top_rgb: tuple[int, int, int],
    bottom_rgb: tuple[int, int, int],
) -> tuple[int, int, int, int]:
    tmp = Image.new("L", base.size, 0)
    td = ImageDraw.Draw(tmp)
    bbox = td.textbbox(xy, text, font=font)
    td.text(xy, text, font=font, fill=255)
    x0, y0, x1, y1 = bbox
    h = max(y1 - y0, 1)
    grad = Image.new("RGBA", base.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for y in range(max(y0, 0), min(y1 + 1, base.size[1])):
        t = (y - y0) / h
        r = int(top_rgb[0] + (bottom_rgb[0] - top_rgb[0]) * t)
        g = int(top_rgb[1] + (bottom_rgb[1] - top_rgb[1]) * t)
        b = int(top_rgb[2] + (bottom_rgb[2] - top_rgb[2]) * t)
        gd.line([(max(x0 - 2, 0), y), (min(x1 + 2, base.size[0]), y)], fill=(r, g, b, 255))
    base.paste(grad, (0, 0), tmp)
    return bbox


def fmt_compact_stars(n: int) -> str:
    if n >= 1000:
        return f"{n / 1000:.1f}K"
    return f"{n:,}"


def render_og_png(stats: dict[str, Any], out_path: Path) -> None:
    cw, ch = W * SCALE, H * SCALE
    img = Image.new("RGBA", (cw, ch), (11, 13, 18, 255))

    # Subtle ambient crimson & slate glows
    img = Image.alpha_composite(img, make_radial_glow((cw, ch), (int(330 * SCALE), int(265 * SCALE)), 440 * SCALE, (255, 78, 78), 72))
    img = Image.alpha_composite(img, make_radial_glow((cw, ch), (int(1040 * SCALE), int(120 * SCALE)), 360 * SCALE, (78, 125, 255), 34))

    # Helper: always draw RGBA primitives on a fresh overlay and alpha_composite
    # so img keeps alpha=255 everywhere and convert("RGB") never exposes raw RGB.
    def composite_layer(fn: Any) -> None:
        nonlocal img
        layer = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        fn(ld)
        img = Image.alpha_composite(img, layer)

    # Subtle dot matrix grid background
    def draw_dots(ld: ImageDraw.ImageDraw) -> None:
        grid_step = 32 * SCALE
        for x in range(36 * SCALE, cw - 28 * SCALE, grid_step):
            for y in range(36 * SCALE, ch - 28 * SCALE, grid_step):
                ld.ellipse((x - SCALE, y - SCALE, x + SCALE, y + SCALE), fill=(255, 255, 255, 20))

    composite_layer(draw_dots)

    # Outer sleek border frame
    composite_layer(
        lambda ld: ld.rounded_rectangle(
            (20 * SCALE, 20 * SCALE, cw - 20 * SCALE, ch - 20 * SCALE),
            radius=22 * SCALE,
            outline=(56, 65, 88, 175),
            width=2 * SCALE,
        )
    )

    fonts = load_fonts()
    draw = ImageDraw.Draw(img)

    # Top bar: live badge + updated timestamp
    pill_x0, pill_y0 = 56 * SCALE, 48 * SCALE
    badge_text = "MITNC 1.0 + 1.1  ·  SOURCE-AVAILABLE TRACKER"
    bb = draw.textbbox((0, 0), badge_text, font=fonts["eyebrow"])
    pill_w = (bb[2] - bb[0]) + 46 * SCALE
    pill_h = 34 * SCALE

    def draw_pill(ld: ImageDraw.ImageDraw) -> None:
        ld.rounded_rectangle(
            (pill_x0, pill_y0, pill_x0 + pill_w, pill_y0 + pill_h),
            radius=999,
            fill=(255, 92, 92, 36),
            outline=(255, 92, 92, 130),
            width=int(1.5 * SCALE),
        )
        ld.ellipse(
            (pill_x0 + 14 * SCALE, pill_y0 + 12 * SCALE, pill_x0 + 24 * SCALE, pill_y0 + 22 * SCALE),
            fill=(255, 92, 92, 255),
        )

    composite_layer(draw_pill)
    draw = ImageDraw.Draw(img)
    draw.text(
        (pill_x0 + 32 * SCALE, pill_y0 + 8 * SCALE),
        badge_text,
        font=fonts["eyebrow"],
        fill=(255, 165, 165, 255),
    )

    gen = str(stats.get("generated_at") or "").replace("T", " ").replace("Z", " UTC")
    ts_text = f"UPDATED {gen[:16]} UTC  ·  EVERY 12H"
    tb = draw.textbbox((0, 0), ts_text, font=fonts["eyebrow"])
    draw.text(
        (cw - 56 * SCALE - (tb[2] - tb[0]), pill_y0 + 9 * SCALE),
        ts_text,
        font=fonts["eyebrow"],
        fill=(148, 163, 184, 255),
    )

    # Left hero section
    left_x = 56 * SCALE
    draw.text((left_x, 108 * SCALE), "MITNC Radar", font=fonts["title"], fill=(241, 245, 249, 255))

    adopter_count = int(stats.get("adopter_count") or 0)
    num_str = f"{adopter_count:,}"
    bbox_num = draw_gradient_text(
        img,
        (left_x - 4 * SCALE, 152 * SCALE),
        num_str,
        fonts["giant"],
        top_rgb=(255, 255, 255),
        bottom_rgb=(255, 98, 98),
    )
    draw = ImageDraw.Draw(img)

    sub_y = max(bbox_num[3] + 18 * SCALE, 322 * SCALE)
    draw.text(
        (left_x, sub_y),
        "Verified GitHub repos adopting MITNC 1.0 / 1.1",
        font=fonts["subtitle"],
        fill=(238, 241, 247, 255),
    )
    draw.text(
        (left_x, sub_y + 36 * SCALE),
        "Strict root LICENSE checks · No Claude & No Capture.",
        font=fonts["desc"],
        fill=(152, 162, 184, 255),
    )

    # Bottom-left 3 KPI mini-cards
    card_y0 = 442 * SCALE
    card_h = 104 * SCALE
    card_w = 212 * SCALE
    gap = 16 * SCALE
    kpis = [
        (f"{int(stats.get('confirmed_license_count') or 0):,}", "Root LICENSE Verified", (61, 220, 151, 255), (61, 220, 151, 88)),
        (fmt_compact_stars(int(stats.get("adopter_total_stars") or 0)), "Combined Stars", (251, 191, 36, 255), (251, 191, 36, 88)),
        (f"{int(stats.get('spec_stars') or 0):,}", "the-shop/mitnc Stars", (255, 92, 92, 255), (255, 92, 92, 96)),
    ]

    def draw_kpi_cards(ld: ImageDraw.ImageDraw) -> None:
        for idx, (_, _, _, border_col) in enumerate(kpis):
            x0 = left_x + idx * (card_w + gap)
            ld.rounded_rectangle(
                (x0, card_y0, x0 + card_w, card_y0 + card_h),
                radius=14 * SCALE,
                fill=(18, 22, 32, 220),
                outline=border_col,
                width=int(1.5 * SCALE),
            )

    composite_layer(draw_kpi_cards)
    draw = ImageDraw.Draw(img)
    for idx, (val, lbl, color, _) in enumerate(kpis):
        x0 = left_x + idx * (card_w + gap)
        draw.text((x0 + 18 * SCALE, card_y0 + 20 * SCALE), val, font=fonts["kpi_val"], fill=color)
        draw.text((x0 + 18 * SCALE, card_y0 + 64 * SCALE), lbl, font=fonts["kpi_lbl"], fill=(152, 162, 184, 255))

    # Right panel: Top 5 Languages live bar chart
    px0, py0 = 768 * SCALE, 114 * SCALE
    px1, py1 = cw - 56 * SCALE, 546 * SCALE
    composite_layer(
        lambda ld: ld.rounded_rectangle(
            (px0, py0, px1, py1),
            radius=18 * SCALE,
            fill=(18, 22, 32, 228),
            outline=(56, 65, 88, 190),
            width=int(1.5 * SCALE),
        )
    )
    draw = ImageDraw.Draw(img)
    draw.text((px0 + 24 * SCALE, py0 + 22 * SCALE), "TOP LANGUAGES", font=fonts["panel_title"], fill=(148, 163, 184, 255))

    top_langs = (stats.get("top_languages") or [])[:5]
    max_lang = max((int(item["count"]) for item in top_langs), default=1)
    bar_x0 = px0 + 24 * SCALE
    bar_w_full = (px1 - px0) - 48 * SCALE
    row_y = py0 + 64 * SCALE
    row_step = 62 * SCALE
    for item in top_langs:
        name = str(item["language"])
        count = int(item["count"])
        hex_c = LANG_COLORS.get(name, "#94a3b8").lstrip("#")
        rgb = tuple(int(hex_c[i : i + 2], 16) for i in (0, 2, 4))
        draw.text((bar_x0, row_y), name, font=fonts["lang_name"], fill=(226, 232, 240, 255))
        c_str = f"{count:,}"
        cb = draw.textbbox((0, 0), c_str, font=fonts["lang_val"])
        draw.text((px1 - 24 * SCALE - (cb[2] - cb[0]), row_y + 1 * SCALE), c_str, font=fonts["lang_val"], fill=(148, 163, 184, 255))

        track_y0 = row_y + 30 * SCALE
        track_h = 10 * SCALE
        draw.rounded_rectangle((bar_x0, track_y0, bar_x0 + bar_w_full, track_y0 + track_h), radius=999, fill=(32, 38, 54, 255))
        fill_w = max(int(bar_w_full * (count / max_lang)), 12 * SCALE)
        draw.rounded_rectangle((bar_x0, track_y0, bar_x0 + fill_w, track_y0 + track_h), radius=999, fill=(rgb[0], rgb[1], rgb[2], 255))
        row_y += row_step

    # Divider + micro-breakdown inside right panel
    div_y = py1 - 66 * SCALE
    draw.line((px0 + 24 * SCALE, div_y, px1 - 24 * SCALE, div_y), fill=(44, 52, 72, 200), width=SCALE)
    v10 = int(stats.get("v1_0_count") or (stats.get("versions") or {}).get("1.0") or 0)
    v11 = int(stats.get("v1_1_count") or (stats.get("versions") or {}).get("1.1") or 0)
    sub_meta = (
        f"v1.0: {v10:,}  ·  v1.1: {v11:,}  ·  "
        f"Sub: {int(stats.get('confirmed_subdir_count') or 0):,}  ·  "
        f"Meta: {int(stats.get('confirmed_metadata_count') or 0):,}"
    )
    # Fit inside panel interior width (328px * SCALE) without ever clipping
    meta_font = fonts["foot"]
    max_meta_w = (px1 - px0) - 48 * SCALE
    mb = draw.textbbox((0, 0), sub_meta, font=meta_font)
    if (mb[2] - mb[0]) > max_meta_w:
        sub_meta = f"v1.0: {v10:,} · v1.1: {v11:,} · Sub: {int(stats.get('confirmed_subdir_count') or 0):,}"
        mb = draw.textbbox((0, 0), sub_meta, font=meta_font)
    meta_x = px0 + int(((px1 - px0) - (mb[2] - mb[0])) / 2)
    draw.text((meta_x, div_y + 22 * SCALE), sub_meta, font=meta_font, fill=(152, 162, 184, 255))

    # Footer line
    draw.text(
        (left_x, ch - 56 * SCALE),
        "flashclub.github.io/mitnc-radar  ·  github.com/flashclub/mitnc-radar",
        font=fonts["foot"],
        fill=(116, 128, 152, 255),
    )

    out_img = img.convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_img.save(out_path, format="PNG", optimize=True)


def render_og_svg(stats: dict[str, Any], out_path: Path) -> None:
    adopter_count = f"{int(stats.get('adopter_count') or 0):,}"
    lic_count = f"{int(stats.get('confirmed_license_count') or 0):,}"
    stars_str = fmt_compact_stars(int(stats.get("adopter_total_stars") or 0))
    spec_stars = f"{int(stats.get('spec_stars') or 0):,}"
    gen = html.escape(str(stats.get("generated_at") or "").replace("T", " ").replace("Z", "")[:16] + " UTC")
    top_langs = (stats.get("top_languages") or [])[:5]
    max_lang = max((int(item["count"]) for item in top_langs), default=1)

    bars = []
    for idx, item in enumerate(top_langs):
        name = html.escape(str(item["language"]))
        count = int(item["count"])
        color = LANG_COLORS.get(str(item["language"]), "#94a3b8")
        y = 180 + idx * 62
        bw = max(int(328 * (count / max_lang)), 12)
        bars.append(
            f'<text x="792" y="{y}" fill="#e2e8f0" font-size="16" font-weight="700" font-family="system-ui, sans-serif">{name}</text>'
            f'<text x="1120" y="{y}" text-anchor="end" fill="#94a3b8" font-size="15" font-family="ui-monospace, monospace">{count:,}</text>'
            f'<rect x="792" y="{y + 12}" width="328" height="10" rx="5" fill="#202636"/>'
            f'<rect x="792" y="{y + 12}" width="{bw}" height="10" rx="5" fill="{color}"/>'
        )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630">
  <defs>
    <radialGradient id="glow" cx="27%" cy="42%" r="38%">
      <stop offset="0%" stop-color="#ff5c5c" stop-opacity="0.26"/>
      <stop offset="100%" stop-color="#ff5c5c" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="numGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="100%" stop-color="#ff6262"/>
    </linearGradient>
  </defs>
  <rect width="1200" height="630" fill="#0b0d12"/>
  <rect width="1200" height="630" fill="url(#glow)"/>
  <rect x="20" y="20" width="1160" height="590" rx="22" fill="none" stroke="#343c52" stroke-width="2"/>
  <rect x="56" y="48" width="332" height="34" rx="17" fill="#ff5c5c" fill-opacity="0.14" stroke="#ff5c5c" stroke-opacity="0.5"/>
  <circle cx="75" cy="65" r="5" fill="#ff5c5c"/>
  <text x="89" y="70" fill="#ffa5a5" font-size="13" font-weight="700" font-family="ui-monospace, monospace">MITNC 1.0 + 1.1 · SOURCE-AVAILABLE TRACKER</text>
  <text x="1144" y="70" text-anchor="end" fill="#94a3b8" font-size="13" font-family="ui-monospace, monospace">UPDATED {gen} · EVERY 12H</text>
  <text x="56" y="142" fill="#f1f5f9" font-size="34" font-weight="800" font-family="system-ui, sans-serif">MITNC Radar</text>
  <text x="52" y="294" fill="url(#numGrad)" font-size="146" font-weight="800" font-family="system-ui, sans-serif">{adopter_count}</text>
  <text x="56" y="346" fill="#eef1f7" font-size="24" font-weight="700" font-family="system-ui, sans-serif">Verified GitHub repos adopting MITNC 1.0 / 1.1</text>
  <text x="56" y="378" fill="#98a2b8" font-size="18" font-family="system-ui, sans-serif">Strict root LICENSE checks · No Claude &amp; No Capture.</text>
  <g>
    <rect x="56" y="442" width="212" height="104" rx="14" fill="#121620" stroke="#3ddc97" stroke-opacity="0.35"/>
    <text x="74" y="486" fill="#3ddc97" font-size="30" font-weight="800" font-family="system-ui, sans-serif">{lic_count}</text>
    <text x="74" y="518" fill="#98a2b8" font-size="14" font-family="system-ui, sans-serif">Root LICENSE Verified</text>
    <rect x="284" y="442" width="212" height="104" rx="14" fill="#121620" stroke="#fbbf24" stroke-opacity="0.35"/>
    <text x="302" y="486" fill="#fbbf24" font-size="30" font-weight="800" font-family="system-ui, sans-serif">{stars_str}</text>
    <text x="302" y="518" fill="#98a2b8" font-size="14" font-family="system-ui, sans-serif">Combined Stars</text>
    <rect x="512" y="442" width="212" height="104" rx="14" fill="#121620" stroke="#ff5c5c" stroke-opacity="0.35"/>
    <text x="530" y="486" fill="#ff5c5c" font-size="30" font-weight="800" font-family="system-ui, sans-serif">{spec_stars}</text>
    <text x="530" y="518" fill="#98a2b8" font-size="14" font-family="system-ui, sans-serif">the-shop/mitnc Stars</text>
  </g>
  <rect x="768" y="114" width="376" height="432" rx="18" fill="#121620" stroke="#2c3448"/>
  <text x="792" y="148" fill="#94a3b8" font-size="13" font-weight="700" font-family="ui-monospace, monospace">TOP LANGUAGES</text>
  {"".join(bars)}
  <line x1="792" y1="480" x2="1120" y2="480" stroke="#2c3448"/>
  <text x="956" y="514" text-anchor="middle" fill="#98a2b8" font-size="13" font-family="ui-monospace, monospace">v1.0: {int(stats.get('v1_0_count') or (stats.get('versions') or {}).get('1.0') or 0):,} · v1.1: {int(stats.get('v1_1_count') or (stats.get('versions') or {}).get('1.1') or 0):,} · Sub: {int(stats.get('confirmed_subdir_count') or 0):,}</text>
  <text x="56" y="584" fill="#748098" font-size="13" font-family="ui-monospace, monospace">flashclub.github.io/mitnc-radar  ·  github.com/flashclub/mitnc-radar</text>
</svg>
"""
    out_path.write_text(svg, encoding="utf-8")


def generate_og(stats: dict[str, Any] | None = None) -> tuple[Path, Path]:
    if stats is None:
        if STATS_JSON.exists():
            stats = json.loads(STATS_JSON.read_text(encoding="utf-8"))
        elif REPOS_JSON.exists():
            stats = json.loads(REPOS_JSON.read_text(encoding="utf-8"))["stats"]
        else:
            raise SystemExit("Missing data/stats.json or data/repos.json")
    png_path = DOCS_DIR / "og.png"
    svg_path = DOCS_DIR / "og.svg"
    render_og_png(stats, png_path)
    render_og_svg(stats, svg_path)
    return png_path, svg_path


def main() -> int:
    png_path, svg_path = generate_og()
    print(f"Generated {png_path} ({png_path.stat().st_size:,} bytes) and {svg_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
