"""Read-out of the drum cases (fea_shoulder.py DRUM_*): the worst places away from the bolted faces, by von Mises and by
tension across the layers (sigma_z: the drum prints with the roll axis vertical), each as the single node, the mean of the
nodes within 0.5 mm and within 1 mm.

    python drum_post.py <case> [...]

Left out: nodes within 7 mm of a lip screw's axis in the lip (Z over 24), where the load is put on rigidly, and the pad
(X under 108.9 within r 24 of the pitch axis), which is fixed.
"""
import math
import sys

import numpy as np

from dims import LUG_ANGLES, LIP_PCD_R, RX, RY
from fea_shoulder import F, LAYER, YIELD

HOLES = np.array([[RX + LIP_PCD_R * math.cos(math.radians(a)), RY + LIP_PCD_R * math.sin(math.radians(a))] for a in LUG_ANGLES])


def read(case, n=5, apart=12.0):
    z = np.load(F / (case + '.npz'))
    p, s = z['pos'], z['s']
    near_lip = (np.min(np.linalg.norm(p[:, None, :2] - HOLES[None], axis=2), axis=1) < 7.0) & (p[:, 2] > 24.0)
    near_pad = (p[:, 0] < 108.9) & (np.hypot(p[:, 1] - RY, p[:, 2]) < 24.0)
    ok = ~near_lip & ~near_pad
    out = {}
    for name, v, allow in (('von Mises', s[:, 10], YIELD), ('layer tension', s[:, 3], YIELD * LAYER)):
        rows, seen = [], []
        for i in np.flatnonzero(ok)[np.argsort(v[ok])[::-1]]:
            if all(np.linalg.norm(p[i] - p[j]) > apart for j in seen):
                seen.append(i)
                d = np.linalg.norm(p - p[i], axis=1)
                rows.append(dict(at=p[i].round(1).tolist(), mpa=round(float(v[i]), 1), sf_node=round(allow / float(v[i]), 2),
                                 sf_05=round(allow / float(v[d <= 0.5].mean()), 2), n_05=int((d <= 0.5).sum()),
                                 sf_1=round(allow / float(v[d <= 1.0].mean()), 2), n_1=int((d <= 1.0).sum())))
            if len(seen) == n:
                break
        out[name] = rows
    return len(p), out


if __name__ == '__main__':
    for c in sys.argv[1:]:
        n, out = read(c)
        print(c, n, 'nodes')
        for k, rows in out.items():
            for r in rows:
                print('  %-14s %5.1f MPa  SF node %.2f | 0.5 mm %.2f (%d) | 1 mm %.2f (%d)  at %s' % (k, r['mpa'], r['sf_node'], r['sf_05'], r['n_05'], r['sf_1'], r['n_1'], r['at']))
