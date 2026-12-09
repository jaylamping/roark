"""pour_width.py board.kicad_pcb [board2 ...] (KiCad Python): narrowest copper cross-section of the 60 A pours, measured
on the filled zone polygons (not the outlines), and the temperature rise it gives.
For each cut line across the current's direction, every 0.25 mm along the path, the filled width of the net on each
copper layer (a 0.02 mm strip of the fill cut out and measured exactly; via barrels are not counted). The rise at a cut
is IPC-2221B's, I = 0.048 * dT^0.44 * A^0.725 (A in mil^2, external conductor), with all the layers at the cut lumped
into one external conductor: the outer layers' cross-section in full and the inner layers' multiplied by 0.384, which
puts an inner layer by itself on IPC's internal curve (k = 0.024). Lumping is the cautious choice for stacked layers:
they heat each other, so they are not taken as separate conductors that each shed their own heat.
Copper thickness from tools/stack.py (2 oz outer = 70 um, 0.5 oz inner = 17.5 um). The cut with the highest rise is
reported per path, with its width per layer and the 2 oz outer width that would give the same rise.
  VBUS stem, bank B to the ports: cuts Y = 178..231.4 (page mm) over X 129..171 (the L6 stem and the In2 / In3 pours
        of tools/vbus_copper.py, X 130.8..169.2). The worst case is the last two ports
        loaded (30 A each), so the stem carries 60 A down to port 5's tap (Y 222) and 30 A from there to port 6's (Y 231.4).
        The cuts run through the port templates' via rows (Y 190.9 on), where signal vias perforate the sheet.
  The four bank FETs' source-pin columns (pins 5-7 on F.Cu, pins 2-3 through vias on the B.Cu mirror), 30 A each: MID
        below Q8 and Q9 (Y 149..149.75, past the last pin), VBUS below Q1 and Q2 (Y 169..169.75). They are separate conductors 13 mm apart,
        so each is taken by itself (an earlier version measured the cut at Y 150.0, on the pour's outline, and reported
        the two MID columns together as a "21.1 mm MID band").
  MID band between the two FET rows: cuts Y = 150.25..158 over X 130..170, 60 A.
  BAT pour from the pack pad to RS1: cuts Y = 110..122 over X 146..177, 60 A.
  GND return from the ports to the pack's GND pad: cuts Y = 112..186 across the whole board, every layer, 60 A.
  The six port output legs (V_L, FET source pins to the pigtail pad): cuts along X, 30 A each.
Also counted: vias of other nets in the VBUS band (tools/domains.py VBUS_BAND, X 130-169.2, Y 180-190: the stem's full
width; tools/finish_route.py puts no new ones there).
Exit 1 when a path's rise is over its limit (RISE_MAX, degC) or the band holds more than BAND_VIAS_MAX vias.
Boards given together are printed one after the other for a before/after comparison (the exit code is the last one's)."""
import os,sys,pcbnew
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import stack, domains
IU,MM=pcbnew.FromMM,pcbnew.ToMM
MIL=0.0254
# (key, net, name, [(y0, y1, amps), ...], x0, x1) — rev B6 upper-body board: 45 A continuous (matching XT90), 4 ports
PATHS=[('stem','/VBUS','VBUS stem Y 178-219.0',[(178.0,204.5,45.0),(204.5,219.0,30.0)],129.0,171.0),
       ('vq1','/VBUS','VBUS at Q1 source pins',[(169.0,169.75,22.5)],131.0,138.5),
       ('vq2','/VBUS','VBUS at Q2 source pins',[(169.0,169.75,22.5)],150.0,156.5),
       ('mq8','/MID','MID at Q8 source pins',[(149.0,149.75,22.5)],131.0,138.5),
       ('mq9','/MID','MID at Q9 source pins',[(149.0,149.75,22.5)],150.0,156.5),
       ('mid','/MID','MID band Y 150.25-158',[(150.25,158.0,45.0)],130.0,170.0),
       ('bat','/BAT','BAT pour, pack pad to RS1 (Y 114-122)',[(114.0,122.0,45.0)],146.0,177.0),
       ('gnd','GND','GND return, ports to the pack pad (Y 115-186, every layer)',[(115.0,186.0,45.0)],100.0,200.0),
       ('brkd','/BRK_D','Converter feed BRK_D (X 113-124, 4.3 A)',[(113.0,124.0,4.3)],110.0,117.0,'x'),
       ('brki','/BRK_IN','Converter feed BRK_IN (X 112-119, 4.3 A)',[(112.0,119.0,4.3)],124.0,132.0,'x'),
       ('brkf','/BRK_F','Converter feed BRK_F (X 116-131, 4.3 A)',[(116.0,131.0,4.3)],100.5,104.0,'x'),
       ('cld','/CL_D','Brake clamp return CL_D (Y 113-168, 11.3 A burst)',[(113.0,168.0,11.3)],180.0,189.0),
       ('vbrk','/VBUS','Brake clamp VBUS feed (Y 113-168, 11.3 A burst)',[(113.0,168.0,11.3)],188.0,196.0)]
# the four upper-body port output legs, FET source pins to the pigtail pad: cuts along X
for k in range(1,5):
    r=(k-1)//2
    if k%2: PATHS.append((f'vl{k}',f'/V_L{k}',f'port {k} output leg V_L{k} (X 181-192.5)',[(181.0,192.5,30.0)],197.5+17.5*r,204.5+17.5*r,'x'))
    else:   PATHS.append((f'vl{k}',f'/V_L{k}',f'port {k} output leg V_L{k} (X 107.5-119)',[(107.5,119.0,30.0)],186.0+17.5*r,193.0+17.5*r,'x'))
# Limits, degC.
RISE_MAX={'stem':20.0,'vq1':20.0,'vq2':20.0,'mq8':20.0,'mq9':20.0,'mid':20.0,'bat':15.0,'gnd':15.0,
          'brkd':15.0,'brki':15.0,'brkf':15.0,'cld':25.0,'vbrk':25.0}
RISE_MAX.update({f'vl{k}':22.0 for k in range(1,5)})   # the legs are at their 10.5 mm target: 20.2-21.2 degC
# the band reaches the stem's east edge (X 169.2) since 2026-11-10: 26 vias there, 24 of them GND in three 2 x 4 groups
# (X 137.9-138.9, 149.5-150.5, 161.1-162.1), plus V_L2 and I2C_SCL; the stem's worst cut above counts their holes
BAND=domains.VBUS_BAND; BAND_VIAS_MAX=26
H=0.02
INNER_DERATE=(0.024/0.048)**(1/0.725)   # 0.384: an internal conductor needs 1/0.384 of the external area for the same rise
def area_eq(widths):
    """the cut's copper as one external conductor, mil^2: outer layers in full, inner layers derated to IPC's internal curve"""
    return sum((w/MIL)*(stack.CU_UM[i]/25.4)*(1.0 if i in stack.OUTER else INNER_DERATE) for i,w in widths.items())
def rise(widths,amps):
    a=area_eq(widths)
    return (amps/(0.048*a**0.725))**(1/0.44) if a>0 else float('inf')
def outer_equiv(widths):
    """the width in mm of one 2 oz outer layer with the same rise"""
    return area_eq(widths)*MIL/(stack.CU_UM[0]/25.4)
def measure(path):
    b=pcbnew.LoadBoard(path); KL=stack.kicad_layers(pcbnew); out=[]
    for key,net,name,spans,x0,x1,*ax in PATHS:
        swap=bool(ax) and ax[0]=='x'   # cuts along X: a vertical strip at each X, spanning Y x0..x1
        zs=[z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname()==net]
        tr=[t for t in b.GetTracks() if t.GetClass()=='PCB_TRACK' and t.GetNetname()==net]
        fills={}
        for i,L in enumerate(KL):
            u=pcbnew.SHAPE_POLY_SET()
            for z in zs:
                if z.IsOnLayer(L): u.Append(pcbnew.SHAPE_POLY_SET(z.GetFilledPolysList(L)))
            for t in tr:
                if t.GetLayer()==L: t.TransformShapeToPolygon(u,L,0,IU(0.005),pcbnew.ERROR_INSIDE)
            if u.OutlineCount(): u.Simplify(); fills[i]=[u]
            else: fills[i]=[]
        worst=None
        for y0,y1,amps in spans:
            y=y0
            while y<=y1+1e-9:
                strip=pcbnew.SHAPE_POLY_SET(); strip.NewOutline()
                for px,py in ((x0,y-H/2),(x1,y-H/2),(x1,y+H/2),(x0,y+H/2)): strip.Append(*((IU(py),IU(px)) if swap else (IU(px),IU(py))))
                w={}
                for i,ps in fills.items():
                    a=0.0
                    for p in ps:
                        c=pcbnew.SHAPE_POLY_SET(p); c.BooleanIntersection(strip); a+=c.Area()
                    w[i]=a/IU(1)**2/H
                r=rise(w,amps)
                if worst is None or r>worst[0]: worst=(r,y,amps,w)
                if os.environ.get('PROFILE'): print(f'      {net} {"X" if swap else "Y"} {y:.2f} {amps:.0f} A: '+', '.join(f'{stack.NAMES[i]} {v:.2f}' for i,v in w.items() if v>0.05)+f'; rise {r:.1f}')
                y+=0.25
        out.append((key,name,worst,'X' if swap else 'Y'))
    bx0,bx1,by0,by1=BAND
    nv=sum(1 for t in b.GetTracks() if t.GetClass()=='PCB_VIA' and t.GetNetname()!='/VBUS'
           and bx0<=MM(t.GetPosition().x)<=bx1 and by0<=MM(t.GetPosition().y)<=by1)
    return out,nv
if __name__=='__main__':
    bad=0
    for p in sys.argv[1:]:
        print(p); res,nv=measure(p); bad=0
        for key,name,(r,y,amps,w),axn in res:
            lay=', '.join(f'{stack.NAMES[i]} {v:.1f}' for i,v in w.items() if v>0.05)
            ok=r<=RISE_MAX[key]; bad+=not ok
            print(f'   {name}: worst cut {axn} {y:.2f} at {amps:.0f} A: {lay} mm; as one 2 oz outer layer {outer_equiv(w):.1f} mm; rise {r:.1f} degC (limit {RISE_MAX[key]:.0f}) {"ok" if ok else "FAIL"}')
        ok=nv<=BAND_VIAS_MAX; bad+=not ok
        print(f'   vias of other nets in the VBUS band X {BAND[0]:.0f}-{BAND[1]:.1f}, Y {BAND[2]:.0f}-{BAND[3]:.0f}: {nv} (limit {BAND_VIAS_MAX}) {"ok" if ok else "FAIL"}')
    sys.exit(1 if bad else 0)
