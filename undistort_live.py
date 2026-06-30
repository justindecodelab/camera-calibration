import argparse
import json

import cv2
import numpy as np


def main():
    parser = argparse.ArgumentParser(description="Live USB camera undistortion preview.")
    parser.add_argument("--camera", default="0", help="Camera index or device path, for example 0, 1, or /dev/video2.")
    parser.add_argument("--calibration", default="camera_calibration.json", help="Calibration JSON path.")
    parser.add_argument("--alpha", type=float, default=1.0, help="0 crops black borders, 1 keeps full view.")
    args = parser.parse_args()

    with open(args.calibration, "r", encoding="utf-8") as f:
        calib = json.load(f)

    width = int(calib["image_size"]["width"])
    height = int(calib["image_size"]["height"])
    camera_matrix = np.array(calib["camera_matrix"], dtype=np.float64)
    dist_coeffs = np.array(calib["distortion_coefficients"], dtype=np.float64)

    camera = int(args.camera) if str(args.camera).isdigit() else args.camera
    cap = cv2.VideoCapture(camera)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)

    if not cap.isOpened():
        raise RuntimeError(f"Cannot open camera {args.camera}")

    new_camera_matrix, roi = cv2.getOptimalNewCameraMatrix(
        camera_matrix,
        dist_coeffs,
        (width, height),
        args.alpha,
        (width, height),
    )
    mapx, mapy = cv2.initUndistortRectifyMap(
        camera_matrix,
        dist_coeffs,
        None,
        new_camera_matrix,
        (width, height),
        cv2.CV_16SC2,
    )

    print("Controls: q/ESC = quit, c = toggle crop")
    crop = False

    while True:
        ok, frame = cap.read()
        if not ok:
            print("Failed to read frame")
            break

        if frame.shape[1] != width or frame.shape[0] != height:
            frame = cv2.resize(frame, (width, height))

        undistorted = cv2.remap(frame, mapx, mapy, cv2.INTER_LINEAR)
        if crop:
            x, y, w, h = roi
            if w > 0 and h > 0:
                undistorted = undistorted[y : y + h, x : x + w]

        cv2.imshow("original", frame)
        cv2.imshow("undistorted", undistorted)

        key = cv2.waitKey(1) & 0xFF
        if key in (ord("q"), 27):
            break
        if key == ord("c"):
            crop = not crop

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
