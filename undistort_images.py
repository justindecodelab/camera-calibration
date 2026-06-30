import argparse
import json
from pathlib import Path

import cv2
import numpy as np


def iter_images(input_path):
    path = Path(input_path)
    if path.is_file():
        return [path]

    exts = ("*.jpg", "*.jpeg", "*.png", "*.bmp")
    files = []
    for ext in exts:
        files.extend(path.glob(ext))
    return sorted(files)


def make_side_by_side(original, undistorted):
    h = min(original.shape[0], undistorted.shape[0])
    left = original[:h]
    right = undistorted[:h]
    return np.hstack([left, right])


def main():
    parser = argparse.ArgumentParser(description="Undistort one image or a directory of images without GUI.")
    parser.add_argument("--calibration", default="camera_calibration.json", help="Calibration JSON path.")
    parser.add_argument("--input", default="images", help="Input image file or directory.")
    parser.add_argument("--output-dir", default="undistorted", help="Output directory.")
    parser.add_argument("--alpha", type=float, default=1.0, help="0 crops black borders, 1 keeps full view.")
    parser.add_argument("--crop", action="store_true", help="Crop output to valid ROI.")
    parser.add_argument("--compare", action="store_true", help="Also save original/undistorted side-by-side images.")
    args = parser.parse_args()

    with open(args.calibration, "r", encoding="utf-8") as f:
        calib = json.load(f)

    calib_width = int(calib["image_size"]["width"])
    calib_height = int(calib["image_size"]["height"])
    camera_matrix = np.array(calib["camera_matrix"], dtype=np.float64)
    dist_coeffs = np.array(calib["distortion_coefficients"], dtype=np.float64)

    output_dir = Path(args.output_dir)
    compare_dir = output_dir / "compare"
    output_dir.mkdir(parents=True, exist_ok=True)
    if args.compare:
        compare_dir.mkdir(parents=True, exist_ok=True)

    files = iter_images(args.input)
    if not files:
        raise RuntimeError(f"No images found: {args.input}")

    saved = 0
    for path in files:
        img = cv2.imread(str(path))
        if img is None:
            print(f"Skip unreadable image: {path}")
            continue

        h, w = img.shape[:2]
        if (w, h) != (calib_width, calib_height):
            print(
                f"Warning: {path} size is {w}x{h}, calibration size is "
                f"{calib_width}x{calib_height}. Resizing for verification."
            )
            img = cv2.resize(img, (calib_width, calib_height))
            h, w = img.shape[:2]

        new_camera_matrix, roi = cv2.getOptimalNewCameraMatrix(
            camera_matrix,
            dist_coeffs,
            (w, h),
            args.alpha,
            (w, h),
        )
        undistorted = cv2.undistort(img, camera_matrix, dist_coeffs, None, new_camera_matrix)

        if args.crop:
            x, y, rw, rh = roi
            if rw > 0 and rh > 0:
                undistorted = undistorted[y : y + rh, x : x + rw]

        out_path = output_dir / f"{path.stem}_undistorted{path.suffix}"
        cv2.imwrite(str(out_path), undistorted)
        print(f"Saved {out_path}")

        if args.compare:
            compare = make_side_by_side(img, cv2.resize(undistorted, (img.shape[1], img.shape[0])))
            compare_path = compare_dir / f"{path.stem}_compare{path.suffix}"
            cv2.imwrite(str(compare_path), compare)
            print(f"Saved {compare_path}")

        saved += 1

    print(f"Done. Processed {saved} images.")


if __name__ == "__main__":
    main()
