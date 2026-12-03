"""Read-out of the drum and rear cap cases (fea_shoulder.py DRUM_*, CAPB_*), the way the fork's record is read
(fork_r6_post.worst): for each measure the 300 highest nodes of the region are each averaged over the nodes within
0.5, 1 and 2 mm, and the worst ball of each size is reported with the place of the worst 0.5 mm ball.

    python drum_post.py <case> [...]

Both parts print with the roll axis (Z) vertical, so:
  von Mises                      against 45 MPa
  layer tension                  sigma_z, tension only, against 22.5 MPa
  layer tension, either sign     |sigma_z| (cases that can act in both directions: what the reversed load would pull on)
  shear across the layers        sqrt(txz^2 + tyz^2) against 13.0 MPa (assumed, as in the fork's record)

Left out on the drum: nodes within 7 mm of a lip screw's axis in the lip (Z over 24), where the load is put on rigidly, and
the pad (X under 108.9 within r 24 of the pitch axis), which is fixed. On the cap: nothing.
"""
import math
import sys

import numpy as np
from scipy.spatial import cKDTree

from dims import LIP_PCD_R, LUG_ANGLES, RX, RY
from fea_shoulder import F, LAYER, YIELD
from fork_r6_post import worst

HOLES = np.array([[RX + LIP_PCD_R * math.cos(math.radians(a)), RY + LIP_PCD_R * math.sin(math.radians(a))] for a in LUG_ANGLES])
ALLOW = {'von Mises': YIELD, 'layer tension': YIELD * LAYER, 'layer tension, either sign': YIELD * LAYER,
         'shear across the layers': YIELD * LAYER / math.sqrt(3.0)}


def read(case):
    z = np.load(F / (case + '.npz'))
    p, s = z['pos'], z['s']
    ok = np.ones(len(p), bool)
    if case.startswith('DRUM'):
        near_lip = (np.min(np.linalg.norm(p[:, None, :2] - HOLES[None], axis=2), axis=1) < 7.0) & (p[:, 2] > 24.0)
        near_pad = (p[:, 0] < 108.9) & (np.hypot(p[:, 1] - RY, p[:, 2]) < 24.0)
        ok = ~near_lip & ~near_pad
    tree = cKDTree(p)
    q = {'von Mises': s[:, 10], 'layer tension': np.maximum(s[:, 3], 0.0), 'layer tension, either sign': np.abs(s[:, 3]),
         'shear across the layers': np.sqrt(s[:, 5] ** 2 + s[:, 6] ** 2)}
    out = {}
    for k, v in q.items():
        b, at = worst(p, tree, v, ok)
        out[k] = dict(sf=[round(ALLOW[k] / max(x, 1e-9), 2) for x in b], at=at.round(1).tolist())
    return len(p), int(ok.sum()), out


if __name__ == '__main__':
    for c in sys.argv[1:]:
        n, m, out = read(c)
        print(f'{c}: {n} nodes, {m} read. SF worst 0.5 / 1 / 2 mm ball')
        for k, r in out.items():
            print('  %-28s %5.2f / %5.2f / %5.2f  at %s' % (k, *r['sf'], r['at']))
