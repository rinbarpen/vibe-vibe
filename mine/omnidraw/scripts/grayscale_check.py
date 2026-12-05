#!/usr/bin/env python3
"""Generate a grayscale copy and side-by-side color/grayscale QA board for figures.

Usage:
    python3 grayscale_check.py path/to/figure.png --out-dir path/to/qa
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw


def build_grayscale_qa(
    input_path: Path,
    out_dir: Path,
    *,
    padding: int = 24,
    header_height: int = 34,
) -> dict[str, str | int]:
    """Create grayscale image and side-by-side comparison board."""
    out_dir.mkdir(parents=True, exist_ok=True)

    with Image.open(input_path) as raw:
        color_img = raw.convert("RGB")
        gray_l = color_img.convert("L")
        gray_rgb = gray_l.convert("RGB")

    stem = input_path.stem
    gray_path = out_dir / f"{stem}-grayscale.png"
    board_path = out_dir / f"{stem}-color-vs-grayscale.png"

    gray_l.save(gray_path)

    width, height = color_img.size
    board_w = width * 2 + padding * 3
    board_h = height + header_height + padding * 2
    board = Image.new("RGB", (board_w, board_h), (248, 249, 250))
    draw = ImageDraw.Draw(board)

    left_x = padding
    right_x = padding * 2 + width
    top_y = padding + header_height

    draw.text((left_x, padding + 8), "COLOR", fill=(17, 24, 39))
    draw.text((right_x, padding + 8), "GRAYSCALE (Luminance Hierarchy Check)", fill=(17, 24, 39))

    board.paste(color_img, (left_x, top_y))
    board.paste(gray_rgb, (right_x, top_y))
    board.save(board_path)

    hist = gray_l.histogram()
    total_pixels = width * height
    dark_ratio = sum(hist[:85]) / total_pixels if total_pixels else 0.0
    mid_ratio = sum(hist[85:200]) / total_pixels if total_pixels else 0.0
    light_ratio = sum(hist[200:]) / total_pixels if total_pixels else 0.0

    summary: dict[str, str | int | float] = {
        "input": str(input_path),
        "width": width,
        "height": height,
        "grayscale_path": str(gray_path),
        "comparison_path": str(board_path),
        "luminance_bins": {
            "dark_0_84_ratio": round(dark_ratio, 4),
            "mid_85_199_ratio": round(mid_ratio, 4),
            "light_200_255_ratio": round(light_ratio, 4),
        },
    }
    summary_path = out_dir / f"{stem}-grayscale-summary.json"
    summary_text = json.dumps(summary, indent=2, ensure_ascii=False)
    summary_path.write_text(summary_text + chr(10), encoding="utf-8")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Create color vs grayscale QA board for a figure.")
    parser.add_argument("input_image", type=Path, help="Path to the rendered figure (PNG/JPG/WebP).")
    parser.add_argument("--out-dir", type=Path, default=None, help="Output directory (defaults to input parent).")
    args = parser.parse_args()

    input_path = args.input_image.resolve()
    if not input_path.is_file():
        raise FileNotFoundError(f"Input image not found: {input_path}")

    out_dir = (args.out_dir or input_path.parent).resolve()
    result = build_grayscale_qa(input_path, out_dir)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
