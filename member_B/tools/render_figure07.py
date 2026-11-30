"""Render figure 07 (assumption drift) as a PNG with Pillow.

Overleaf only accepts raster figures through the report's ``\\chart`` macro, and
this sandbox has no SVG converter (no LibreOffice, Inkscape or ImageMagick).
Pillow is available, so the figure is drawn directly at 2x and downsampled for
antialiasing.

Input: ``member_B/outputs/tables/assumption_drift.csv``
Output: ``report/figures/07_assumption_drift.png``
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "member_B" / "outputs" / "tables" / "assumption_drift.csv"
OUTPUT = ROOT / "report" / "figures" / "07_assumption_drift.png"
ASSUMPTION = 0.006633

SCALE = 2
W, H = 1600, 700
LEFT, RIGHT, TOP, BOTTOM = 118, 430, 86, 96
FONT_PATH = r"C:\Windows\Fonts\segoeui.ttf"
FONT_BOLD = r"C:\Windows\Fonts\segoeuib.ttf"

INK = (26, 26, 26)
GRID = (228, 228, 228)
BAND = (223, 240, 226)
CURRENT = (31, 78, 121)
INITIAL = (176, 106, 0)
ASSUME = (110, 110, 110)


def font(size: int, bold: bool = False):
    path = FONT_BOLD if bold else FONT_PATH
    try:
        return ImageFont.truetype(path, size * SCALE)
    except OSError:
        return ImageFont.load_default(size=size * SCALE)


def main() -> int:
    frame = pd.read_csv(SOURCE, encoding="utf-8-sig")
    periods = frame["period"].astype(str).tolist()
    current = frame["loss_rate_current_balance_trailing6"].to_numpy(dtype=float) * 100.0
    initial = frame["loss_rate_initial_balance_trailing6"].to_numpy(dtype=float) * 100.0
    assumption = ASSUMPTION * 100.0

    image = Image.new("RGB", (W * SCALE, H * SCALE), "white")
    draw = ImageDraw.Draw(image)
    f_title, f_axis, f_tick, f_legend = font(25, True), font(17), font(14), font(15)

    plot_l, plot_r = LEFT * SCALE, (W - RIGHT) * SCALE
    plot_t, plot_b = TOP * SCALE, (H - BOTTOM) * SCALE
    y_min, y_max = 0.0, 1.4

    def x_at(i: int) -> float:
        return plot_l + (plot_r - plot_l) * i / max(1, len(periods) - 1)

    def y_at(value: float) -> float:
        return plot_b - (plot_b - plot_t) * (value - y_min) / (y_max - y_min)

    # tolerance band around the assumption (+-25%)
    draw.rectangle(
        [plot_l, y_at(assumption * 1.25), plot_r, y_at(assumption * 0.75)], fill=BAND
    )

    for tick in [0.0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.4]:
        y = y_at(tick)
        draw.line([(plot_l, y), (plot_r, y)], fill=GRID, width=1 * SCALE)
        draw.text((plot_l - 14 * SCALE, y), f"{tick:.1f}", font=f_tick, fill=(85, 85, 85), anchor="rm")

    for i in range(0, len(periods), 3):
        draw.text((x_at(i), plot_b + 12 * SCALE), periods[i], font=f_tick, fill=(85, 85, 85), anchor="ma")

    draw.line([(plot_l, plot_b), (plot_r, plot_b)], fill=(120, 120, 120), width=1 * SCALE)
    draw.line([(plot_l, plot_t), (plot_l, plot_b)], fill=(120, 120, 120), width=1 * SCALE)

    # assumption: dashed horizontal line
    dash, gap, x = 10 * SCALE, 7 * SCALE, plot_l
    while x < plot_r:
        draw.line([(x, y_at(assumption)), (min(x + dash, plot_r), y_at(assumption))],
                  fill=ASSUME, width=2 * SCALE)
        x += dash + gap

    draw.line([(x_at(i), y_at(v)) for i, v in enumerate(initial)], fill=INITIAL, width=3 * SCALE)
    draw.line([(x_at(i), y_at(v)) for i, v in enumerate(current)], fill=CURRENT, width=4 * SCALE)
    for i, value in enumerate(current):
        if i % 3 == 0:
            r = 3.2 * SCALE
            draw.ellipse([x_at(i) - r, y_at(value) - r, x_at(i) + r, y_at(value) + r], fill=CURRENT)

    draw.text((plot_l, 30 * SCALE),
              "Assumption drift: realised net-loss rate under two denominators",
              font=f_title, fill=INK)

    draw.text((plot_l, plot_b + 48 * SCALE), "Payment month", font=f_axis, fill=(70, 70, 70))
    label = "Annualised net-loss rate (%)"
    temp = Image.new("RGBA", (420 * SCALE, 30 * SCALE), (255, 255, 255, 0))
    ImageDraw.Draw(temp).text((0, 0), label, font=f_axis, fill=(70, 70, 70))
    image.paste(temp.rotate(90, expand=True), (24 * SCALE, int((plot_t + plot_b) / 2) - 210 * SCALE), temp.rotate(90, expand=True))

    # legend
    lx, ly = (W - RIGHT + 26) * SCALE, plot_t + 16 * SCALE
    entries = [
        (CURRENT, "Trailing 6m mean, % of current balance", "solid"),
        (INITIAL, "Trailing 6m mean, % of initial balance", "solid"),
        (ASSUME, f"Base assumption ({assumption:.3f}%)", "dash"),
        (BAND, "Tolerance band, \u00b125% of assumption", "band"),
    ]
    for index, (colour, text, kind) in enumerate(entries):
        y = ly + index * 46 * SCALE
        if kind == "band":
            draw.rectangle([lx, y, lx + 30 * SCALE, y + 14 * SCALE], fill=colour, outline=(150, 180, 155))
        elif kind == "dash":
            for offset in (0, 12, 24):
                draw.line([(lx + offset * SCALE, y + 7 * SCALE), (lx + (offset + 8) * SCALE, y + 7 * SCALE)],
                          fill=colour, width=2 * SCALE)
        else:
            draw.line([(lx, y + 7 * SCALE), (lx + 30 * SCALE, y + 7 * SCALE)], fill=colour, width=3 * SCALE)
        draw.text((lx, y + 18 * SCALE), text, font=f_legend, fill=(50, 50, 50))

    note = ("Shaded band marks where the constant\n"
            "assumption is judged consistent.\n"
            "It holds only March 2025 to May 2026,\n"
            "fourteen of twenty-nine periods.")
    draw.multiline_text((lx, plot_b - 150 * SCALE), note, font=f_legend, fill=(90, 90, 90), spacing=7 * SCALE)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    image.resize((W, H), Image.LANCZOS).save(OUTPUT, format="PNG", optimize=True)
    print(f"wrote {OUTPUT.relative_to(ROOT)} ({OUTPUT.stat().st_size/1024:.0f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
