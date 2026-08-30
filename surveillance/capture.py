"""Opening a camera, and finding out which one actually works.

Kept apart from the pipeline so `run.py --check` can probe a camera without
pulling in the detection stack. OpenCV is imported inside the functions for the
same reason.
"""

BACKENDS = ("msmf", "dshow", "v4l2", "any")


def open_capture(source, backend=""):
    """Open a capture, optionally forcing a backend.

    On Windows the default Media Foundation backend will open some UVC cameras
    and then fail on the first read with 0x800706BE. DirectShow usually works
    where that happens, so the backend is configurable per camera.
    """
    import cv2

    apis = {"msmf": cv2.CAP_MSMF, "dshow": cv2.CAP_DSHOW,
            "v4l2": cv2.CAP_V4L2, "any": cv2.CAP_ANY}
    api = apis.get(str(backend).lower().strip())
    return cv2.VideoCapture(source) if api is None else cv2.VideoCapture(source, api)


def probe(source, backend=""):
    """Can we actually pull a frame from this source? Returns (note, ok)."""
    try:
        import cv2  # noqa: F401
    except ImportError:
        return "not probed (OpenCV missing)", True

    capture = None
    try:
        capture = open_capture(source, backend)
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


def scan(limit=5):
    """Report which device indices and backends deliver a frame."""
    try:
        import cv2
    except ImportError:
        print("OpenCV is not installed; pip install -r requirements.txt first.")
        return 1

    candidates = [("default", None), ("msmf", cv2.CAP_MSMF), ("dshow", cv2.CAP_DSHOW)]

    print("Scanning device indices 0-{}. A camera already held by another "
          "application will not appear.\n".format(limit - 1))
    found = 0
    for index in range(limit):
        rows = []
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
                blank = "  (blank - placeholder device?)" if int(frame.max()) <= 2 else ""
                rows.append("{:<8} {}x{}{}".format(name, width, height, blank))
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

    if not found:
        print("  no capture device responded on any index.")
        print()
        print("  Check that the camera is on a data port rather than a")
        print("  charge-only one, that no other application holds it, and that")
        print("  Settings > Privacy & security > Camera allows desktop apps.")
        return 1

    print()
    print("Put the working index in config.yaml as 'source'. If an index opens")
    print("but delivers no frame, add 'backend: dshow' to that camera.")
    return 0
