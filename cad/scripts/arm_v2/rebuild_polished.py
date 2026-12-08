"""One-shot rebuild of the polished North Star R01-D v2.3 parts in a single warm SolidWorks session."""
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
            (BS, ["yoke_fea"]),
            (BU, ["halves", "upper_fea"]),
            (BF, ["disc_in", "disc_out", "forearm", "drive_shaft", "fore_fea", "wrist_fea"]),
        ]:
            for k in jobs:
                log(f"\n#### REBUILD {mod.__name__}: {k}")
                mod.JOBS[k]()
    finally:
        close_sw()


if __name__ == "__main__":
    main()
