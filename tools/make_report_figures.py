#!/usr/bin/env python3
"""Figures for the report that are not UML.

    python tools/make_report_figures.py

Writes into docs/diagrams/ alongside the UML set.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from diagram_kit import BLUE, GREEN, GREY, INK, LINE, MUTED, RED, SAND, WHITE, Canvas

OUT = Path(__file__).resolve().parent.parent / "docs" / "diagrams"


def containment_vs_iou():
    """Why IoU fails at weapon-to-person association."""
    c = Canvas(1500, 820)
    c.title("Associating a weapon with a person: containment vs IoU")

    # -- left panel: the geometry
    c.text(370, 100, "The situation", size=17, weight="bold")
    c.rect(250, 140, 240, 520, fill="#EAF2FB", stroke=LINE, width=3)
    c.text(370, 168, "person", size=15, weight="bold", fill=LINE)

    c.rect(330, 380, 80, 44, fill="#F7D7D4", stroke=RED, width=3)
    c.text(370, 402, "handgun", size=12, weight="bold", fill="#A03A32")

    c.line([(250, 690), (490, 690)], stroke=MUTED)
    c.text(370, 712, "person box  240 x 520 px", size=13, fill=MUTED)
    c.line([(330, 350), (410, 350)], stroke=MUTED)
    c.text(370, 330, "weapon box  80 x 44 px", size=13, fill=MUTED)

    # -- right panel: the two measures
    c.text(1010, 100, "The two candidate measures", size=17, weight="bold")

    c.rect(740, 150, 540, 200, fill="#FDECEA", stroke=RED, width=2)
    c.text(770, 186, "Intersection over Union", size=16, weight="bold", anchor="start")
    c.text(770, 226, "area(w ∩ p)  /  area(w ∪ p)", size=15, anchor="start")
    c.text(770, 268, "=  3,520  /  124,800", size=15, anchor="start", fill=MUTED)
    c.text(770, 308, "=  0.028", size=22, weight="bold", anchor="start", fill="#A03A32")
    c.text(1250, 308, "fails any sensible threshold", size=13, fill=MUTED, anchor="end")

    c.rect(740, 400, 540, 200, fill="#E9F4EC", stroke="#3C8A55", width=2)
    c.text(770, 436, "Containment", size=16, weight="bold", anchor="start")
    c.text(770, 476, "area(w ∩ p)  /  area(w)", size=15, anchor="start")
    c.text(770, 518, "=  3,520  /  3,520", size=15, anchor="start", fill=MUTED)
    c.text(770, 558, "=  1.00", size=22, weight="bold", anchor="start", fill="#2E6B3F")
    c.text(1250, 558, "threshold ships at 0.30", size=13, fill=MUTED, anchor="end")

    c.rect(740, 640, 540, 110, fill="#FFFDF5", stroke=MUTED, width=2)
    c.lines_of_text(1010, 695, [
        "A weapon box is a small fraction of a person box, so union is",
        "dominated by the person and IoU collapses even when the weapon",
        "lies entirely inside. Containment normalises by the weapon alone.",
    ], size=13, leading=24)

    return c, "C1_containment_vs_iou"


def architecture_comparison():
    """YOLO11n against YOLO12n on both tasks."""
    c = Canvas(1360, 900)
    c.title("YOLO11n against YOLO12n — identical data, epochs, batch and seed")

    groups = [
        ("Fire — mAP@50", 0.4583, 0.4305),
        ("Fire — mAP@50-95", 0.1995, 0.1772),
        ("Handgun — mAP@50", 0.8360, 0.8420),
        ("Handgun — mAP@50-95", 0.7103, 0.6958),
    ]

    base_y, height, left = 690, 480, 210
    span = 275
    bar_w = 78

    # axis
    c.line([(left - 40, base_y), (1310, base_y)], stroke=LINE, width=2)
    for value in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0):
        y = base_y - value * height
        c.line([(left - 40, y), (1310, y)], stroke="#E2E7EC", width=1)
        c.text(left - 58, y, "{:.1f}".format(value), size=18, fill=MUTED, anchor="end")
    c.text(left - 130, base_y - height / 2, "score", size=18, fill=MUTED)

    for index, (label, v11, v12) in enumerate(groups):
        cx = left + index * span + 90
        for offset, value, colour, name in ((-46, v11, BLUE, "yolo11n"),
                                            (46, v12, SAND, "yolo12n")):
            top = base_y - value * height
            c.rect(cx + offset - bar_w / 2, top, bar_w, base_y - top,
                   fill=colour, stroke=LINE, width=2)
            c.text(cx + offset, top - 22, "{:.3f}".format(value),
                   size=19, weight="bold")
        winner = "yolo11n" if v11 >= v12 else "yolo12n"
        c.text(cx, base_y + 34, label, size=19, weight="bold")
        c.text(cx, base_y + 62, "ahead: " + winner, size=17, fill=MUTED)

    # legend
    c.rect(520, 800, 30, 22, fill=BLUE, stroke=LINE, width=2)
    c.text(562, 811, "yolo11n", size=19, anchor="start")
    c.rect(700, 800, 30, 22, fill=SAND, stroke=LINE, width=2)
    c.text(742, 811, "yolo12n", size=19, anchor="start")

    c.text(680, 862,
           "YOLO12n leads only on handgun mAP@50; YOLO11n leads both mAP@50-95 columns.",
           size=17, fill=MUTED)

    return c, "C2_architecture_comparison"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for builder in (containment_vs_iou, architecture_comparison):
        canvas, name = builder()
        _, png = canvas.save(OUT / name)
        print("wrote", png.name)


if __name__ == "__main__":
    main()
