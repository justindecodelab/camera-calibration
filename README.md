# USB Camera Calibration

This project calibrates a USB camera with OpenCV. It supports using a checkerboard
shown on a computer monitor, so a physical calibration board is optional.

Image capture and undistortion verification can run in either GUI or headless mode.

## Method Summary

This project uses a standard planar checkerboard calibration pipeline based on
OpenCV:

- Checkerboard corner detection with `cv2.findChessboardCorners()`.
- Sub-pixel corner refinement with `cv2.cornerSubPix()`.
- Planar camera calibration with `cv2.calibrateCamera()`, following the common
  Zhang-style calibration workflow using multiple views of a flat target.
- Reprojection error evaluation with `cv2.projectPoints()` and L2 image-space
  error.
- Lens distortion correction with `cv2.undistort()` or
  `cv2.initUndistortRectifyMap()` plus `cv2.remap()`.

The generated calibration file contains the image size, camera intrinsic matrix,
distortion coefficients, accepted/rejected image list, and per-image reprojection
errors.

## Files

- `generate_checkerboard.py`: generate a checkerboard image for monitor display.
- `capture_calibration_images.py`: capture calibration images from a USB camera.
- `calibrate_camera.py`: detect checkerboard corners and generate calibration parameters.
- `undistort_images.py`: undistort one image or a directory without GUI.
- `undistort_live.py`: live undistortion preview, requires OpenCV GUI support.
- `camera_calibration.json`: generated calibration result.
- `images/`: captured calibration images.
- `debug_corners/`: corner detection preview images generated during calibration.
- `undistorted/`: undistorted verification images.

## Install

Inside your Python environment:

```bash
pip install -r requirements.txt
```

## 1. Generate Checkerboard

```bash
python3 generate_checkerboard.py
```

This generates:

```text
checkerboard_9x6_inner.png
```

Open it fullscreen on a monitor. The default image has `10 x 7` squares, so the
inner-corner pattern is `9 x 6`.

For monitor-based calibration:

- Disable display scaling if possible.
- Disable night mode, dynamic brightness, and strong image enhancement.
- Avoid strong reflection on the screen.
- Keep the checkerboard fully visible in most frames.

## 2. Capture Images

If OpenCV GUI works in your environment, use interactive mode:

```bash
python3 capture_calibration_images.py --camera /dev/video2 --width 1280 --height 720
```

Controls:

- `SPACE` or `s`: save current frame.
- `q` or `ESC`: quit.

If OpenCV reports this error:

```text
cv2.imshow() ... The function is not implemented
```

use headless mode instead:

```bash
python3 capture_calibration_images.py \
  --camera /dev/video2 \
  --width 1280 \
  --height 720 \
  --headless \
  --count 25 \
  --interval 2
```

Headless mode saves one image every 2 seconds. Move the camera or monitor between
captures so the checkerboard appears at different positions and angles.

Recommended capture set:

- 20 to 40 images.
- Include center, edges, and corners of the image.
- Include left/right/up/down tilt.
- Include near and far distances.
- Avoid blurred frames.

Images are saved to:

```text
images/
```

## 3. Calibrate

For monitor-based calibration, if the real square size is unknown and only image
undistortion is needed, use `--square-size 1.0`:

```bash
python3 calibrate_camera.py \
  --image-dir images \
  --inner-cols 9 \
  --inner-rows 6 \
  --square-size 1.0
```

If the real displayed square size is known, pass the actual value:

```bash
python3 calibrate_camera.py \
  --image-dir images \
  --inner-cols 9 \
  --inner-rows 6 \
  --square-size 25 \
  --square-size-unit mm
```

Outputs:

```text
camera_calibration.json
```

Corner detection previews are saved to:

```text
debug_corners/
```

The current calibration result was:

```text
Accepted images: 23
Rejected images: 2
RMS reprojection error: 0.899493
Mean reprojection error: 0.079147
```

This is usually usable for USB camera undistortion. For more accurate measurement,
capture more diverse images and try to reduce RMS toward `0.5` or below.

## 4. Verify Undistortion Without GUI

Generate undistorted images and side-by-side comparison images:

```bash
python3 undistort_images.py \
  --calibration camera_calibration.json \
  --input images \
  --output-dir undistorted \
  --compare
```

Outputs:

```text
undistorted/*_undistorted.jpg
undistorted/compare/*_compare.jpg
```

The comparison image layout is:

```text
left: original image
right: undistorted image
```

To crop black borders from the corrected image:

```bash
python3 undistort_images.py \
  --calibration camera_calibration.json \
  --input images \
  --output-dir undistorted_crop \
  --compare \
  --crop
```

To verify one image:

```bash
python3 undistort_images.py \
  --calibration camera_calibration.json \
  --input images/example.jpg \
  --output-dir undistorted \
  --compare
```

Check the images in `undistorted/compare/`. The main visual check is whether
straight lines near the image edges become straighter after correction.

## 5. Live Undistortion

This requires OpenCV GUI support. It will not work if the installed OpenCV package
was built without HighGUI support.

```bash
python3 undistort_live.py --camera /dev/video2 --calibration camera_calibration.json
```

Controls:

- `c`: toggle ROI crop.
- `q` or `ESC`: quit.

If `cv2.imshow()` is unavailable, use `undistort_images.py` instead.

## Troubleshooting

### `cv2.imshow()` is not implemented

Your OpenCV package has no GUI backend. Use headless capture:

```bash
python3 capture_calibration_images.py --camera /dev/video2 --headless --count 25 --interval 2
```

and verify with:

```bash
python3 undistort_images.py --calibration camera_calibration.json --input images --compare
```

### Calibration rejects many images

Common causes:

- Wrong `--inner-cols` or `--inner-rows`.
- Checkerboard is partially outside the image.
- Motion blur.
- Reflection or moire from the monitor.
- The checkerboard is too small in the frame.

The default generated board is `9 x 6` inner corners, so use:

```bash
--inner-cols 9 --inner-rows 6
```

## Quality Reference

- `rms_reprojection_error < 0.5`: good.
- `0.5 <= rms_reprojection_error <= 1.0`: usually usable.
- `> 1.0`: capture better or more diverse images.
