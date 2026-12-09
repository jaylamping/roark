"""bode_buck.py: small-signal Bode stability check for buck12 rev B6.1 (LM5146 in FPWM / SYNCIN=VCC).
Verifies crossover frequency, phase margin (>=45 deg), gain margin (>=10 dB), and unconditional
stability across ceramic DC-bias derating, bulk hybrid ESR spread, and load current 0.1..12 A."""
import cmath, math, sys

K_FF = 10.0          # LM5146 line feed-forward: V_RAMP = VIN / 10 -> G_mod = 10 (VIN-independent)
F_SW = 400e3         # 400 kHz switching frequency (RT = 24.9k)
L = 6.8e-6           # XAL1010-682MED
R_L = 8.9e-3         # inductor DCR
R_DS = 5.5e-3        # effective FET Rds(on)
R_S = 2.0e-3         # RS1 2 mOhm Kelvin shunt between 5x22uF and 330uF bulk
C_BULK = 330e-6      # EEH-ZA1E331V

# Type III compensation in gen_buck.py (R8=21k, R10=1.5k, C19=3.3nF, R11=4.7k, C20=10nF, C21=47pF)
R8, R10, C19 = 21e3, 1.5e3, 3.3e-9
R11, C20, C21 = 4.7e3, 10e-9, 47e-12

FREQS = [10 ** (2.0 + 3.5 * i / 3000) for i in range(3001)]


def check_corner(c_cer, esr_bulk, i_out):
    r_load = 12.0 / max(i_out, 1e-3)
    mags, phs = [], []
    prev = None
    for f in FREQS:
        s = 1j * 2 * math.pi * f
        z_f = 1.0 / (s * C21 + 1.0 / (R11 + 1.0 / (s * C20)))
        z_i = 1.0 / (1.0 / R8 + 1.0 / (R10 + 1.0 / (s * C19)))
        g_c = z_f / z_i
        h_delay = cmath.exp(-s * (0.5 / F_SW))
        z_cer = 2e-3 + 1.0 / (s * c_cer)
        z_bulk = R_S + esr_bulk + 1.0 / (s * C_BULK)
        z_out = 1.0 / (1.0 / z_cer + 1.0 / z_bulk + 1.0 / r_load)
        g_ps = K_FF * z_out / (s * L + R_L + R_DS + z_out)
        t = g_ps * g_c * h_delay
        mags.append(20 * math.log10(abs(t)))
        ph = math.degrees(cmath.phase(t))
        if prev is not None:
            while ph - prev > 180:
                ph -= 360
            while ph - prev < -180:
                ph += 360
        prev = ph
        phs.append(ph)
    fc, pm = None, None
    for i in range(len(FREQS) - 1):
        if mags[i] >= 0 and mags[i + 1] < 0:
            fc, pm = FREQS[i], 180.0 + phs[i]
    gm = 99.0
    for i in range(len(FREQS) - 1):
        if phs[i] >= -180 and phs[i + 1] < -180:
            gm = -mags[i]
            break
    min_pm = min(180.0 + phs[i] for i in range(len(FREQS)) if mags[i] > 0)
    return fc, pm, gm, min_pm


def main():
    worst_pm = (999.0, "")
    worst_gm = (999.0, "")
    fail = 0
    for c_cer in (45e-6, 55e-6, 80e-6, 110e-6):
        for esr_b in (15e-3, 20e-3, 35e-3):
            for i_out in (0.1, 1.0, 6.0, 12.0):
                fc, pm, gm, mpm = check_corner(c_cer, esr_b, i_out)
                tag = f"Ccer={c_cer*1e6:.0f}u ESRb={esr_b*1e3:.0f}m I={i_out:.1f}A"
                if pm < worst_pm[0]:
                    worst_pm = (pm, f"{tag} (fc={fc/1e3:.1f}kHz, PM={pm:.1f}deg, GM={gm:.1f}dB, min>0dB={mpm:.1f}deg)")
                if gm < worst_gm[0]:
                    worst_gm = (gm, f"{tag} (fc={fc/1e3:.1f}kHz, PM={pm:.1f}deg, GM={gm:.1f}dB)")
                if pm < 45.0 or gm < 10.0 or mpm < 25.0:
                    print(f"FAIL: {tag} -> fc={fc/1e3:.1f}kHz PM={pm:.1f}deg GM={gm:.1f}dB min>0dB={mpm:.1f}deg")
                    fail += 1
    print(f"buck12 FPWM Bode (48 corners, 0.1-12 A): worst PM = {worst_pm[0]:.1f} deg [{worst_pm[1]}]")
    print(f"buck12 FPWM Bode (48 corners, 0.1-12 A): worst GM = {worst_gm[0]:.1f} dB [{worst_gm[1]}]")
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
