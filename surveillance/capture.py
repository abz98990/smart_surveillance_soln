"""Opening a camera, and finding out which one actually works.

Kept apart from the pipeline so `run.py --check` can probe a camera without
pulling in the detection stack. OpenCV is imported inside the functions for the
same reason.
"""

BACKENDS = ("msmf", "dshow", "v4l2", "any")


def open_capture(source, backend="", width=0, height=0):
    """Open a capture, optionally forcing a backend and a capture resolution.

    On Windows the default Media Foundation backend will open some UVC cameras
    and then fail on the first read with 0x800706BE. DirectShow usually works
    where that happens, so the backend is configurable per camera.

    DirectShow also negotiates 640x480 by default whatever the camera can do,
    which throws away the resolution a small object like a handgun needs, so the
    frame size is requested explicitly when configured.
    """
    import cv2

    apis = {"msmf": cv2.CAP_MSMF, "dshow": cv2.CAP_DSHOW,
            "v4l2": cv2.CAP_V4L2, "any": cv2.CAP_ANY}
    api = apis.get(str(backend).lower().strip())
    capture = (cv2.VideoCapture(source) if api is None
               else cv2.VideoCapture(source, api))

    if width and height and capture.isOpened():
        capture.set(cv2.CAP_PROP_FRAME_WIDTH, int(width))
        capture.set(cv2.CAP_PROP_FRAME_HEIGHT, int(height))
    return capture


def probe(source, backend="", width=0, height=0):
    """Can we actually pull a frame from this source? Returns (note, ok)."""
    try:
        import cv2  # noqa: F401
    except ImportError:
        return "not probed (OpenCV missing)", True

    capture = None
    try:
        capture = open_capture(source, backend, width, height)
        if not capture.isOpened():
            return "cannot open", False
        ok, frame = capture.read()
        if not ok or frame is None:
            return "opens but delivers no frame - try backend: dshow", False
        height, width = frame.shape[:2]
        # An all-black frame usually means a placeholder such as Windows'
        # virtual camera rather than the camera the operator meant.
        if int(frame.max()) <= 2:
            return "{}x{}, but the frame is blank - wrong device?".format(
                width, height), False
        return "{}x{} frame ok".format(width, height), True
    except Exception as exc:
        return "probe failed: {}".format(exc), False
    finally:
        if capture is not None:
            capture.release()


def _largest_frame(capture, cv2):
    """Ask for more than the camera can give; it settles on its own maximum."""
    capture.set(cv2.CAP_PROP_FRAME_WIDTH, 4096)
    capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 2160)
    ok, frame = capture.read()
    return frame if ok and frame is not None else None


def scan(limit=5, out_dir=None):
    """Report which device indices and backends deliver a frame.

    Writes one sample image per working index, because on a machine with more
    than one camera the numbers alone do not say which is which.
    """
    try:
        import cv2
    except ImportError:
        print("OpenCV is not installed; pip install -r requirements.txt first.")
        return 1

    from pathlib import Path

    out_dir = Path(out_dir) if out_dir else Path.cwd() / "camera-scan"
    candidates = [("default", None), ("msmf", cv2.CAP_MSMF), ("dshow", cv2.CAP_DSHOW)]

    print("Scanning device indices 0-{}. A camera already held by another "
          "application will not appear.\n".format(limit - 1))
    found, saved = 0, []
    for index in range(limit):
        rows, best = [], None
        for name, api in candidates:
            capture = None
            try:
                capture = (cv2.VideoCapture(index) if api is None
                           else cv2.VideoCapture(index, api))
                if not capture.isOpened():
                    continue
                ok, frame = capture.read()
                if not ok or frame is None:
                    rows.append("{:<8} opens, no frame".format(name))
                    continue
                height, width = frame.shape[:2]
                note = ""
                if int(frame.max()) <= 2:
                    note = "  (blank - placeholder device?)"
                else:
                    bigger = _largest_frame(capture, cv2)
                    if bigger is not None:
                        big_h, big_w = bigger.shape[:2]
                        if (big_w, big_h) != (width, height):
                            note = "  (up to {}x{})".format(big_w, big_h)
                        if best is None:
                            best = (name, bigger)
                rows.append("{:<8} {}x{}{}".format(name, width, height, note))
            except Exception as exc:
                rows.append("{:<8} error: {}".format(name, exc))
            finally:
                if capture is not None:
                    capture.release()

        if rows:
            found += 1
            print("  index {}:".format(index))
            for row in rows:
                print("      " + row)
            if best is not None:
                out_dir.mkdir(parents=True, exist_ok=True)
                path = out_dir / "index{}-{}.jpg".format(index, best[0])
                if cv2.imwrite(str(path), best[1]):
                    saved.append(path)

    if not found:
        print("  no capture device responded on any index.")
        print()
        print("  Check that the camera is on a data port rather than a")
        print("  charge-only one, that no other application holds it, and that")
        print("  Settings > Privacy & security > Camera allows desktop apps.")
        return 1

    if saved:
        print("\nSample frames, so you can see which index is which camera:")
        for path in saved:
            print("   ", path)

    print()
    print("Put the working index in config.yaml as 'source'. If an index opens")
    print("but delivers no frame, add 'backend: dshow' to that camera, and set")
    print("width/height if you want more than the backend negotiates by default.")
    return 0
