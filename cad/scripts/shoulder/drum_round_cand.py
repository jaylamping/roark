"""Candidate (2026-12-03, not adopted): rounds in the drum's sharp corners that govern DRUM_CAP_FE.md, on a COPY of the
released drum in cad/_sim/shoulder (drum_r2_fea.SLDPRT). The released part is not touched.

    python drum_round_cand.py [radius, default 2.0]

Edges, found afresh before each fillet (a rebuild drops the edge objects):
  TOPWIN    the two corners of the top connector window's front end (Z -6, X = RX +- 14), through the wall
  LIP_BELL  where the bell's wall meets the lip's rear face (Z 28.3) at Y = RY +- 9.5, X 119.5 to 123.4
"""
import shutil
import sys

import numpy as np

import fea_shoulder as FS
from dims import RX, RY, TOPWIN, LIP_Z0
from swk import OUT, L, STATE, app, edges_where, fillet, vol

SRC = OUT / 'shoulder_roll_drum_left.SLDPRT'
DST = FS.F / 'drum_r2_fea.SLDPRT'
GROUPS = {
    'TOPWIN_A': lambda p: abs(p[2] - TOPWIN['z1']) < 0.05 and abs(p[0] - (RX + TOPWIN['x'])) < 0.2 and 472.5 < p[1] < 478.0,
    'TOPWIN_B': lambda p: abs(p[2] - TOPWIN['z1']) < 0.05 and abs(p[0] - (RX - TOPWIN['x'])) < 0.2 and 472.5 < p[1] < 478.0,
    'LIP_BELL_A': lambda p: abs(p[2] - LIP_Z0) < 0.05 and 119.4 < p[0] < 123.5 and abs(p[1] - (RY + 9.4)) < 0.45,
    'LIP_BELL_B': lambda p: abs(p[2] - LIP_Z0) < 0.05 and 119.4 < p[0] < 123.5 and abs(p[1] - (RY - 9.4)) < 0.45,
}

if __name__ == '__main__':
    r = float(sys.argv[1]) if len(sys.argv) > 1 else 2.0
    try:
        sw = app()
        sw.CloseAllDocuments(True)
        shutil.copyfile(SRC, DST)
        d = sw.OpenDoc6(str(DST), 1, 1, '', L(), L())
        v0 = vol(d)
        for name, test in GROUPS.items():
            es = edges_where(d, test)
            for e in es:
                cp = e.GetCurveParams3
                print(' ', name, (np.array(cp.StartPoint[:3]) * 1e3).round(2).tolist(), (np.array(cp.EndPoint[:3]) * 1e3).round(2).tolist(), flush=True)
            got = fillet(d, es, [r, r * 0.75, r * 0.5, 1.0], 'R_' + name)
            print(name, len(es), 'edges, radius built:', got, 'volume change %.1f mm3' % (vol(d) - v0), flush=True)
        print('saved', d.Save3(1, L(), L()), 'volume', round(v0, 1), '->', round(vol(d), 1))
        sw.CloseDoc(d.GetTitle)
    finally:
        from sw_instance import end_session
        try:
            end_session(STATE)
        except Exception as ex:
            print('end_session', ex)
