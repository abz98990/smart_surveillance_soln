#!/usr/bin/env python3
"""Pick a confidence threshold from your own footage, not from the defaults.

    python tools/tune_threshold.py --negatives data/snapshots
    python tools/tune_threshold.py --negatives clean/ --positives guns/

A detector's shipped threshold was chosen on its training distribution. A room
it has never seen is a different distribution, so the honest way to set the
operating point is to measure it where the system actually runs.

`--negatives` is a folder of images containing NO weapon: every detection there
is a false positive by construction. Alert snapshots are ideal, since they are
exactly the frames that fired. `--positives`, if given, is a folder that does
contain the object, so the cost of raising the bar can be seen too.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from surveillance.config import PROJECT_ROOT, load_config

SUFFIXES = {".jpg", ".jpeg", ".png", ".bmp"}
STEPS = (0.25, 0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 0.90)


def scan(bundle, folder, cv2):
    """Highest confidence per image, and every confidence seen."""
    best, every, examined = {}, [], 0
    for path in sorted(Path(folder).iterdir()):
        if path.suffix.lower() not in SUFFIXES:
            continue
        image = cv2.imread(str(path))
        if image is None:
            continue
        examined += 1
        detections, _ = bundle.detect(image)
        scores = [d.confidence for d in detections]
        every += scores
        if scores:
            best[path.name] = max(scores)
    return best, every, examined


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--detector", default="weapon",
                        help="which detector to tune (default: weapon)")
    parser.add_argument("--negatives", required=True,
                        help="folder of images with NO instance of the object")
    parser.add_argument("--positives", default=None,
                        help="optional folder of images that DO contain it")
    parser.add_argument("--floor", type=float, default=0.05,
                        help="inference floor for the sweep (default 0.05)")
    args = parser.parse_args(argv)

    import cv2

    from surveillance.detectors import DetectorBundle

    config = load_config()
    chosen = [d for d in config.detectors if d.id == args.detector]
    if not chosen:
        sys.exit("no detector called {!r} in config.yaml".format(args.detector))
    shipped = chosen[0].conf

    bundle = DetectorBundle(tuple(chosen))
    bundle.load()
    bundle.set_confidence(args.detector, args.floor)

    worst, negative_scores, negative_count = scan(bundle, args.negatives, cv2)
    if not negative_count:
        sys.exit("no images found in {}".format(args.negatives))

    positive_best, positive_count = {}, 0
    if args.positives:
        positive_best, _, positive_count = scan(bundle, args.positives, cv2)

    print("detector          : {} (shipped threshold {:.2f})".format(
        args.detector, shipped))
    print("negative images   : {}".format(negative_count))
    if positive_count:
        print("positive images   : {}".format(positive_count))
    print()

    if not negative_scores:
        print("No false positives at all, down to a {:.0%} floor.".format(args.floor))
        print("The threshold is not what is causing your alerts.")
        return 0

    print("The {} worst false positives:".format(min(8, len(worst))))
    for name, score in sorted(worst.items(), key=lambda kv: -kv[1])[:8]:
        print("   {:>4.0%}  {}".format(score, name[:56]))
    print()

    header = "  thresh   frames still firing   share of negatives"
    if positive_count:
        header += "   positives kept"
    print(header)
    for threshold in STEPS:
        firing = sum(1 for s in worst.values() if s >= threshold)
        row = "  {:>5.0%}   {:>17}   {:>17.0%}".format(
            threshold, firing, firing / negative_count)
        if positive_count:
            kept = sum(1 for s in positive_best.values() if s >= threshold)
            row += "   {:>13.0%}".format(kept / positive_count)
        if abs(threshold - shipped) < 1e-6:
            row += "   <-- shipped"
        print(row)

    print()
    clean = [t for t in STEPS if not any(s >= t for s in worst.values())]
    if clean:
        print("Lowest threshold that silences every false positive here: "
              "{:.0%}".format(clean[0]))
        if positive_count:
            kept = sum(1 for s in positive_best.values() if s >= clean[0])
            print("  it would still catch {:.0%} of the positives you supplied"
                  .format(kept / positive_count))
        print()
        print("Set it in config.yaml under the {} detector:".format(args.detector))
        print("    conf: {:.2f}".format(clean[0]))
    else:
        print("Even at {:.0%} some false positives survive. A threshold alone "
              "will not fix this;".format(STEPS[-1]))
        print("raise min_consecutive_frames for the alert, or retrain with "
              "these frames as negatives.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
