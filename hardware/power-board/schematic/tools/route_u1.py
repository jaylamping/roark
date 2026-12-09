#!/usr/bin/env python3
"""U1 (LM5069, bank B) escapes, drawn by hand before any routing. The package puts UVLO (pin 3, E-stop) between SH_P
(pin 2) and the GND pins, and both sense pins face RS1, so the router's escape would run 54 V copper alongside the UVLO
pad just outside the courtyard. Here every escape is one straight segment out of the courtyard (the fine-pitch rule in
the .kicad_dru covers copper that enters it), clear of the 1.5 mm E-stop rule beyond:
  - SH_P: pin 2 straight into the inner edge of RS1's SH_P pad (2.8 mm);
  - SH_N: pin 1 out and down to the inner edge of RS1's SH_N pad (6.0 mm), away from pin 3;
  - UVLO: pin 3 inward under the body to a via; it leaves on B.Cu (the router takes it from there).
Positions are taken from the pads, so the script follows U1 if tools/place.py moves it.
Run with KiCad's Python: <kicad python> tools/route_u1.py <board.kicad_pcb>   (in place)"""
import sys
import pcbnew
b=pcbnew.LoadBoard(sys.argv[1])
u=b.FindFootprintByReference('U1'); rs=b.FindFootprintByReference('RS1')
pad=lambda f,n: next(p for p in f.Pads() if p.GetNumber()==n)
mm=lambda v: (pcbnew.ToMM(v.x),pcbnew.ToMM(v.y))
V=lambda x,y: pcbnew.VECTOR2I(pcbnew.FromMM(x),pcbnew.FromMM(y))
def track(net,pts,w=0.25,layer=pcbnew.F_Cu):
    for a,c in zip(pts,pts[1:]):
        t=pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(pcbnew.FromMM(w)); t.SetLayer(layer); t.SetNet(b.FindNet(net)); t.SetLocked(True); b.Add(t)
p1,p2,p3=(mm(pad(u,n).GetPosition()) for n in '123'); s2,s3=mm(pad(rs,'2').GetPosition()),mm(pad(rs,'3').GetPosition())
yb=lambda p:(pcbnew.ToMM(p.GetBoundingBox().GetY()),pcbnew.ToMM(p.GetBoundingBox().GetBottom()))   # pad's Y extent on the board
(t2,b2),(t3,b3)=yb(pad(rs,'2')),yb(pad(rs,'3'))
dx=1 if s2[0]>p2[0] else -1   # RS1 to the right of U1's sense column (tools/place.py)
ex=s2[0]-dx*0.2               # inner edge of RS1's sense pads, 0.2 mm in
track('/SH_P',[p2,(ex,min(max(p2[1],t2+0.3),b2-0.04))])   # level with pin 2 (0.2 mm from pin 3), into the pad's sense end
# rev B6: U1 pin 1 is U1_SNS (behind R140 10R + D44 BAT46W + C96 100 nF differential clamp + C2 right above U1)
r140=b.FindFootprintByReference('R140')
if r140:
    def add_via(net, x, y):
        vv = pcbnew.PCB_VIA(b); vv.SetPosition(V(x,y)); vv.SetDrill(pcbnew.FromMM(0.3)); vv.SetWidth(pcbnew.FromMM(0.6)); vv.SetNet(b.FindNet(net)); vv.SetLocked(True); b.Add(vv)
    rp1,rp2=mm(pad(r140,'1').GetPosition()),mm(pad(r140,'2').GetPosition())
    d44=b.FindFootprintByReference('D44'); c96=b.FindFootprintByReference('C96'); c2=b.FindFootprintByReference('C2')
    # 1. U1_SNS: exit U1.1 SE to via (144.85, 129.45) (>1.5mm from U1.3 UVLO!) -> In3.Cu north -> via (141.50, 123.30) -> R140.2 -> D44.1 -> C96.2
    track('/U1_SNS',[p1,(144.85,129.45)],0.2,layer=pcbnew.F_Cu)
    add_via('/U1_SNS',144.85,129.45)
    track('/U1_SNS',[(144.85,129.45),(144.85,124.90),(142.78,123.30),(141.50,123.30)],0.2,layer=pcbnew.In3_Cu)
    add_via('/U1_SNS',141.50,123.30)
    track('/U1_SNS',[(141.50,123.30),(141.50,rp2[1]),rp2],0.2,layer=pcbnew.F_Cu)
    if d44 and c96:
        dp1,dp2=mm(pad(d44,'1').GetPosition()),mm(pad(d44,'2').GetPosition())
        cp1,cp2=mm(pad(c96,'1').GetPosition()),mm(pad(c96,'2').GetPosition())
        track('/U1_SNS',[(141.50,123.30),dp1,cp2],0.2,layer=pcbnew.F_Cu)
        # 2. SH_P -> D44.2 paired 0.6mm alongside SH_N on In2.Cu -> C96.1 -> C2.1
        track('/SH_P',[(147.15,128.35),(146.20,127.80),(146.20,122.70),(dp2[0],122.70)],0.2,layer=pcbnew.In2_Cu)
        add_via('/SH_P',dp2[0],122.70)
        track('/SH_P',[(dp2[0],122.70),dp2,(cp1[0],dp2[1]-0.8),cp1],0.25,layer=pcbnew.F_Cu)
        if c2:
            c2p1=mm(pad(c2,'1').GetPosition())
            track('/SH_P',[cp1,c2p1],0.25,layer=pcbnew.F_Cu)
    # SH_P Kelvin link: RS1.2 -> factory via (147.15, 128.35) -> In2.Cu Kelvin stub (149.05, 130.25)
    track('/SH_P',[s2,(146.95,127.95),(147.15,128.35)],0.2,layer=pcbnew.F_Cu)
    add_via('/SH_P',147.15,128.35)
    track('/SH_P',[(147.15,128.35),(149.05,130.25)],0.2,layer=pcbnew.In2_Cu)
    # 3. SH_N: RS1.3 -> factory via (146.55, 129.15) (4.4mm north of RUN_A & 5.6mm north of FLT_A!)
    #    -> In2.Cu east to Kelvin stub (148.75, 130.95) AND north to R140.1 via (144.43, 123.30)
    track('/SH_N',[s3,(ex,t3+0.3),(145.35,130.00),(145.85,129.85),(146.55,129.15)],0.2,layer=pcbnew.F_Cu)
    add_via('/SH_N',146.55,129.15)
    track('/SH_N',[(146.55,129.15),(146.95,129.15),(148.75,130.95)],0.2,layer=pcbnew.In2_Cu)
    track('/SH_N',[(146.55,129.15),(145.60,128.20),(145.60,rp1[1]-0.9),(rp1[0],rp1[1]-0.9)],0.2,layer=pcbnew.In2_Cu)
    add_via('/SH_N',rp1[0],rp1[1]-0.9)
    track('/SH_N',[(rp1[0],rp1[1]-0.9),rp1],0.2,layer=pcbnew.F_Cu)
else:
    track('/SH_N',[p1,(p1[0]+dx*1.45,p1[1]+1.6),(ex,t3+0.3)])
vx=p3[0]-dx*2.1
track('/UVLO',[p3,(vx,p3[1])])
v=pcbnew.PCB_VIA(b); v.SetPosition(V(vx,p3[1])); v.SetDrill(pcbnew.FromMM(0.3)); v.SetWidth(pcbnew.FromMM(0.6)); v.SetNet(b.FindNet('/UVLO')); v.SetLocked(True); b.Add(v)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(sys.argv[1]); print('U1 escapes: SH_P, SH_N, UVLO via at',round(vx,2),round(p3[1],2))
