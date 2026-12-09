#!/bin/bash
# fab_package.sh : write the order package for the main board into ../fab/ from the committed board file
# (../layout/power_board_revb.kicad_pcb). The Gerbers are plotted from a copy of it whose zones kicad-cli has refilled
# with the project's rules (the .kicad_dru: the 1.5 mm E-stop and latch-supply rules, the fine-pitch rules), exactly as
# tools/verify_board.sh refills the copy it checks; the pcbnew zone filler the scripts use ignores the .kicad_dru, so the
# fills saved in the board file are never what is plotted. Then the package is checked against the board:
#   gerbers/   12 Gerber files (6 copper, 2 mask, 2 silkscreen, top paste, outline) and 2 Excellon drill files
#   power_board_revb-gerbers.zip   the same 14 files, for the fab's upload form
#   power_board_revb-pos.csv       positions of the fitted parts (top side; mm, board origin as in the Gerbers)
#   bom-jlc.csv                    Comment, Designator, Footprint, Quantity: one line per value and footprint, fitted parts
#   bom-digikey.csv                Quantity (for two sets with spares), Value / MPN, Reference designators, Footprint,
#                                  Manufacturer, Manufacturer PN, DigiKey PN, Supplier note: from ../kit-2sets.csv
#   BOARD.sha256                   the hash of the board file the package was made from
#   CHECK.txt                      tools/fab_check.py's comparison of the files with the board
# Nothing is ordered or uploaded. The board file itself is not changed. Run tools/verify_board.sh afterwards.
set -uo pipefail

wp() { (cd "$1" && (pwd -W 2>/dev/null || pwd)); }
ROOT=$(wp "$(dirname "$0")/.."); PB=$(wp "$ROOT/.."); B="$PB/layout/power_board_revb.kicad_pcb"; OUT="$PB/fab"
KP="/c/Program Files/KiCad/10.0/bin/python.exe"; KC="/c/Program Files/KiCad/10.0/bin/kicad-cli.exe"
[ -x "$KP" ] || { KP=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3; KC=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli; }
PY=python3; "$PY" -c "" 2>/dev/null || PY=python
export MSYS_NO_PATHCONV=1
rm -rf "$OUT/gerbers"; mkdir -p "$OUT/gerbers"
# the refilled copy: board, project and rules under one name in a temp dir, refilled and saved by kicad-cli's DRC run
RF=$(mktemp -d); RF=$(cd "$RF" && (pwd -W 2>/dev/null || pwd)); trap 'rm -rf "$RF"' EXIT
cp "$B" "$RF/power_board_revb.kicad_pcb" && cp "$PB/layout/power_board_revb.kicad_pro" "$RF/power_board_revb.kicad_pro" && cp "$PB/layout/power_board_revb.kicad_dru" "$RF/power_board_revb.kicad_dru" || { echo 'copying the board failed'; exit 1; }
"$KC" pcb drc --refill-zones --save-board --format json -o "$RF/drc.json" "$RF/power_board_revb.kicad_pcb" > "$RF/drc.log" 2>&1; rc=$?
# kicad-cli exits 0 also with violations (no --exit-code-violations); a missing report or a parse error is a failure
{ [ "$rc" = 0 ] && [ -s "$RF/drc.json" ]; } || { cat "$RF/drc.log"; echo "refill failed (kicad-cli exit $rc)"; exit 1; }
if grep -qi 'error' "$RF/drc.log"; then cat "$RF/drc.log"; echo 'refill: kicad-cli reported an error (a malformed .kicad_dru is ignored silently otherwise)'; exit 1; fi
P="$RF/power_board_revb.kicad_pcb"
# Rev B6.1 stencil hygiene (temp export copy only):
# 1. Strip F.Paste from all DNP pads -> 0 DNP paste flashes on the first-build stencil
# 2. Trim D2PAK-7 thermal tab paste coverage from ~94% -> ~64% (-10% per side) to prevent hot-plate floating
"$KP" - "$P" <<'PYEOF' || exit 1
import os, pcbnew, sys
MM = pcbnew.ToMM
b = pcbnew.LoadBoard(sys.argv[1])
stripped = 0; trimmed = 0
for f in b.GetFootprints():
    if f.IsDNP():
        for pd in f.Pads():
            ls = pd.GetLayerSet()
            if ls.Contains(pcbnew.F_Paste):
                ls.RemoveLayer(pcbnew.F_Paste); pd.SetLayerSet(ls); stripped += 1
    elif 'TO-263-7' in f.GetFPIDAsString():
        for pd in f.Pads():
            ls = pd.GetLayerSet()
            sz = pd.GetSize()
            # KiCad TO-263-7 uses 4 paste-only apertures (~4.5x5.3 mm, area ~24 mm^2 each); shrink 0.81x -> ~61.6% total tab paste
            if ls.Contains(pcbnew.F_Paste) and MM(sz.x) * MM(sz.y) >= 10.0:
                pd.SetSize(pcbnew.VECTOR2I(int(round(sz.x * 0.81)), int(round(sz.y * 0.81))))
                trimmed += 1
b.Save(sys.argv[1])
print(f'stencil hygiene: stripped F.Paste from {stripped} DNP pads; trimmed {trimmed} D2PAK paste apertures to ~62% coverage')
sys.stdout.flush(); os._exit(0)
PYEOF
LAYERS=F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,F.Mask,B.Mask,F.SilkS,B.SilkS,F.Paste,Edge.Cuts
"$KC" pcb export gerbers -l "$LAYERS" --subtract-soldermask --no-netlist -o "$OUT/gerbers/" "$P" > "$OUT/export.log" 2>&1 || { cat "$OUT/export.log"; echo 'gerber export failed'; exit 1; }
"$KC" pcb export drill --format excellon --excellon-units mm --excellon-separate-th --generate-map --map-format gerberx2 -o "$OUT/gerbers/" "$P" >> "$OUT/export.log" 2>&1 || { cat "$OUT/export.log"; echo 'drill export failed'; exit 1; }
rm -f "$OUT"/gerbers/*-drl_map.gbr "$OUT"/gerbers/*.gbrjob
"$KC" pcb export pos --format csv --units mm --side front --exclude-dnp -o "$OUT/power_board_revb-pos.csv" "$P" >> "$OUT/export.log" 2>&1 || { cat "$OUT/export.log"; echo 'position export failed'; exit 1; }
rm -f "$OUT/export.log"
# the files carry no creation date, so a re-run on an unchanged board gives identical files
for f in "$OUT"/gerbers/*.g*; do sed -e '/^%TF.CreationDate/d' -e 's/ date [0-9T: +-]*[*]$/*/' "$f" > "$f.sedtmp" && mv "$f.sedtmp" "$f" || exit 1; done
for f in "$OUT"/gerbers/*.drl; do sed -e 's/ date [0-9T: +-]*$//' -e '/TF.CreationDate/d' "$f" > "$f.sedtmp" && mv "$f.sedtmp" "$f" || exit 1; done
"$PY" - "$PB" <<'PYEOF'
import csv,sys,zipfile,os,glob
PB=sys.argv[1]; out=PB+'/fab'
rows=list(csv.reader(open(PB+'/bom-rev-B.csv',encoding='utf-8')))[1:]
w=csv.writer(open(out+'/bom-jlc.csv','w',newline='',encoding='utf-8'),lineterminator='\n'); w.writerow(['Comment','Designator','Footprint','Quantity'])
for refs,val,fp,qty,dnp in rows:
    if not dnp: w.writerow([val,refs,fp.split(':')[-1],qty])
kit=[r for r in csv.reader(open(PB+'/kit-2sets.csv',encoding='utf-8')) if r and r[0] in ('main','assembly')]
w=csv.writer(open(out+'/bom-digikey.csv','w',newline='',encoding='utf-8'),lineterminator='\n'); w.writerow(['Quantity','Value / MPN','Reference designators','Footprint','Manufacturer','Manufacturer PN','DigiKey PN','Supplier note'])
for r in kit: w.writerow([r[7],r[2],r[1],r[3]]+(r[8:12]+['','','',''])[:4])
z=out+'/power_board_revb-gerbers.zip'
if os.path.exists(z): os.remove(z)
with zipfile.ZipFile(z,'w',zipfile.ZIP_DEFLATED) as f:
    for g in sorted(glob.glob(out+'/gerbers/*')):
        zi=zipfile.ZipInfo(os.path.basename(g),date_time=(2026,1,1,0,0,0)); zi.compress_type=zipfile.ZIP_DEFLATED   # fixed date: the zip changes only when a file does
        f.writestr(zi,open(g,'rb').read())
print('wrote',len(glob.glob(out+'/gerbers/*')),'gerber and drill files, the zip, the position file and two BOM files')
PYEOF
"$PY" -c "import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest(),' layout/power_board_revb.kicad_pcb')" "$B" > "$OUT/BOARD.sha256"
"$KP" -c "import os,sys,runpy,traceback; sys.argv=sys.argv[1:]; rc=0
try: runpy.run_path(sys.argv[0],run_name='__main__')
except SystemExit as e: rc=e.code if isinstance(e.code,int) else (1 if e.code else 0)
except BaseException: traceback.print_exc(); rc=1
sys.stdout.flush(); sys.stderr.flush(); os._exit(rc)" "$ROOT/tools/fab_check.py" "$B" "$OUT" > "$OUT/CHECK.txt" 2>&1; rc=$?
grep -v 'memory leak\|GetWidth called\|image handler' "$OUT/CHECK.txt" > "$OUT/CHECK.tmp"; mv "$OUT/CHECK.tmp" "$OUT/CHECK.txt"; cat "$OUT/CHECK.txt"
exit $rc
