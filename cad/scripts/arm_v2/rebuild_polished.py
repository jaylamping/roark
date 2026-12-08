"""One-shot clean rebuild of all North Star R01-D Left Arm parts after 3D clash & hard-stop pass."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import build_forearm as BF
import build_shoulder as BS
import build_upper_arm as BU
from sw_helpers import close_sw, log


def main():
    try:
        for mod, jobs in [
            (BS, ["drum", "yoke_front", "yoke_rear", "yoke_fea"]),
            (BU, ["halves"]),
            (BF, ["disc_in", "forearm"]),
        ]:
            for k in jobs:
                log(f"\n#### CLEAN REBUILD {mod.__name__}: {k}")
                mod.JOBS[k]()
    finally:
        close_sw()


if __name__ == "__main__":
    main()
