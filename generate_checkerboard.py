import argparse
from pathlib import Path

import cv2
import numpy as np


def generate_checkerboard(cols, rows, square_px, margin_px, output):
    """Generate a chessboard image. cols/rows are square counts, not inner corners."""
    width = cols * square_px + margin_px * 2
    height = rows * square_px + margin_px * 2
    img = np.full((height, width), 255, dtype=np.uint8)

    for y in range(rows):
        for x in range(cols):
            if (x + y) % 2 == 0:
                x0 = margin_px + x * square_px
                y0 = margin_px + y * square_px
                img[y0 : y0 + square_px, x0 : x0 + square_px] = 0

    output.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(output), img)


def main():
    parser = argparse.ArgumentParser(description="Generate a checkerboard image for camera calibration.")
    parser.add_argument("--cols", type=int, default=10, help="Number of squares horizontally.")
    parser.add_argument("--rows", type=int, default=7, help="Number of squares vertically.")
    parser.add_argument("--square-px", type=int, default=120, help="Square size in screen pixels.")
    parser.add_argument("--margin-px", type=int, default=80, help="White margin around the board.")
    parser.add_argument("--output", default="checkerboard_9x6_inner.png", help="Output image path.")
    args = parser.parse_args()

    generate_checkerboard(
        cols=args.cols,
        rows=args.rows,
        square_px=args.square_px,
        margin_px=args.margin_px,
        output=Path(args.output),
    )

    print(f"Saved {args.output}")
    print(f"Inner corners: {args.cols - 1} x {args.rows - 1}")


if __name__ == "__main__":
    main()
