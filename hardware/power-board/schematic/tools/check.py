"""Netlist checks for rev B: what the sheet is supposed to be, independent of how it was drawn.
check.py <tools dir> <net.net> [<project.kicad_pro>]: with the project file, also that its ESTOP and HV54 net classes
equal tools/domains.py's lists (tools/handfinish_prep.py writes them)."""
import sys
sys.path.insert(0,sys.argv[1]); from sx import *
N=parse(open(sys.argv[2]).read())
pin={}; nets={}
for net in getall(get(N,'nets'),'net'):
    nm=str(get(net,'name')[1]).lstrip('/'); nodes=[(str(get(x,'ref')[1]),str(get(x,'pin')[1])) for x in getall(net,'node')]
    nets[nm]=nodes
    for k in nodes: pin[k]=nm
comp={str(get(c,'ref')[1]):c for c in getall(get(N,'components'),'comp')}
val=lambda r:str(get(comp[r],'value')[1])
dnp=lambda r:any(str(get(p,'name')[1])=='dnp' for p in getall(comp[r],'property'))
n=lambda r,p:pin.get((r,str(p)))
fail=[]; cnt=[0]
def ok(c,m):
    cnt[0]+=1; print('ok  ' if c else 'FAIL',m)
    if not c: fail.append(m)
def two(a,b,pre=('R','C')):
    return [r for r in comp if r[0] in pre and r[1].isdigit() and {n(r,1),n(r,2)}=={a,b}]
def diode(k,a):
    # Device:D pin 1 is the cathode
    return [r for r in comp if r[0]=='D' and r[1].isdigit() and n(r,1)==k and n(r,2)==a]
# main path
ok(n('RS1',1)=='BAT' and n('RS1',4)==n('Q8',4)==n('Q9',4),'shunt from BAT to bank A drains')
ok(n('Q1',4)==n('Q2',4)=='MID' and all(n(q,p)=='MID' for q in ('Q8','Q9') for p in (2,3,5,6,7)),'bank A sources feed bank B drains at MID')
ok(all(n(q,p)=='VBUS' for q in ('Q1','Q2') for p in (2,3,5,6,7)),'sources on VBUS: body diodes carry regen to the pack')
ok(n('U1',2)==n('RS1',2) and two(n('U1',1),n('RS1',3),('R',)) and diode(n('U1',1),n('U1',2)) and diode(n('U1',2),n('U1',1)) and two(n('U1',2),n('U1',1),('C',)),'U1 VIN Kelvin on RS1, SENSE via 10R + antiparallel MBR0520LT1G +/-0.3 V clamp + diff cap')
ok(n('U1',9)=='VBUS' and n('U1',5)=='GND','U1 OUT VBUS')
ok(n('U1',4)=='GND','OVLO low')
ok(two('GATE',n('Q1',1)) and two('GATE',n('Q2',1)),'each gate own R to GATE')
ok(n('U8',15)=='GATE_A' and len(two('G1PD_A','GATE_A',('R',)))==1 and n('U8',13)=='MID' and n('U8',1)==n('U8',3)=='EN_A','U8 drives bank A through a slow pull-down, source on MID, EN and INP1 together')
fd=[n(r,2) for r in comp if r[0]=='D' and r[1].isdigit() and n(r,1)=='FLT_A' and n(r,2)!='GND']
ok(n('U8',5)=='FLT_A' and len(fd)==1 and two(fd[0],'UVLO',('R',)) and any(r[0]=='D' and n(r,1)=='FLT_A' and n(r,2)=='GND' for r in comp),'U8 FLT holds U1 off until bank A can close, through a diode (pull-down only) and a resistor, with FLT clamped against a UVLO fault')
csp=two('SH_P',n('U8',18),('R',)); csn=two('SH_N',n('U8',17),('R',)); csc=two(n('U8',18),n('U8',17),('C',))
ok(len(csp)==len(csn)==1 and val(csp[0])==val(csn[0])=='0R' and csc and all(dnp(c) for c in csc) and n('U8',8)=='ISCP_A' and n('U8',9)=='TMR_A','bank A short-circuit comparator on RS1, RC placeholder 0R fitted, cap DNP')
ok(two('TMR_A','GND',('R',)) and all(dnp(c) for c in two('TMR_A','GND',('C',))),'comparator latches off at its fastest (no TMR cap fitted)')
ok(not ({n('Q8',1),n('Q9',1),'GATE_A'} & {n('Q1',1),n('Q2',1),'GATE'}),'no gate net shared between banks')
ok(len(two('RUN_A','EN_A'))==1 and two('EN_A','GND') and diode('RUN_A','RUN'),'bank A enable from RUN through its own diode, pulled down')
ok(len(two('SW_D','MID',('R',)))==1 and len(two('MID','GND',('R',)))==1,'MID bias')
ok(n('U17',8)=='MID_S' and two('MID','MID_S',('R',)) and n('U17',9)=='GND' and n('U17',10)=='CL_TM' and two('CL_OUT','CL_TM',('R',)) and two('CL_TM','GND',('C',)),'U17 reads MID through a series resistor, clamp duty on IN+')
ok(n('U12',8)=='D_L2' and n('U11',8)=='VS_L1' and two('V_L1','VS_L1',('R',)) and diode('VS_L1','GND'),'U12 reads VBUS on R arm input; U11 reads V_L1 via 10k + BAT46W negative-flyback clamp')
ok(n('U1',3)=='UVLO' and len(two('RUN_B','UVLO'))==1 and len(two('UVLO','GND'))==1 and diode('RUN_B','RUN'),'UVLO only from RUN, through its own diode: no RUN, no bank')
ok(not any(r[0]=='R' and 'RUN' in (n(r,1),n(r,2)) and {n(r,1),n(r,2)}&{'UVLO','EN_A'} for r in comp),'no resistor from RUN straight to UVLO or EN_A: a pin fault cannot back-drive RUN')
ok(not any(n(r,q) in ('BAT','VBUS') for r,p in nets['UVLO'] if r[0] in 'RCD' for r2,q in pin if r2==r),'UVLO has no resistor, capacitor or diode to the bus')
# the same for every E-stop net and every 54 V source (tools/domains.py): no resistor, capacitor, diode, fuse or inductor
# joins an E-stop net to a 54 V net, a net riding on one, or the latch's own supply chain ahead of the regulator. The
# port INP pins are logic inputs fed from RUN_P through their resistors (domains.py lists INP_L* with the VBUS domain for
# spacing only). What this cannot see: leakage across a controller's own pins (U1, U8: the package sets it) and across
# the board surface (tools/route_checks.py checks 1, 4, 5).
import domains,re
hot=lambda x:domains.is_hv('/'+x) or x in ('BAT_F','BAT_R','BAT_CTL') or (domains.rides('/'+x) and not re.match(r'INP_L\d$',x))
leak=sorted({(e,r) for e in nets if domains.is_estop('/'+e) for r,p in nets[e] if r[0] in 'RCDFL' and r[1:].isdigit() for (r2,q),o in pin.items() if r2==r and q!=p and hot(o)})
ok(not leak,'no passive part joins an E-stop net to 54 V, to a net riding on 54 V or to the latch supply ahead of the regulator: '+str(leak))
pk=[r for r in comp if r[0]=='J' and n(r,1)=='BAT']
ok(len(pk)==1 and n(pk[0],2)=='GND' and not any(r[0]=='J' and r!=pk[0] for r,p in nets['BAT']),'pack in on one keyed two-pole connector, BAT and GND side by side')
# nothing bulky ahead of the bank
bat=[r for r,p in nets['BAT'] if r[0]=='C']
# rev B5 layout stage 2: the pack-entry ceramics (4 x 4.7 uF 100 V) take the bank-trip edge; about 14 mJ at 54.6 V, which
# the XT90S anti-spark plug absorbs, and the BMS close is set by the absorber cans. No bulk or polarized capacitance here.
def uf(v): import re; m=re.match(r'([\d.]+)uF',v); return float(m[1]) if m else 99
ok(all('CP_' not in str(get(comp[c],'footprint')[1]) and uf(val(c))<=4.7 for c in bat) and sum(uf(val(c)) for c in bat)<=20,'only ceramics, 20 uF or less, directly on BAT: '+str(bat))
jb=[r for r in comp if r[0]=='J' and val(r).startswith('Buck board pigtail')]
ok(len(jb)==1 and not any(r==jb[0] for r,p in nets['BAT']+nets['VBUS']),'converter connector on neither BAT nor VBUS')
jb=jb[0] if jb else 'J0'
ok(all(n(jb,p)!=n(jb,p+6) or n(jb,p)=='GND' for p in range(1,7)) and n(jb,1)==n(jb,2)=='BRK_F' and any(r[0]=='F' and {n(r,1),n(r,2)}=={'BRK_IN','BRK_F'} for r in comp),'converter input behind its soft start and a fuse')
qon=[q for q in comp if q[0]=='Q' and val(q)=='2N7002' and n(q,1)==n('U7',8) and two(n(q,3),n(jb,5),('R',)) and n(q,2)=='GND']
ok(len(qon)==1,'negative-logic ON/OFF pulled to -Vin only when U7 PGD is good')
ok(n('RS9',1)=='BAT' and n('RS9',4)==n('Q7',4) and n('Q7',2)=='BRK_IN','brick path from BAT, ahead of the E-stop bank')
ok(n('U7',2)==n('RS9',2) and n('U7',1)==n('RS9',3) and n('U7',3)==n('U7',2),'U7 Kelvin, UVLO on VIN')
ok(n('U7',4)=='GND' and n('U7',9)=='BRK_IN','U7 OVLO low, OUT on BRK_IN')
ok(not any(r in ('U7','Q7') for r,p in nets['RUN']+nets['VCTL']),'E-stop latch does not touch the brick path')
ok(all(val(c).startswith('2.2uF') for c in [r for r,p in nets['BRK_IN'] if r[0]=='C']),'brick input caps only 2.2 uF')
ok([n(jb,p) for p in range(1,13)]==['BRK_F','BRK_F','GND','GND','BRK_ON','+3V3_PI','GND','GND','SP_EN','GND','I2C_SCL','I2C_SDA'],'buck pigtail (split S1): J24 pinout, pin for pin (buck12/check_buck.py checks the same list on J1)')
# Micro-Fit 2x6: pin n faces pin n+6, and pins 1-6 and 7-12 are each a row. The 54 V input may face and sit next to GND
# only; SP_EN may face and sit next to GND only, so a contact short trips U7 or turns SPARE_SW off
NB=lambda p:[q for q in (p-6,p+6) if 1<=q<=12]+[q for q in (p-1,p+1) if (q-1)//6==(p-1)//6 and 1<=q<=12]
ok(all(n(jb,q) in ('GND','BRK_F') for p in (1,2) for q in NB(p)) and all(n(jb,q)=='GND' for p in range(1,13) if n(jb,p)=='SP_EN' for q in NB(p)),
   'buck pigtail: the 54 V input and SP_EN face and sit next to GND only')
# latch: R59 (22R pulse) sits upstream of F1 (250 mA, 50 A AIC) so F1 never sees >2.5 A even on a dead short
r59=[r for r in comp if r[0]=='R' and val(r).startswith('22R') and 'BAT' in (n(r,1),n(r,2))]
ro=({n(r59[0],1),n(r59[0],2)}-{'BAT'}).pop() if len(r59)==1 else None
f1=[r for r in comp if r[0]=='F' and ro in (n(r,1),n(r,2))] if ro else []
fo=({n(f1[0],1),n(f1[0],2)}-{ro}).pop() if len(f1)==1 else None
ok(n('U2',8)==n('U2',5)=='BAT_CTL' and len(r59)==1 and len(f1)==1 and fo and diode('BAT_CTL',fo),'LDO fed from BAT through 22R upstream of F1 (protects 50 A AIC), then ES1D series diode, EN tied')
ok(not diode('BAT_CTL','VCTL') and any(r[0]=='D' and n(r,1)=='VCTL' and n(r,2)=='GND' for r in comp),'no OUT-to-IN diode (series diode instead), VCTL clamped')
ok(any(val(c).startswith('10uF') for c in [r for r,p in nets['VCTL'] if r[0]=='C']),'VCTL output cap 10 uF')
ok(n('Q4',2)=='LOOP_RET' and n('Q4',3)=='RUN' and n('Q5',2)=='L_E','latch pair, seal-in NPN emitter through the watchdog switch')
wd=[q for q in comp if q[0]=='Q' and n(q,3)=='L_E' and n(q,2)=='GND']
uw=[u for u in comp if val(u).startswith('TPS3431')]
ok(len(wd)==1 and len(uw)==1 and n(wd[0],1)==n(uw[0],7) and two('VWD',n(uw[0],7),('R',)) and n(uw[0],1)=='VWD' and not any(x=='J21' for x,p in nets['VWD']),'watchdog: WDO pulls the series NPN base low; base fed from the watchdog rail, not the Pi')
ok(two('VCTL','VWD',('R',)) and any(r[0]=='D' and n(r,1)=='VWD' and n(r,2)=='GND' for r in comp),'watchdog rail from VCTL through a resistor and zener')
ok(n('J21',7)=='WD_FEED' and two('WD_FEED',n(uw[0],6),('R',)) and two(n(uw[0],6),'GND',('R',)),'heartbeat from the Pi through a series R, pulled down at the watchdog')
ok(n('J20',1)=='LOOP_OUT' and n('J20',2)=='GND' and n('J20',3)=='LOOP_RET','loop pins split by GND')
ok(not any(n('J20',p) in('VCTL',) for p in range(1,11)),'no bare 12 V on the loop connector')
ok(n('J20',4)=='GND' and n('J20',5)=='RST_SRC' and n('J20',8)=='GND','GND surrounds LOOP_RET (pins 2, 4, 8) on 2x5 Micro-Fit J20')
ok(n('J20',9)=='RST_IN' and n('J20',10)=='RUN_LED' and two('RUN','RUN_LED_G',('R',)) and two('RUN_LED_P','RUN_LED',('R',)),'J20 reset return and buffered current-limited RUN_LED')
ok(two('VCTL','LOOP_OUT') and two('VCTL','RST_SRC'),'loop and reset fed through resistors')
ok(not two('LOOP_RET','RST_IN'),'reset is not fed from the loop return (a held button must not re-arm)')
ok(two('RST_SRC','GND',('C',)),'reset source slowed by a cap: reset held at power-up does not arm the latch')
qi=[q for q in comp if q[0]=='Q' and n(q,3)=='RST_SRC' and n(q,2)=='GND']
ok(len([q for q in qi if n(q,1)==n(qi[0],1)])>=1 and two('VCTL',n(qi[0],1),('R',)) and any(r[0]=='Q' and n(r,3)==n(qi[0],1) and n(r,1)=='MID_B' for r in comp),'reset interlock: RST_SRC held low until MID is healthy')
ok(any(q[0]=='Q' and n(q,3)=='RST_SRC' and n(q,2)=='GND' and n(q,1)=='VB_B' for q in comp) and any(r[0]=='D' and n(r,1)=='VBUS' and n(r,2)=='VB_Z' for r in comp),'reset interlock: RST_SRC held low while VBUS is up')
# clamp
ok(n('U3',3)==n('U4',1) and n('U3',6)=='VCTL','reference on IN-, comparator on VCTL')
ok('Q6' in comp and 'CL_D' in [pin.get(('Q6',str(p))) for p in range(1,10)] and 'CL_G' in [pin.get(('Q6',str(p))) for p in range(1,10)] and 'GND' in [pin.get(('Q6',str(p))) for p in range(1,10)],'clamp FET D, G, S')
hs=[r for r in comp if r[0]=='J' and val(r).startswith('HS50')]
ok(len(hs)==2 and all(n(j,1)=='VBUS' and n(j,2)=='CL_D' for j in hs),'two brake resistors (2 x HS50 10R), each on its own header between VBUS and the FET drain')
d=[r for r in comp if r[0]=='D' and val(r).startswith('SK810L')]
ok(len([r for r in d if n(r,1)=='VBUS' and n(r,2)=='CL_D'])==1,'one SK810L freewheel diode (8 A for 5 Ohm parallel clamp)')
ok(len(diode('ABS','BAT'))==2 and len([c for c in [r for r,p in nets['ABS'] if r[0]=='C'] if val(c).startswith('47uF') and not dnp(c)])==8 and any(val(c).startswith('47uF') for c in [r for r,p in nets['ABS'] if r[0]=='C']) and two('ABS','GND',('R',)),'battery-side absorber: diode, cap, bleed')
absn=[r for r in comp if r[0]=='R' and {n(r,1),n(r,2)}=={'ABS_N','GND'}]
ok(any(val(c).startswith('47uF') for c in [r for r,p in nets['ABS_N'] if r[0]=='C']) and [r for r in absn if not dnp(r) and val(r)=='copper link'] and all(dnp(r) for r in absn if val(r)!='copper link'),'absorber ground leg: copper link fitted, close-surge option DNP')
ok(sum(1 for c in comp if c[0]=='C' and val(c).startswith('47uF 80V') and n(c,1)=='VBUS')==5,'five bus caps (235 uF)')
# meters
addr={}
SYM={'GND':0,'+3V3_PI':1,'I2C_SDA':2,'I2C_SCL':3}
for u in [c for c in comp if val(c).startswith('INA2')]:
    a=0x40|(SYM[n(u,1)]<<2)|SYM[n(u,2)]; ok(a not in addr,f'{u} address {a:#x}'); addr[a]=u
    ok(n(u,4)=='I2C_SDA' and n(u,5)=='I2C_SCL' and n(u,6)=='+3V3_PI' and n(u,7)=='GND',u+' bus and supply')
ok(len(addr)==5 and not {0x44,0x45,0x47,0x4D}&set(addr),'five meters here (4 upper-body ports + MID); legs on lower-body board, 0x47/0x4D on buck12')
ports=[u for u in comp if val(u).startswith('TPS48111')]
ok(len(ports)==4,'four upper-body limb port breakers')
for k in range(2,6):
    r=f'RS{k}'; u=f'U{k+9}'; t=f'L{k-1}'
    ok(n(r,1)=='VBUS' and n(u,10)==n(r,2) and n(u,9)==n(r,3) and n(u,8) in (f'VS_{t}',n(r,4)),r+' Kelvin to '+u)
    if t!='L2': ok(two(f'V_{t}',f'VS_{t}',('R',)) and diode(f'VS_{t}','GND'),t+' INA237 VBUS flyback clamp (10k + BAT46W)')
    p=[x for x in ports if n(x,20)==n(r,2)]
    q=[x for x in comp if x[0]=='Q' and n(x,4)==n(r,4)]
    ok(len(p)==1 and n(p[0],17)==n(r,3) and two(n(r,2),n(p[0],18),('R',)) and two(n(p[0],19),n(r,3),('R',)) and len(q)==1 and n(q[0],2)==n(p[0],13)==f'V_{t}',t+' port: shunt, breaker sense (RSET on CS+, RISCP to CS-), FET drain on the shunt, source on the output')
    ok(len(two(f'BST_{t}',f'V_{t}',('C',)))==1 and val(two(f'BST_{t}',f'V_{t}',('C',))[0]).startswith('0.47uF'),t+' port BST cap 0.47 uF (TI Eq. 4 + ~25 ms startup during Bank B ramp)')
    ok(n(p[0],1)!=n(p[0],3) and two('RUN_P',n(p[0],1),('R',)) and two('RUN_P',n(p[0],3),('R',)) and n(p[0],5)=='PORT_FLT_N' and two(n(p[0],9),'GND',('R',)),t+' port enabled from RUN_P, fault flag shared, latch-off resistor on TMR')
    ok(any(d[0]=='D' and n(d,1)==f'V_{t}' and n(d,2)=='GND' for d in comp),t+' output clamp to GND for the wiring current')
    j=[x for x in comp if x[0]=='J' and n(x,1)==f'V_{t}']
    ok(len(j)==1 and n(j[0],2)=='GND',t+' + and return on one pigtail pair')
ok(diode('RUN_P','RUN') and not any(x in ('U1','U8') for x,p in nets['RUN_P']),'ports take RUN through their own diode')
OPT={r for r in comp if {n(r,1),n(r,2),n(r,4)}&{'PRE_G','ABS_N'}}|{'C29'}|set(csc)|{r for r in comp if r[0]=='R' and {n(r,1),n(r,2)}=={'VBUS','GND'}}
legs=[r for r in comp if dnp(r) and r not in OPT]
# SPARE_SW enable to the buck board (split S1): fail-off. RUN feeds SP_EN only through 100k and a series diode, so the
# buck board or the pigtail can't drive RUN; nothing here pulls SP_EN up (the 68k pull-down is at the eFuse, check_buck.py)
spr=two('RUN','SP_ENR',('R',))
ok(len(spr)==1 and val(spr[0])=='100k' and diode('SP_EN','SP_ENR') and sorted(r for r,p in nets['SP_EN'])==sorted([diode('SP_EN','SP_ENR')[0],jb]) and n(jb,9)=='SP_EN','SPARE_SW enable: RUN through 100k and a series diode to J24 pin 9 only')
ok(not [r for r in comp if r[0] in 'FU' and '+12V' in {n(r,p) for p in range(1,10)}] and '+12V' not in nets and '+12V_RAW' not in nets,'no 12 V on this board (split S1)')
ok(len(legs)==(4+20+2),'aux port DNP (4 limb parts + 20 breaker parts + 2 VBUS clamp parts): '+str(len(legs)))
ok(not [r for r,p in nets['GND'] if r[0]=='J' and val(r).startswith('GND stud')],'no GND studs: each limb return sits beside its +')
ok(n('J21',1)=='+3V3_PI' and n('J21',2)=='I2C_SDA' and n('J21',3)=='GND' and n('J21',4)=='I2C_SCL' and n('J21',5)=='GND' and n('J21',8)=='PORT_FLT_J' and n('J21',10)=='GND' and two('PORT_FLT_N','PORT_FLT_J',('R',)),'Pi 2x5 Micro-Fit header: 3x GND interleaved with SDA/SCL, guarded port fault line')
ok(two('+3V3_PI','I2C_SDA',('R',)) and two('+3V3_PI','I2C_SCL',('R',)) and all(any(val(d)=='BAT54S' and n(d,3)==sig for d in comp) for sig in ('I2C_SDA','I2C_SCL','PORT_FLT_J','WD_FEED')) and any(val(d).startswith('SMAJ3.3A') and n(d,1)=='+3V3_PI' for d in comp),'J21 I2C pull-ups, BAT54S clamps on all Pi lines, and SMAJ3.3A on +3V3_PI')
ok(any(val(d)=='SMCJ58A' and n(d,1)=='VBUS' and n(d,2)=='GND' for d in comp),'VBUS local SMCJ58A transient clamp')
ok(n('J20',6)=='ESTOP_NO' and n('J20',7)=='GND','button NO on J20 pin 6 beside GND')
ok(two('NO_PU','ESTOP_NO') and diode('NO_PU','+3V3_PI') and two('ESTOP_NO','ESTOP_PI_N') and n('J21',6)=='ESTOP_PI_N','NO pull-up from the Pi rail through a blocking diode, series R to the Pi')
ok(n('D6',3)=='ESTOP_PI_N','clamp on the Pi pin')
ok(not any(r=='J21' for r,p in nets['RUN']+nets['VCTL']+nets['VBUS']),'nothing above 3.3 V on the Pi header')
ok(any(r[0]=='D' and n(r,1)=='MID_S' and n(r,2)=='GND' for r in comp),'U17 VBUS pin clamped')
ok(not any(n(u,p)=='I2C_SDA' for u in addr.values() for p in (1,2)),'no meter address strap on SDA')
# power-fail warning (rev B5): comparator on the converter input, own reference, hysteresis, open drain to the Pi
pf=[u for u in comp if val(u).startswith('TLV1805') and n(u,1)=='PF_OUT']
pr=[u for u in comp if val(u).startswith('LM4040') and n(u,1)=='PF_VR']
ok(len(pf)==1 and n(pf[0],6)=='VCTL' and n(pf[0],3)=='PF_SENSE' and n(pf[0],4)=='PF_REF' and len(pr)==1,'power-fail comparator on VCTL: sense on IN-, its own reference on IN+')
ok(two('BRK_IN','PF_SENSE',('R',)) and two('PF_SENSE','GND',('R',)) and two('PF_SENSE','GND',('C',)),'power-fail sense divided from the converter input (BRK_IN), RC filtered')
ok(two('PF_VR','PF_REF',('R',)) and two('PF_OUT','PF_REF',('R',)),'power-fail hysteresis: reference through a resistor, feedback from OUT')
qf=[q for q in comp if q[0]=='Q' and n(q,1)=='PF_OUT' and n(q,2)=='GND']
ok(len(qf)==1 and two(n(qf[0],3),'PWR_FAIL_N',('R',)) and n('J21',9)=='PWR_FAIL_N' and not two('PWR_FAIL_N','+3V3_PI',('R',)),'PWR_FAIL_N open drain on J21 pin 9, pull-up on the Pi side')
# layout rule classes: the project file's ESTOP and HV54 net classes are exactly tools/domains.py's lists for this netlist
# (the .kicad_dru's 1.5 mm rule works on the classes; a net missing from ESTOP is not protected by the DRC)
if len(sys.argv)>3:
    import json,domains
    pat=json.load(open(sys.argv[3]))['net_settings']['netclass_patterns']
    for cname,test in (('ESTOP',domains.is_estop),('HV54',domains.is_hv)):
        have={p_['pattern'] for p_ in pat if p_['netclass']==cname}; want={'/'+x for x in nets if test('/'+x)}
        ok(have==want,f'.kicad_pro net class {cname} equals tools/domains.py: missing {sorted(want-have)}, extra {sorted(have-want)}')
    dru=open(sys.argv[3][:-len('kicad_pro')]+'kicad_dru',encoding='utf-8').read().replace('\r','')
    # kicad-cli drops a malformed rules file without a word, and the fill then runs on the defaults: the file must parse
    import re as _re
    body=_re.sub(r'#[^\n]*','',dru); depth=0; okp=True
    for ch in _re.sub(r'"[^"]*"','""',body):
        depth+=ch=='('; depth-=ch==')'; okp=okp and depth>=0
    rules=_re.findall(r'\(rule (\w+)',body)
    ok(okp and depth==0 and body.count('(constraint ')==len(rules)==body.count('(condition ') and rules==['estop_to_54v','latch_supply_leak','estop_at_U1'],
       f'.kicad_dru is well formed: balanced, one constraint and one condition per rule, rules {rules}')
    ok(domains.leak_rule() in dru,'.kicad_dru rule latch_supply_leak equals tools/domains.py leak_rule() (LATCH_SUPPLY against LEAK_SENSITIVE, 1.5 mm)')
print('audited',cnt[0]); print('FAILS',len(fail))
sys.exit(1 if fail else 0)
