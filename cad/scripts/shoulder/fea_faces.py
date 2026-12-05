"""List the faces of an FEA copy that a case could pick: small cylinders and planes, with their boxes.

    python fea_faces.py <part key, e.g. drum> [max cylinder radius, default 3.5] [min plane area, default 30]
"""
import os
import sys
from collections import Counter

import fea_shoulder as FS
from swk import app, L, STATE

key = sys.argv[1]
rmax = float(sys.argv[2]) if len(sys.argv) > 2 else 3.5
amin = float(sys.argv[3]) if len(sys.argv) > 3 else 30.0
try:
    sw = app()
    sw.CloseAllDocuments(True)
    d = sw.OpenDoc6(str(FS.PARTS[key]), 1, 1, '', L(), L())
    inf = [FS.info(f) for f in FS.faces_of(d)]
    print('faces', len(inf), Counter(i[0] for i in inf))
    for t, r, n, b, a in sorted(inf, key=lambda i: (i[0], str(i[1]))):
        bb = [round(min(b[i], b[i + 3]), 2) for i in range(3)] + [round(max(b[i], b[i + 3]), 2) for i in range(3)]
        if t == 'cyl' and r <= rmax:
            print('cyl r %.3f' % r, bb, 'area %.1f' % a)
        if t == 'plane' and a >= amin:
            print('plane n', n, bb, 'area %.1f' % a)
    sw.CloseDoc(d.GetTitle)
finally:
    from cad_daddy import import_sw_instance
    end_session = import_sw_instance().end_session
    try:
        end_session(STATE)
    except Exception as e:
        print('end_session', e)
