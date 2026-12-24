"""Negative controls for the installed wall screenshots. Read-only."""
import argparse
from pathlib import Path
import numpy as np

from check_wall_frames import MODES, check, identify, samples, textures


def rejected(cells, bank, mode, hot):
    try:
        identify(cells, bank, mode, hot)
    except AssertionError:
        return
    raise AssertionError(("Damaged capture accepted", mode, hot))


def test(root, package, *, standalone=False, pack15=False):
    report = check(root, package, standalone=standalone, pack15=pack15)
    bank = textures(package, expected=report["package_sha256"])
    cases = 0
    for mode in MODES:
        for heat in ("hot", "cold"):
            cells = samples(root / mode / f"wall-{heat}.png")
            hot = heat == "hot"
            rejected(cells, bank, mode, not hot)
            for other in MODES:
                if mode != other:
                    rejected(cells, bank, other, hot)
            swapped = cells.copy()
            swapped[[1, 2]] = cells[[2, 1]]
            rejected(swapped, bank, mode, hot)
            rejected(np.roll(cells, 13, axis=0), bank, mode, hot)
            blank = cells.copy()
            blank[6] = 0
            rejected(blank, bank, mode, hot)
            blank = cells.copy()
            blank[-1] = 0
            rejected(blank, bank, mode, hot)
            cases += 7
    return cases


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("package", type=Path)
    parser.add_argument("--standalone", action="store_true")
    parser.add_argument("--pack15", action="store_true")
    args = parser.parse_args()
    print(f"Rejected {test(args.root, args.package, standalone=args.standalone, pack15=args.pack15)} incorrect texture comparisons.")
