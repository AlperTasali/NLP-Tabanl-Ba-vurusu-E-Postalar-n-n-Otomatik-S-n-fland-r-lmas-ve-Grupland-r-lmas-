#!/usr/bin/env python3
"""TASNİF v3.8 merkez renk/odak varyantlarını üretir.

- Geometri, tipografi, QR ve şeritler kilitli; yalnızca THEMES merkez renkleri değişir.
- Her varyant için portrait SVG + full-bleed A2 poster önizleme PNG'si
  (docs/afis/variants/v38-<kod>-tam.png) ve 2x3 karşılaştırma paftası üretir.

Kullanım: python3 scripts/generate_afis_variants_v38.py
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import generate_afis_artwork_v3 as gen  # noqa: E402

OUT_DIR = ROOT / "docs" / "afis" / "variants"
CHROME = Path("/home/yilmaz/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome")
TAM_HTML = ROOT / "docs" / "sergi-afis-a2-v2-tam.html"
VARIANTS = [
    ("v37", "v37_original", "Referans · mevcut palet"),
    ("v1", "v1", "Dönüşüm Merceği · monokrom merkez"),
    ("v2", "v2", "Bauhaus Kırmızı Odak · tek kırmızı iris"),
    ("v3", "v3", "Soğuk Analitik Göz · tek lacivert iris"),
    ("v4", "v4", "Kısılmış Çekirdek · lacivert/krem kilit taşı"),
    ("v5", "v5", "Saf Prizma · renk şeritlerde"),
]


def find_font(bold: bool = False) -> str:
    candidates = [
        "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf",
        "/usr/share/fonts/google-carlito-fonts/Carlito-Bold.ttf" if bold else "/usr/share/fonts/google-carlito-fonts/Carlito-Regular.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return path
    return ""


def render_poster(svg_text: str, code: str) -> Path:
    """Mevcut tam düzen HTML'ine varyant SVG'sini gömüp Chromium ile PNG alır."""
    template = TAM_HTML.read_text(encoding="utf-8")
    html = re.sub(
        r'(<div class="bleed" aria-hidden="true">).*?(</div>\n\n    <header)',
        lambda m: m.group(1) + svg_text + m.group(2),
        template,
        flags=re.S,
    )
    html = html.replace(
        "</head>",
        "<style>@media screen{html,body{background:#F4F0E6!important;margin:0!important}"
        ".sheet{margin:0!important;box-shadow:none!important}}</style></head>",
        1,
    )
    tmp_html = ROOT / "docs" / f".v38-{code}-tmp.html"
    out_png = OUT_DIR / f"v38-{code}-tam.png"
    raw_png = OUT_DIR / f".raw-{code}.png"
    tmp_html.write_text(html, encoding="utf-8")
    try:
        subprocess.run(
            [
                str(CHROME),
                "--headless=new",
                "--no-sandbox",
                "--disable-gpu",
                "--hide-scrollbars",
                "--force-device-scale-factor=1",
                "--window-size=1610,2268",
                f"--screenshot={raw_png}",
                tmp_html.as_uri(),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        im = Image.open(raw_png).convert("RGB")
        # A2 426x600 oranını koruyarak 1000x1410 önizlemeye küçült.
        im = im.resize((1000, 1410), Image.Resampling.LANCZOS)
        im.save(out_png, optimize=True)
        raw_png.unlink(missing_ok=True)
    finally:
        tmp_html.unlink(missing_ok=True)
    return out_png


def make_contact_sheet(entries: list[tuple[str, str, Path]]) -> Path:
    """2 sütun x 3 satır karşılaştırma paftası."""
    cols, rows = 2, 3
    tile_w = 600
    img_w = 430
    img_h = int(img_w * 1410 / 1000)
    margin = 48
    gap = 28
    label_h = 58
    header_h = 132
    tile_h = img_h + label_h + gap
    width = margin * 2 + cols * tile_w + (cols - 1) * gap
    height = header_h + margin + rows * tile_h + margin

    sheet = Image.new("RGB", (width, height), "#F4F0E6")
    draw = ImageDraw.Draw(sheet)
    f_title = ImageFont.truetype(find_font(True), 42)
    f_sub = ImageFont.truetype(find_font(False), 20)
    f_label = ImageFont.truetype(find_font(True), 20)
    f_code = ImageFont.truetype(find_font(True), 16)

    draw.rectangle([margin, 34, margin + 18, 52], fill="#D92B1F")
    draw.text((margin + 32, 26), "TASNİF v3.8 // MERKEZ RENK & ODAK VARYANTLARI", fill="#171410", font=f_title)
    draw.text(
        (margin + 32, 82),
        "Geometri, tipografi, QR ve şeritler kilitli — yalnızca dalga, gül pencere ve iris renkleri değişir.",
        fill="#5C5546",
        font=f_sub,
    )

    for idx, (code, label, png) in enumerate(entries):
        col = idx % cols
        row = idx // cols
        x = margin + col * (tile_w + gap)
        y = header_h + row * tile_h
        draw.rectangle([x - 1, y - 1, x + img_w, y + img_h], outline="#171410", width=2)
        im = Image.open(png).convert("RGB").resize((img_w, img_h), Image.Resampling.LANCZOS)
        sheet.paste(im, (x, y))
        tag_bg = "#D92B1F" if code in ("v1", "v2", "v3") else "#171410"
        draw.rectangle([x, y + img_h + 12, x + 44, y + img_h + 32], fill=tag_bg)
        draw.text((x + 8, y + img_h + 14), code.upper(), fill="#F4F0E6", font=f_code)
        draw.text((x + 54, y + img_h + 22), label, fill="#171410", font=f_label, anchor="lm")
        if row < rows - 1:
            draw.line(
                [(margin, y + tile_h - gap // 2), (width - margin, y + tile_h - gap // 2)],
                fill="#D8D0BC",
                width=1,
            )

    out = OUT_DIR / "v38-karsilastirma-paftasi.png"
    sheet.save(out, optimize=True)
    return out


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    entries = []
    for code, theme, label in VARIANTS:
        svg = gen.build(gen.PORTRAIT, theme)
        (OUT_DIR / f"v38-{code}-portrait.svg").write_text(svg, encoding="utf-8")
        png = render_poster(svg, code)
        entries.append((code, label, png))
        print("ok", code, png.relative_to(ROOT))
    contact = make_contact_sheet(entries)
    print("contact", contact.relative_to(ROOT))


if __name__ == "__main__":
    main()
