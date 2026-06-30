import argparse
from datetime import datetime
from pathlib import Path
import time

import cv2


def save_frame(output_dir, frame, saved):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    path = output_dir / f"calib_{timestamp}.jpg"
    cv2.imwrite(str(path), frame)
    print(f"Saved {path}")
    return saved + 1


def main():
    parser = argparse.ArgumentParser(description="Capture calibration images from a USB camera.")
    parser.add_argument("--camera", default="0", help="Camera index or device path, for example 0, 1, or /dev/video2.")
    parser.add_argument("--width", type=int, default=1280, help="Capture width.")
    parser.add_argument("--height", type=int, default=720, help="Capture height.")
    parser.add_argument("--output-dir", default="images", help="Directory to save captured images.")
    parser.add_argument("--headless", action="store_true", help="Save images without using cv2.imshow().")
    parser.add_argument("--count", type=int, default=25, help="Number of images to save in headless mode.")
    parser.add_argument("--interval", type=float, default=2.0, help="Seconds between saves in headless mode.")
    parser.add_argument("--warmup", type=float, default=2.0, help="Seconds to wait before saving in headless mode.")
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    camera = int(args.camera) if str(args.camera).isdigit() else args.camera
    cap = cv2.VideoCapture(camera)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, args.width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, args.height)

    if not cap.isOpened():
        raise RuntimeError(f"Cannot open camera {args.camera}")

    saved = 0

    if args.headless:
        print("Headless mode: no preview window will be opened.")
        print(f"Warmup: {args.warmup:.1f}s, count: {args.count}, interval: {args.interval:.1f}s")
        print("Move the camera/monitor between captures to get different angles and positions.")
        time.sleep(args.warmup)

        while saved < args.count:
            ok, frame = cap.read()
            if not ok:
                print("Failed to read frame")
                break

            saved = save_frame(output_dir, frame, saved)
            if saved < args.count:
                time.sleep(args.interval)

        cap.release()
        print(f"Done. Saved {saved} images to {output_dir}")
        return

    print("Controls: SPACE/s = save image, q/ESC = quit")
    print("Move the camera/monitor so the board appears at different angles and positions.")

    while True:
        ok, frame = cap.read()
        if not ok:
            print("Failed to read frame")
            break

        preview = frame.copy()
        cv2.putText(
            preview,
            f"saved: {saved} | SPACE/s save | q quit",
            (20, 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.9,
            (0, 255, 0),
            2,
            cv2.LINE_AA,
        )
        cv2.imshow("capture calibration images", preview)

        key = cv2.waitKey(1) & 0xFF
        if key in (ord("q"), 27):
            break
        if key in (ord(" "), ord("s")):
            saved = save_frame(output_dir, frame, saved)

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
