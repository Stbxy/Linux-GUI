#!/usr/bin/env python3
"""Generate a printable 9x6 inner-corner checkerboard (10x7 squares, 25 mm)."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

DPI = 300
MM = DPI / 25.4
PAGE_W = round(297 * MM)  # A4 landscape, 297 mm
PAGE_H = round(210 * MM)  # A4 landscape, 210 mm

SQUARES_X = 10
SQUARES_Y = 7
SQUARE_MM = 25
CELL = SQUARE_MM * MM

BOARD_W = SQUARES_X * CELL
BOARD_H = SQUARES_Y * CELL
X0 = (PAGE_W - BOARD_W) / 2
Y0 = (PAGE_H - BOARD_H) / 2

image = Image.new("RGB", (PAGE_W, PAGE_H), "white")
draw = ImageDraw.Draw(image)

for row in range(SQUARES_Y):
    for col in range(SQUARES_X):
        if (row + col) % 2 == 0:
            x1 = X0 + col * CELL
            y1 = Y0 + row * CELL
            draw.rectangle([x1, y1, x1 + CELL, y1 + CELL], fill="black")

font_path = "C:/Windows/Fonts/arial.ttf"
title_font = ImageFont.truetype(font_path, 36)
small_font = ImageFont.truetype(font_path, 28)

title = "Checkerboard: 10 x 7 squares, 25 mm (inner corners 9 x 6)"
subtitle = "A4 landscape - print at 100% / Actual size - do not use Fit to page"
draw.text((40, 28), title, fill="black", font=title_font)
draw.text((40, 78), subtitle, fill="black", font=small_font)

bar_mm = 100
bar_px = bar_mm * MM
bar_x = (PAGE_W - bar_px) / 2
bar_y = PAGE_H - 70
draw.line([bar_x, bar_y, bar_x + bar_px, bar_y], fill="black", width=6)
draw.line([bar_x, bar_y - 12, bar_x, bar_y + 12], fill="black", width=6)
draw.line([bar_x + bar_px, bar_y - 12, bar_x + bar_px, bar_y + 12], fill="black", width=6)
draw.text((bar_x, bar_y - 42), "100 mm", fill="black", font=small_font)

out = Path(__file__).resolve().parent
image.save(out / "checkerboard_9x6_25mm.png", dpi=(DPI, DPI))
image.save(out / "checkerboard_9x6_25mm.pdf", "PDF", resolution=DPI)
print("saved:", out / "checkerboard_9x6_25mm.png")
print("saved:", out / "checkerboard_9x6_25mm.pdf")
print("page px:", PAGE_W, PAGE_H)
print("board px:", round(BOARD_W), round(BOARD_H))
