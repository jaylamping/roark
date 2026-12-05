"""Gravity and a motor's torque together on the drum, by adding the solved cases (linear, same mesh).

    python drum_combo.py

The torque that reaches the drum about a motor's axis is that motor's torque, whatever makes it. So a stall with the arm
loaded is the gravity case with its moment about that axis replaced by the stall torque, either way:
  arm forward (DRUM_MX carries about 25 N.m about the pitch axis)   total pitch torque +60 / -60 / +20 / -20
  arm sideways (DRUM_MZf carries 23 N.m about the roll axis)         total roll torque  -60 / +60
  arm sideways with a pitch torque on top (no pitch moment of its own)   +-60, +-20
Read as drum_post reads every case.
"""
import numpy as np

import drum_post as D
from fea_shoulder import F

PITCH_G = 23.0 + 330.0 * 0.00599      # N.m about the pitch axis in DRUM_MX: the arm's 23 plus 330 N at the yaw axis' Z offset
ROLL_G = -23.0                        # N.m about the roll axis in DRUM_MZ


def combo(name, parts):
    pos, s = None, None
    for case, k in parts:
        z = np.load(F / (case + '.npz'))
        if pos is None:
            pos, s = z['pos'], z['s'].copy()
            s[:, 1:7] *= k
        else:
            assert np.allclose(pos, z['pos'])
            s[:, 1:7] += k * z['s'][:, 1:7]
    t = s[:, 1:7]
    s[:, 10] = np.sqrt(0.5 * ((t[:, 0] - t[:, 1]) ** 2 + (t[:, 1] - t[:, 2]) ** 2 + (t[:, 2] - t[:, 0]) ** 2) + 3 * (t[:, 3] ** 2 + t[:, 4] ** 2 + t[:, 5] ** 2))
    np.savez(F / (name + '.npz'), pos=pos, s=s)
    n, m, out = D.read(name)
    print('%-34s' % name + ' | '.join('%s %.2f / %.2f at %s' % (k[:5] if 'either' not in k else '+-lay', r['sf'][0], r['sf'][1], [round(v) for v in r['at']])
                                      for k, r in out.items() if 'either' not in k), flush=True)


if __name__ == '__main__':
    import sys
    tag = sys.argv[1] if len(sys.argv) > 1 else ''      # a rev B candidate (fea_shoulder DRUM_TAGS): its four cases share one mesh
    sfx = 'f_' + tag if tag else 'f'
    mx, ps = ('DRUM_MX' + sfx, 'DRUM_PSTALL' + sfx) if tag else ('DRUM_MX', 'DRUM_PSTALL')
    out = 'DRUM_C' + ('_' + tag if tag else '')
    for tq in (60.0, -60.0, 20.0, -20.0):
        combo(out + '_fwd_pitch%+d' % tq, [(mx, 1.0), (ps, (tq - PITCH_G) / 60.0)])
    for tq in (-60.0, 60.0, -20.0, 20.0):
        combo(out + '_side_roll%+d' % tq, [('DRUM_MZ' + sfx, 1.0), ('DRUM_RSTALL' + sfx, (tq - ROLL_G) / 60.0)])
    for tq in (60.0, -60.0, 20.0, -20.0):
        combo(out + '_side_pitch%+d' % tq, [('DRUM_MZ' + sfx, 1.0), ('DRUM_PSTALL' + sfx, tq / 60.0)])
