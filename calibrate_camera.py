import argparse
import json
from pathlib import Path

import cv2
import numpy as np


def image_files(image_dir):
    exts = ("*.jpg", "*.jpeg", "*.png", "*.bmp")
    files = []
    for ext in exts:
        files.extend(Path(image_dir).glob(ext))
    return sorted(files)


def calibrate(args):
    pattern_size = (args.inner_cols, args.inner_rows)
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)

    objp = np.zeros((args.inner_rows * args.inner_cols, 3), np.float32)
    objp[:, :2] = np.mgrid[0 : args.inner_cols, 0 : args.inner_rows].T.reshape(-1, 2)
    objp *= args.square_size

    objpoints = []
    imgpoints = []
    accepted = []
    rejected = []
    image_size = None

    debug_dir = Path(args.debug_dir) if args.debug_dir else None
    if debug_dir:
        debug_dir.mkdir(parents=True, exist_ok=True)

    for path in image_files(args.image_dir):
        img = cv2.imread(str(path))
        if img is None:
            rejected.append({"file": str(path), "reason": "cannot read image"})
            continue

        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        current_size = gray.shape[::-1]
        if image_size is None:
            image_size = current_size
        elif current_size != image_size:
            rejected.append({"file": str(path), "reason": f"image size {current_size} != {image_size}"})
            continue

        flags = (
            cv2.CALIB_CB_ADAPTIVE_THRESH
            + cv2.CALIB_CB_NORMALIZE_IMAGE
            + cv2.CALIB_CB_FAST_CHECK
        )
        found, corners = cv2.findChessboardCorners(gray, pattern_size, flags)

        if not found:
            rejected.append({"file": str(path), "reason": "checkerboard not found"})
            continue

        corners_refined = cv2.cornerSubPix(gray, corners, (11, 11), (-1, -1), criteria)
        objpoints.append(objp.copy())
        imgpoints.append(corners_refined)
        accepted.append(str(path))

        if debug_dir:
            debug = img.copy()
            cv2.drawChessboardCorners(debug, pattern_size, corners_refined, found)
            cv2.imwrite(str(debug_dir / path.name), debug)

    if len(objpoints) < args.min_images:
        raise RuntimeError(
            f"Only {len(objpoints)} valid images found, need at least {args.min_images}. "
            "Capture more images with different positions and angles."
        )

    rms, camera_matrix, dist_coeffs, rvecs, tvecs = cv2.calibrateCamera(
        objpoints,
        imgpoints,
        image_size,
        None,
        None,
    )

    per_view_errors = []
    total_error = 0.0
    for i, obj in enumerate(objpoints):
        projected, _ = cv2.projectPoints(obj, rvecs[i], tvecs[i], camera_matrix, dist_coeffs)
        error = cv2.norm(imgpoints[i], projected, cv2.NORM_L2) / len(projected)
        per_view_errors.append(float(error))
        total_error += error
    mean_error = float(total_error / len(objpoints))

    result = {
        "image_size": {"width": image_size[0], "height": image_size[1]},
        "checkerboard": {
            "inner_cols": args.inner_cols,
            "inner_rows": args.inner_rows,
            "square_size": args.square_size,
            "square_size_unit": args.square_size_unit,
        },
        "rms_reprojection_error": float(rms),
        "mean_reprojection_error": mean_error,
        "camera_matrix": camera_matrix.tolist(),
        "distortion_coefficients": dist_coeffs.tolist(),
        "accepted_images": accepted,
        "rejected_images": rejected,
        "per_view_errors": per_view_errors,
    }

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)

    print(f"Accepted images: {len(accepted)}")
    print(f"Rejected images: {len(rejected)}")
    print(f"RMS reprojection error: {rms:.6f}")
    print(f"Mean reprojection error: {mean_error:.6f}")
    print("Camera matrix:")
    print(camera_matrix)
    print("Distortion coefficients:")
    print(dist_coeffs)
    print(f"Saved calibration to {output}")


def main():
    parser = argparse.ArgumentParser(description="Calibrate a USB camera using checkerboard images.")
    parser.add_argument("--image-dir", default="images", help="Directory containing calibration images.")
    parser.add_argument("--inner-cols", type=int, default=9, help="Checkerboard inner corners horizontally.")
    parser.add_argument("--inner-rows", type=int, default=6, help="Checkerboard inner corners vertically.")
    parser.add_argument("--square-size", type=float, default=1.0, help="Square size. Use 1.0 if only intrinsics are needed.")
    parser.add_argument("--square-size-unit", default="unit", help="Unit label, for example mm.")
    parser.add_argument("--min-images", type=int, default=10, help="Minimum valid images required.")
    parser.add_argument("--output", default="camera_calibration.json", help="Output calibration JSON.")
    parser.add_argument("--debug-dir", default="debug_corners", help="Directory for detected-corner preview images. Empty disables it.")
    args = parser.parse_args()

    calibrate(args)


if __name__ == "__main__":
    main()
