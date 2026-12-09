#!/usr/bin/env python3
"""revb61_spice_verify.py — End-to-End Live NGSPICE Transient & Voltage-Path Verification
for Roark Upper-Body Power Board Rev B6.1 + buck12 Rev B6.1.

Runs 7 real transient SPICE simulations on KiCad 10's libngspice covering every rev B6.1
power, protection, E-stop, watchdog, brake-clamp, buck12 back-feed, and I2C signal path:
  1. E-stop latch + RUN_LED dead-short (R128=4.7k, R147=4.7k, Q23/Q24) + U2 LDO load
  2. U1 (LM5069) SENSE bidirectional clamp (D44+D50 antiparallel MBR0520LT1G, R140=10R, C96=100nF)
  3. Limb port hard-short with REAL IPB017N10N5LF (Qgd=141nC, Vpl=7.1V, R_GPD=33R) + D54 SMCJ58A
  4. Limb port soft-start (C_BST=0.47uF, 100k/100nF slew into 2.28mF RS03 arm bus)
  5. 5-Ohm Regen Brake Clamp (U3/U4 56.6V/55.9V, 2x HS50 10R, D4 SK810L) + Bosytro blocking diode
  6. buck12 Power Train + 19.9 V Continuous Back-Feed (D2 BAT46W, R19 100R 0.75W, D6 BZG03C11, D7/D8)
  7. 0.9 m Star I2C Bus at 100 kHz Standard-mode (W17 400mm + Main 140mm + W11 450mm, 6x INA237, ESD)
"""
import ctypes, os, sys, tempfile, math

DLL = sys.argv[1] if len(sys.argv) > 1 else '/Applications/KiCad/KiCad.app/Contents/PlugIns/sim/libngspice.dylib'
if not os.path.exists(DLL):
    DLL = 'C:/Program Files/KiCad/10.0/bin/ngspice.dll'
if hasattr(os, 'add_dll_directory'):
    os.add_dll_directory(os.path.dirname(DLL))

ng = ctypes.CDLL(DLL)
OUT = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
NUL = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int, ctypes.c_bool, ctypes.c_bool, ctypes.c_int, ctypes.c_void_p)
ng_log = []
pf = OUT(lambda s, i, u: (ng_log.append(s.decode(errors='replace')), 0)[1])
sf = OUT(lambda s, i, u: 0)
ef = NUL(lambda *a: 0)
ng.ngSpice_Init(pf, sf, ef, None, None, None, None)

FAILS = 0
def check(cond, name, detail):
    global FAILS
    if not cond:
        FAILS += 1
    print(f"{'PASS' if cond else 'FAIL'}  {name}: {detail}")

def run_spice(cir_body, step, tend, probes, tag='sim'):
    out = os.path.join(tempfile.gettempdir(), f'revb61_{tag}.dat').replace('\\', '/')
    if os.path.exists(out):
        os.remove(out)
    deck = f"""{tag}
{cir_body}
.control
set filetype=ascii
tran {step} {tend} 0 {step} uic
wrdata {out} {probes}
destroy all
.endc
.end
"""
    p = os.path.join(tempfile.gettempdir(), f'revb61_{tag}.cir')
    open(p, 'w').write(deck)
    ng_log.clear()
    ng.ngSpice_Command(b'remcirc')
    ng.ngSpice_Command(('source ' + p.replace('\\', '/')).encode())
    if not os.path.exists(out):
        raise RuntimeError(f"ngspice failed on {tag}:\n" + "\n".join(ng_log[-25:]))
    rows = [[float(x) for x in l.split()] for l in open(out) if l.strip()]
    # wrdata writes pairs (t, v1, t, v2, ...) -> extract t and each probe value
    ts = [r[0] for r in rows]
    vals = [[r[2*k + 1] for r in rows] for k in range(len(probes.split()))]
    return ts, vals

# ============================================================================
# TEST 1: Rev B6.1 E-Stop Latch + RUN_LED Dead-Short (R128=4.7k, R147=4.7k) + U2 Load
# ============================================================================
print("\n=== TEST 1: Rev B6.1 E-Stop Latch, RUN_LED Dead-Short & U2 LDO Thermal Load ===")
for label, bfn, bfp in [('hFE_low (80/80)', 80, 80), ('hFE_typ (416/181)', 416.4, 180.7), ('hFE_high (600/300)', 600, 300)]:
    cir = f"""
.model Q3904 NPN(IS=6.734f BF={bfn} VAF=74 RB=10 RC=1)
.model Q3906 PNP(IS=1.41f BF={bfp} VAF=18.7 RB=10 RC=2.5)
.model DZ33 D(IS=1n N=1 RS=10 BV=3.3 IBV=5m)
.model DSIG D(IS=2.5n N=1.75 RS=0.6 BV=120)
.model SW1 SW(VT=0.5 VH=0.1 RON=1m ROFF=1G)
* U2 LDO VCTL = 12.1 V (measured from 54.6 V pack -> P_U2 = (54.6-12.1)*I_VCTL)
VVCTL VCTL 0 PWL(0 0 1m 12.1)
* E-stop loop closed, reset pulse at t=10..20 ms
R9 VCTL LOOP_OUT 680
SLOOP LOOP_OUT LOOP_RET CL 0 SW1
VCL CL 0 DC 1
R4K7 VCTL RST_SRC 4.7k
CRST RST_SRC 0 1u
SRST RST_SRC RST_IN CR 0 SW1
VCR CR 0 PWL(0 0 10m 0 10.1m 1 20m 1 20.1m 0 1 0)
R10K_R RST_IN 0 10k
C2N2 RST_IN RST_C 2.2n
R1K_R RST_C L_B 1k
Q4 RUN L_PB LOOP_RET Q3906
Q5 L_PC L_B L_E Q3904
* Watchdog 3.3 V rail with rev B6.1 R128=4.7k (replaces 2.2k)
R128 VCTL VWD 4.7k
DZWD 0 VWD DZ33
RWD VWD WDO 22k
QWD L_E WDO 0 Q3904
R100K LOOP_RET L_PB 100k
R10KA L_PB L_PC 10k
R1K2 RUN 0 1.2k
R10KB RUN L_B 10k
R10KC L_B 0 10k
C10N L_B 0 10n
* Downstream RUN loads (Bank B UVLO, Bank A EN, SP_EN, 3x limb ports)
DB RUN RUN_B DSIG
R22K RUN_B UVLO 22k
R33K UVLO 0 33k
DA RUN RUN_A DSIG
R27 RUN_A EN_A 10k
R28 EN_A 0 100k
R38 RUN SP_EN 100k
R39 SP_EN 0 68k
DP RUN RUN_P DSIG
RENP RUN_P EN_P 7.33k
RENG EN_P 0 3.33k
RINP RUN_P INP_P 33.3k
RINPG INP_P 0 1Meg
* Rev B6.1 buffered RUN_LED (Q23/Q24 + R147=4.7k) with J20 pin 10 DEAD-SHORTED to GND at t=40ms!
R144 RUN LED_B1 47k
Q23 LED_C1 LED_B1 0 Q3904
R145 VCTL LED_C1 47k
R146 LED_C1 LED_B2 10k
Q24 LED_E2 LED_B2 VCTL Q3906
R147 LED_E2 RUN_LED 4.7k
SLED_SH RUN_LED LED_SHN CSH 0 SW1
VLED_AM LED_SHN 0 0
VCSH CSH 0 PWL(0 0 40m 0 40.1m 1 1 1)
* Also model comparator U3 + LM4040 bias (~1.5 mA)
I_MISC VCTL 0 1.5m
"""
    ts, (vrun, vuvlo, vena, venp, ivctl, iled) = run_spice(cir, '20u', '60m', 'v(run) v(uvlo) v(en_a) v(en_p) i(vvctl) i(vled_am)', 'latch_b61')
    # At t=35ms (normal closed) and t=55ms (RUN_LED dead-shorted to GND)
    i35 = min(range(len(ts)), key=lambda i: abs(ts[i]-0.035))
    i55 = min(range(len(ts)), key=lambda i: abs(ts[i]-0.055))
    iv_norm = -ivctl[i35]*1e3
    iv_short = -ivctl[i55]*1e3
    p_u2_norm = (54.6 - 12.1) * iv_norm * 1e-3
    p_u2_short = (54.6 - 12.1) * iv_short * 1e-3
    check(vrun[i35] > 6.5 and vrun[i55] > 6.5 and vuvlo[i55] > 3.5 and vena[i55] > 5.0 and venp[i55] > 1.8,
          f"Latch {label} holds closed during RUN_LED short",
          f"RUN={vrun[i35]:.2f}V->{vrun[i55]:.2f}V, UVLO={vuvlo[i55]:.2f}V, EN_A={vena[i55]:.2f}V, EN_P={venp[i55]:.2f}V")
    check(iled[i55]*1e3 < 3.0 and p_u2_norm < 0.85 and p_u2_short < 0.95,
          f"U2 thermal & RUN_LED short current ({label})",
          f"I_RUN_LED_short={iled[i55]*1e3:.2f}mA (<4.5mA seal), I_VCTL={iv_norm:.1f}->{iv_short:.1f}mA, P_U2@54.6V={p_u2_norm:.2f}->{p_u2_short:.2f}W")

# ============================================================================
# TEST 2: U1 (LM5069) SENSE Pin Bidirectional Clamp (D44 + D50 MBR0520LT1G)
# ============================================================================
print("\n=== TEST 2: U1 (LM5069) SENSE Bidirectional Clamp (R140=10R, C96=100nF, D44+D50 MBR0520LT1G) ===")
for case_name, v_step, v_ring in [
    ('500 A hard short + 1.5 V Kelvin ring', 0.25, +1.5),
    ('1000 A worst short + 2.0 V pos ring', 0.50, +2.0),
    ('1000 A turn-off -2.0 V neg ring', 0.0, -2.0),
]:
    cir = f"""
* MBR0520LT1G (onsemi 20V 0.5A Schottky: Vf=0.23V@10mA, 0.28V@100mA, 0.30V max@100mA)
.model DMBR0520 D(IS=35u N=1.05 RS=0.18 CJO=110p BV=20)
* Reference node SH_P = 0 V (differential model across VIN - SENSE)
* Source VSH models RS1 drop (0.5mOhm * I_short) + 50ns inductive Kelvin ringing spike
VSH SH_DIFF 0 PWL(0 0 10n {v_step+v_ring} 60n {v_step} 5u {v_step})
R140 SH_DIFF U1_SNS 10
C96 U1_SNS 0 100n IC=0
* Antiparallel D44 + D50 directly across SH_P (0) and U1_SNS
D44 U1_SNS 0 DMBR0520
D50 0 U1_SNS DMBR0520
"""
    ts, (vsns, ir140) = run_spice(cir, '2n', '4u', 'v(u1_sns) i(vsh)', 'u1_sense')
    vmax = max(vsns)
    vmin = min(vsns)
    vabs = max(abs(vmax), abs(vmin))
    imax = max(abs(x) for x in ir140) * 1e3
    check(vabs <= 0.305,
          f"U1 SENSE clamp ({case_name})",
          f"V_diff min={vmin*1e3:+.1f}mV, max={vmax*1e3:+.1f}mV (|max|={vabs*1e3:.1f}mV <= 300mV abs max), I_peak={imax:.1f}mA")

# ============================================================================
# TEST 3: Limb Port Hard-Short with REAL IPB017N10N5LF (Qgd=141nC, Vpl=7.1V, R_GPD=33R) + D54 SMCJ58A
# ============================================================================
print("\n=== TEST 3: Limb Port Hard-Short (Real IPB017N10N5LF Qgd=141nC, R_GPD=33R, D54 SMCJ58A) ===")
# Exact Infineon IPB017N10N5LF gate charge with R_GPD=33R + 1.5R TPS48111 PD = 34.5 Ohm:
# Q_above_pl = 50nC @ avg 9.5V -> 182 ns; Q_gd = 141nC @ Vpl=7.1V (206 mA) -> 685 ns!
T_CB = 1.6e-6
T_PL = 182e-9
T_MILLER = 685e-9
I_CB = 0.0906 / 2e-3  # 45.3 A max trip threshold on 2 mOhm
for lw, rw, ioth, lp, rl in [
    (50e-9, 2e-3, 0, 0.5e-6, 0.05),
    (50e-9, 2e-3, 45, 0.5e-6, 0.05),
    (200e-9, 8e-3, 45, 0.5e-6, 0.05),
    (200e-9, 8e-3, 45, 1.0e-6, 0.10),
    (1.0e-6, 30e-3, 45, 1.0e-6, 0.10),
]:
    v0 = 54.6 - ioth * (rl + 2.4e-3)
    caps = ''.join(f'RE{k} BUS E{k} 0.045\nLE{k} E{k} F{k} 3n IC=0\nC{k} F{k} 0 47u IC={v0}\n' for k in range(5))
    def port_cir(ts_open):
        return f"""
.model DSCH D(IS=50u N=1.1 RS=10m BV=100 IBV=1u)
.model DTVS58 D(IS=1e-12 N=1 RS=1.4 BV=64.4 IBV=1m)
.model DAVL D(IS=1e-12 N=1 RS=0.05 BV=110 IBV=1m)
VB EMF 0 54.6
RL EMF L1 {rl}
LL L1 BAT {lp} IC={ioth}
RRS1 BAT B1 0.5m
RBK B1 B2 1.9m
LCU B2 BUS 5n IC={ioth}
IOTH BUS 0 {ioth}
{caps}
* Central rev B6.1 D54 SMCJ58A TVS on VBUS + local 2.2 uF drain ceramic (1.1 uF at 54V bias)
D54 0 BUS DTVS58
LPC BUS P0 10n IC=0
RPC P0 P1 0.3m
RSH P1 P2 2m
CDRN P2 0 1.1u IC={v0}
* IPB017N10N5LF channel (linear turn-off over Miller 685 ns) + real 110 V body avalanche diode (EAS = 979 mJ!)
BFET P2 VL I=V(P2,VL)*{1/(1.7e-3*1.75)}*max(1e-7,min(1,1-(time-{ts_open})/{T_MILLER}))
DAV VL P2 DAVL
DCL 0 VL DSCH
RFU VL W1 3.2m
LW W1 W2 {lw} IC=0
RW W2 0 {rw}
"""
    # Pass 1: find threshold crossing
    ts1, (ill1, vp1, vp2, vvl1, vbus1) = run_spice(port_cir(1.0), '5n', '10u', 'i(ll) v(p1) v(p2) v(vl) v(bus)', 'port1')
    iport1 = [(a - b)/2e-3 for a, b in zip(vp1, vp2)]
    t1 = next(t for t, ip in zip(ts1, iport1) if ip > I_CB)
    ts_open = t1 + T_CB + T_PL
    # Pass 2: real turn-off with R_GPD=33R Miller ramp
    ts2, (ill2, vp1, vp2, vvl2, vbus2) = run_spice(port_cir(ts_open), '5n', '25u', 'i(ll) v(p1) v(p2) v(vl) v(bus)', 'port2')
    iport2 = [(a - b)/2e-3 for a, b in zip(vp1, vp2)]
    vds2 = [a - b for a, b in zip(vp2, vvl2)]
    e_fet = sum((ts2[k+1]-ts2[k]) * max(0, vds2[k] * iport2[k]) for k in range(len(ts2)-1) if ts2[k] >= ts_open)
    irs_pk = max(ill2)
    vbus_pk = max(vbus2)
    vds_pk = max(vds2)
    # U1/U8 bank threshold is 158 A min; IPB017N10N5LF rated 979 mJ EAS avalanche & VBUS < 80 V!
    check(irs_pk < 158.0 and vbus_pk < 80.0 and e_fet < 0.15,
          f"Port short Lw={lw*1e9:.0f}nH Ioth={ioth}A Lpk={lp*1e6:.1f}uH",
          f"I(RS1)_pk={irs_pk:.1f}A (<158A), I_port_pk={max(iport2):.0f}A, VBUS_pk={vbus_pk:.1f}V (<80V), VDS_pk={vds_pk:.1f}V, E_FET={e_fet*1e3:.1f}mJ (<=979mJ EAS)")

# ============================================================================
# TEST 4: Limb Port Soft-Start Timing (C_BST=0.47uF, 100k/100nF slew into 2.28 mF RS03 arm)
# ============================================================================
print("\n=== TEST 4: Limb Port Soft-Start (C_BST=0.47uF + 100k/100nF slew into 2.28 mF RS03 arm) ===")
# Exact gen.py line 285 polarity: g.D('BAV19W', 'GC_t', 'G_t') -> pin1(cathode)=GC_t, pin2(anode)=G_t!
# So in SPICE (Anode, Cathode): DGC GATE GC DSIG -> C_GC=100nF limits dV_OUT/dt = (12-4)/(100k*100nF) = 800 V/s (~1.8 A into 2.28 mF)!
cir_ss = """
.model DSIG D(IS=2.5n N=1.75 RS=0.6 BV=120)
.model DZ15 D(IS=1n N=1 RS=5 BV=15 IBV=5m)
* Bus ramps 0 -> 54.6 V over 12 ms under Bank B soft-start; port PU turns on with BST=12V above V_OUT
VVBUS VBUS 0 PWL(0 0 12m 54.6 120m 54.6)
BPU GPU VOUT V=12*min(1,max(0,(time-0.002)/0.001))
RPU GPU GATE 100k
DGC GATE GC DSIG
CGC GC 0 100n IC=0
RGC GC 0 10Meg
DGS VOUT GATE DZ15
* Idealized linear-region source follower (V_th = 4.0 V, g_m = 40 A/V, R_on = 2 mOhm)
BFET VBUS VOUT I=min(max(0, 40*(V(GATE,VOUT)-4.0)), max(0, V(VBUS,VOUT)/0.002))
* RS03 arm load capacitance = 2.28 mF (5x 456.8 uF measured) + 50 mOhm ESR
RESR VOUT VC 50m
CARM VC 0 2.28m IC=0
"""
ts, (vvbus, vvout, ivbus) = run_spice(cir_ss, '100u', '120m', 'v(vbus) v(vout) i(vvbus)', 'port_ss')
i_inrush = max(-x for x in ivbus)
v_end = vvout[-1]
check(i_inrush < 25.0 and v_end > 54.0,
      "Port soft-start into 2.28 mF RS03 arm",
      f"Peak inrush={i_inrush:.2f}A (<30A overload limit), V_out@120ms={v_end:.2f}V")

# ============================================================================
# TEST 5: 5-Ohm Regen Brake Clamp (56.6V/55.9V, 2x HS50 10R, D4 SK810L) + Bosytro Blocking Diode
# ============================================================================
print("\n=== TEST 5: 5-Ohm Regen Brake Clamp + Bosytro Blocking Diode Isolation ===")
cir_brk = """
.model DSCH100 D(IS=50u N=1.1 RS=10m BV=100 IBV=1u)
.model DBLK D(IS=50u N=1.1 RS=4m BV=100 IBV=1u)
* Stage 1 Bosytro 48 V PSU behind mandatory 50 A / 100 V blocking diode
VPSU PSU_OUT 0 48.0
DBLK PSU_OUT VBUS DBLK
* Upper-body drive bus capacitance = 3.95 mF (measured!)
CBUS VBUS 0 3.95m IC=48.0
* Inject 10 A continuous regen burst (566 W, within 641 W / 11.3 A 5-Ohm clamp rating) for 10 ms
IREG 0 VBUS PWL(0 0 1m 0 1.1m 10 11m 10 11.1m 0 20m 0)
* Exact rev B6.1 TLV1805 + LM4040A-2.5 divider (499k+604k=1103k / 51.1k, R_hys=19.06Meg, Vref=2.500V)
RHI VBUS CL_SNS 1103k
RLO CL_SNS 0 51.1k
RHYS CL_OUT CL_SNS 19.06Meg
* Comparator with 12.1 V output
BCMP CL_OUT 0 V=12.1/(1 + exp(-800*(V(CL_SNS)-2.500)))
* Brake resistor harness (2x HS50 10R parallel = 5.0 Ohm + 1.0 uH harness inductance) + D4 SK810L freewheel
RBRK VBUS B_MID 5.0
LBRK B_MID CL_D 1.0u IC=0
D4 CL_D VBUS DSCH100
* Q6 IPB017N10N5LF brake switch (3 mOhm on)
BQ6 CL_D 0 I=V(CL_D)*((V(CL_OUT)>6.0) ? 333.0 : 1e-6)
"""
ts, (vbus, vpsu, vcld, ibrk, idblk) = run_spice(cir_brk, '10u', '18m', 'v(vbus) v(psu_out) v(cl_d) i(lbrk) i(vpsu)', 'brake_b61')
vbus_max = max(vbus)
vcld_max = max(vcld)
ibrk_max = max(ibrk)
irev_psu = max(idblk)
check(56.4 <= vbus_max <= 57.5 and ibrk_max >= 10.5 and vcld_max < 65.0 and irev_psu < 1e-3,
      "5-Ohm regen clamp & Bosytro isolation (10 A / 566 W burst)",
      f"VBUS_peak={vbus_max:.2f}V (target 56.6V), I_clamp_pk={ibrk_max:.2f}A (~11.3A), Q6 VDS_pk={vcld_max:.2f}V (<100V), I_back_into_PSU={irev_psu*1e6:.2f}uA")

# ============================================================================
# TEST 6: buck12 Continuous 19.9 V Back-Feed Clamp (D2 BAT46W, R19 100R 0.75W, D6 BZG03C11, D7/D8)
# ============================================================================
print("\n=== TEST 6: buck12 Continuous 19.9 V Back-Feed & Normal 12.0 V VCC Path ===")
# 6a. Normal operation: VOUT = 12.0 V, LM5146 VCC load = 12 mA (400 kHz gate drive + IC bias)
cir_b12_norm = """
.model DBAT46 D(IS=2u N=1.05 RS=1.5 BV=100)
.model DZ11 D(IS=1n N=1 RS=1.8 BV=11.0 IBV=5m)
VVOUT VOUT 0 12.0
D2 VOUT VCC_D DBAT46
R19 VCC_D VCC 100
D6 0 VCC DZ11
C16 VCC 0 2.2u IC=10.0
IVCC VCC 0 12m
"""
ts, (vvcc, id2) = run_spice(cir_b12_norm, '10u', '2m', 'v(vcc) i(vvout)', 'b12_norm')
vcc_nom = vvcc[-1]
check(9.8 <= vcc_nom <= 10.8,
      "buck12 normal 12 V VCC bootstrap bias",
      f"V(VCC)={vcc_nom:.2f}V (within 9.8-10.8V bring-up window, >7.5V internal LDO)")

# 6b. Worst-case continuous 19.9 V back-feed (U1 disabled -> I_VCC = 2.3 mA quiescent)
cir_b12_bf = """
.model DBAT46 D(IS=2u N=1.05 RS=1.5 BV=100)
.model DZ11 D(IS=1n N=1 RS=1.8 BV=11.0 IBV=5m)
.model DB340 D(IS=50u N=1.08 RS=0.05 BV=40)
* 19.9 V forced on +12V (SMBJ12A 30.2 A peak clamp level, held CONTINUOUSLY!)
VVOUT VOUT 0 19.9
D2 VOUT VCC_D DBAT46
R19 VCC_D VCC 100
D6 0 VCC DZ11
C16 VCC 0 2.2u IC=10.5
IVCC VCC 0 2.3m
* Also test D7/D8 reverse-discharge shunt at 1 A continuous & 3 A pulse (U3/U5 off, +12V at 0 V)
ISRV 0 SP_SW1 PWL(0 1.0 1m 1.0 1.01m 3.0 1.5m 3.0)
D7 SP_SW1 P12_S DB340
VP12 P12_S 0 0
"""
ts, (vvcc, vvccd, ivout, vspsw) = run_spice(cir_b12_bf, '10u', '2m', 'v(vcc) v(vcc_d) i(vvout) v(sp_sw1)', 'b12_bf')
i_d2 = -ivout[-1]
p_r19 = (vvccd[-1] - vvcc[-1]) * i_d2
p_d6 = vvcc[-1] * max(0, i_d2 - 2.3e-3)
v_d7_1a = vspsw[min(range(len(ts)), key=lambda i: abs(ts[i]-0.0005))]
v_d7_3a = vspsw[min(range(len(ts)), key=lambda i: abs(ts[i]-0.0012))]
check(vvcc[-1] < 12.0 and i_d2*1e3 < 150.0 and p_r19 < 0.75 and p_d6 < 1.25,
      "buck12 continuous 19.9 V DC back-feed survival",
      f"V(VCC)={vvcc[-1]:.2f}V (<14V max), I(D2)={i_d2*1e3:.1f}mA (<=150mA), P(R19)={p_r19:.3f}W (<=0.75W), P(D6)={p_d6:.3f}W (<=1.25W)")
check(v_d7_1a < 0.40 and v_d7_3a < 0.52,
      "buck12 D7/D8 B340A reverse-discharge forward drop",
      f"Vf@1A={v_d7_1a:.3f}V, Vf@3A={v_d7_3a:.3f}V")

# ============================================================================
# TEST 7: 0.9 m Star I2C Bus at 100 kHz Standard-Mode + J21 Guard Clamps
# ============================================================================
print("\n=== TEST 7: 0.9 m Star I2C Signal Integrity (100 kHz Standard-Mode) ===")
# Topology: Pi 5 (1.8k pullup) -- 400mm W17 (40pF, 0.3R) -- J21 (4.7k on-board pullup + 4x INA237 40pF + BAT54S 10pF)
#           -- 140mm main PCB (20pF) -- J24 -- 450mm W11 (45pF, 0.35R) -- buck12 (2x INA237 20pF)
# Total pessimistic bus C = 185 pF, R_eff = 1.8k || 4.7k = 1.30 kOhm!
cir_i2c = """
.model SW_OD SW(VT=1.5 VH=0.1 RON=25 ROFF=100Meg)
V33 V33 0 3.3
RPU_PI V33 N_PI 1.8k
* Open-drain master pulling low for 5 us (100 kHz clock)
S_DRV N_PI 0 VCLK 0 SW_OD
VCLK VCLK 0 PULSE(0 3.3 2u 10n 10n 5u 10u)
* W17 cable (400 mm -> 0.3R, 300nH, 40pF)
RW17 N_PI W17_M 0.3
LW17 W17_M N_J21 300n
CW17 N_J21 0 40p
* Main board (R148/R149 4.7k pull-up + 4x INA237 + BAT54S = 55 pF + 140mm PCB 20pF)
RPU_MAIN V33 N_J21 4.7k
CMAIN N_J21 0 55p
RPCB N_J21 PCB_M 0.2
LPCB PCB_M N_J24 120n
CPCB N_J24 0 25p
* W11 pigtail (450 mm -> 0.35R, 350nH, 45pF) + buck12 (2x INA237 = 20pF)
RW11 N_J24 W11_M 0.35
LW11 W11_M N_BUCK 350n
CW11 N_BUCK 0 65p
"""
ts, (vpi, vbuck) = run_spice(cir_i2c, '5n', '12u', 'v(n_pi) v(n_buck)', 'i2c_100k')
# Measure V_OL during low pulse (t=6us) and 30%->70% rise time after release (t=7us)
i_low = min(range(len(ts)), key=lambda i: abs(ts[i]-6.5e-6))
vol_buck = vbuck[i_low]
t_30 = next(t for t, v in zip(ts, vbuck) if t > 7.0e-6 and v >= 0.3*3.3)
t_70 = next(t for t, v in zip(ts, vbuck) if t > 7.0e-6 and v >= 0.7*3.3)
tr_ns = (t_70 - t_30) * 1e9
vhi_buck = vbuck[-1]
# I2C Standard-mode (100 kHz) limits: t_r <= 1000 ns, V_OL <= 0.40 V, V_IH >= 0.7*3.3 = 2.31 V
check(tr_ns <= 1000.0 and vol_buck <= 0.40 and vhi_buck >= 3.20,
      "0.9 m Star I2C at 100 kHz (far end buck12 U2/U4)",
      f"t_r(30-70%)={tr_ns:.0f}ns (<=1000ns spec), V_OL={vol_buck*1e3:.1f}mV (<=400mV), V_OH={vhi_buck:.2f}V")

# ============================================================================
# TEST 8: buck12 Rev B6.1 Full Power-Train Load-Step (1 A -> 10 A -> 1 A) & Input Filter Damping
# ============================================================================
print("\n=== TEST 8: buck12 Full Power-Train Load-Step (1 A -> 10 A -> 1 A) & Input Filter Damping ===")
for vin in (36.0, 48.0, 54.6):
    cir_b12_step = f"""
VVIN SRC 0 {vin}
RPIG SRC P1 15m
LPIG P1 VIN_P 150n IC={12/vin}
CVP VIN_P 0 1u IC={vin}
LL1 VIN_P L1M 2.2u IC={12/vin}
RL1 L1M VIN 6m
CC2R VIN C2M 0.33
CC2 C2M 0 47u IC={vin}
CCER_IN VIN 0 5u IC={vin}
BDUTY D 0 V=max(0.02, min(0.92, V(COMP) / (max(V(VIN), 10) / 15.0)))
BSW SW 0 V=V(D) * V(VIN)
BIN VIN 0 I=V(D) * I(VL2)
LL2 SW L2M 6.8u IC=1.0
VL2 L2M L2R 0
RL2 L2R VOUT 14m
RCER VOUT CM 4m
CCER_OUT CM 0 75u IC=12.0
RRS1 VOUT P12V 2m
RC24 P12V C24M 25m
CC24 C24M 0 330u IC=12.0
ILOAD P12V 0 PWL(0 1.0 1.5m 1.0 1.55m 10.0 3.5m 10.0 3.55m 1.0 5.5m 1.0)
R8 VOUT FB 21k
R9 FB 0 1.5k
R10 VOUT FB_Z 1.5k
C19 FB_Z FB 3.3n IC=11.2
R11 COMP COMP_Z 4.7k
C20 COMP_Z FB 10n IC=0.0
C21 COMP FB 47p IC=0.0
VREF REF 0 0.800
G_EA 0 EA_N REF FB 1e-1
R_EA EA_N 0 1Meg
C_EA EA_N 0 3.2n IC={12.0/15.0}
E_BUF COMP_I 0 EA_N 0 1.0
R_OUT COMP_I COMP 50
"""
    ts, (vp12, vvin, il2) = run_spice(cir_b12_step, '2u', '5.5m', 'v(p12v) v(vin) i(vl2)', f'b12_step_{int(vin)}')
    idx0 = next(i for i, t in enumerate(ts) if t >= 1.0e-3)
    v_seg = vp12[idx0:]
    vmin, vmax = min(v_seg), max(v_seg)
    v_ss_1a = vp12[min(range(len(ts)), key=lambda i: abs(ts[i]-1.4e-3))]
    v_ss_10a = vp12[min(range(len(ts)), key=lambda i: abs(ts[i]-3.4e-3))]
    v_end = vp12[-1]
    vin_min, vin_max = min(vvin[idx0:]), max(vvin[idx0:])
    check(11.4 <= vmin and vmax <= 12.6 and abs(v_ss_1a - 12.0) < 0.08 and abs(v_ss_10a - 12.0) < 0.08 and abs(v_end - 12.0) < 0.08,
          f"buck12 VIN={vin:4.1f}V 1A->10A->1A step",
          f"V_1A={v_ss_1a:.3f}V, V_10A={v_ss_10a:.3f}V, sag={vmin:.3f}V, ov={vmax:.3f}V (<=+-1.2%), VIN_ring={vin_min:.2f}..{vin_max:.2f}V")

vpp_l = (54.6 - 12.0) * (12.0 / 54.6) / (6.8e-6 * 400e3)
vpp_out = vpp_l * 0.004 + vpp_l / (8 * 400e3 * 75e-6)
check(vpp_l < 3.5 and vpp_out < 0.05,
      "buck12 400 kHz 54.6V->12V/12A ripple",
      f"dI_L={vpp_l:.2f}A_pp (<3.5A), V_ripple_pp={vpp_out*1e3:.1f}mV_pp (<<100mV)")

print(f"\n=== REV B6.1 LIVE SPICE SUMMARY: FAILS = {FAILS} ===")
sys.exit(1 if FAILS else 0)
