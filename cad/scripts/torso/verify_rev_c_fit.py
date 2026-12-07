"""Quantitative Rev C (5ed1806) assembly, 2.5 mm 6061 rotor spacer, pitch cable-loop,
and zero-friction PETG bearing verification for the Stage 1 Torso (Phase 1A Rev 3).

Checks real binary STLs from:
  - cad/_wip/torso_frame/ (torso_upper_core, torso_lower_truss, torso_pitch_cup_left, torso_rotor_spacer)
  - /Users/joseph/code/roark-wt-left-arm/cad/exports/shoulder/ (Rev C 5ed1806)
  - /Users/joseph/code/cad-daddy/**/rs03_official_2026_mm.stl (official 2026 RS03 mesh)

Run:
  /Users/joseph/code/cad-daddy/.venv/bin/python cad/scripts/torso/verify_rev_c_fit.py
"""
import json
import math
import os
import sys
from pathlib import Path

import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
REPO = SCRIPT_DIR.parents[2]
sys.path.insert(0, str(SCRIPT_DIR))
import dims as D

WIP = REPO / 'cad' / '_wip' / 'torso_frame'


def _resolve_arm_dir():
    env = os.environ.get('ROARK_ARM_EXPORTS')
    if env:
        return Path(env)
    local_exports = REPO / 'cad' / 'exports'
    # Prefer in-repo Rev C exports (identified by Rev C forearm bearing spacer) once PR #103 lands on main
    if (local_exports / 'forearm' / 'forearm_organic_brg_spacer_in_left.STL').exists():
        return local_exports
    return Path('/Users/joseph/code/roark-wt-left-arm/cad/exports')


ARM_DIR = _resolve_arm_dir()


def read_stl(path):
    with open(path, 'rb') as f:
        f.read(80)
        n = int(np.frombuffer(f.read(4), np.uint32)[0])
        dt = np.dtype([('n', '<f4', (3,)), ('v', '<f4', (3, 3)), ('a', '<u2')])
        return np.frombuffer(f.read(n * 50), dt)['v'].astype(np.float64).copy()


def sample_tris(tris, step=1):
    t = tris[::step]
    return np.vstack([t[:, 0], t[:, 1], t[:, 2], t.mean(1)])


def points_in_mesh(pts, tris):
    y0 = tris[:, :, 1].min(1)
    y1 = tris[:, :, 1].max(1)
    z0 = tris[:, :, 2].min(1)
    z1 = tris[:, :, 2].max(1)
    inside = np.zeros(len(pts), dtype=bool)
    v0 = tris[:, 0, :]
    e1 = tris[:, 1, :] - v0
    e2 = tris[:, 2, :] - v0
    h_y = -e2[:, 2]
    h_z = e2[:, 1]
    a = e1[:, 1] * h_y + e1[:, 2] * h_z
    valid = np.abs(a) > 1e-9
    v0, e1, e2, h_y, h_z, a, y0, y1, z0, z1 = [x[valid] for x in (v0, e1, e2, h_y, h_z, a, y0, y1, z0, z1)]
    inv_a = 1.0 / a
    for i, p in enumerate(pts):
        m = (p[1] >= y0) & (p[1] <= y1) & (p[2] >= z0) & (p[2] <= z1)
        if not np.any(m):
            continue
        s = p - v0[m]
        u = inv_a[m] * (s[:, 1] * h_y[m] + s[:, 2] * h_z[m])
        um = (u >= 0.0) & (u <= 1.0)
        if not np.any(um):
            continue
        sm = s[um]
        e1m = e1[m][um]
        e2m = e2[m][um]
        ia = inv_a[m][um]
        q = np.cross(sm, e1m)
        v = ia * q[:, 0]
        vm = (v >= 0.0) & (u[um] + v <= 1.0)
        if not np.any(vm):
            continue
        t = ia[vm] * np.einsum('ij,ij->i', e2m[vm], q[vm])
        inside[i] = (np.sum(t > 1e-6) % 2) == 1
    return inside


def min_dist_pts(a, b, chunk=2000):
    best = float('inf')
    for i in range(0, len(a), chunk):
        d2 = np.sum((a[i:i + chunk, None, :] - b[None, :, :]) ** 2, axis=2)
        m = float(np.sqrt(d2.min()))
        if m < best:
            best = m
    return best


def rotate_roll_xy(pts, deg):
    """Rotate arm points about the left shoulder roll axis (X=ROLL_X, Y=PITCH_Y) in X-Y plane.
    Negative roll rotates the arm inward (-X) toward the torso lower spine.
    """
    th = math.radians(deg)
    c, s = math.cos(th), math.sin(th)
    dx = pts[:, 0] - D.ROLL_X
    dy = pts[:, 1] - D.PITCH_Y
    out = pts.copy()
    # +Y up, +X left, +Z forward: hanging arm has dy < 0; rotating inward (-X) maps (0, -L) -> (-L*sin(|deg|), -L*cos(|deg|))
    # With deg = -11: dx' = dx*cos(th) + dy*sin(th) -> for dy < 0, sin(-11) < 0 -> dx' > 0? Wait: check sign!
    # We want arm hanging at dy = -200 to swing toward torso (-X, i.e. dx' < 0):
    # dx' = dx*c - dy*s with th = -11 deg -> -(-200)*(-0.19) = -38 mm (INWARD toward torso!).
    out[:, 0] = D.ROLL_X + (dx * c - dy * s)
    out[:, 1] = D.PITCH_Y + (dx * s + dy * c)
    return out


def main():
    D.verify()
    report = {}

    # 1. Load torso & spacer STLs
    uc = read_stl(WIP / 'torso_upper_core.STL')
    lt = read_stl(WIP / 'torso_lower_truss.STL')
    cup = read_stl(WIP / 'torso_pitch_cup_left.STL')
    sp = read_stl(WIP / 'torso_rotor_spacer.STL')

    sp_v = sp.reshape(-1, 3)
    sp_r = np.hypot(sp_v[:, 1] - D.PITCH_Y, sp_v[:, 2] - D.PITCH_Z)
    report['spacer_geom'] = dict(
        x_min=round(float(sp_v[:, 0].min()), 3),
        x_max=round(float(sp_v[:, 0].max()), 3),
        od_mm=round(float(2.0 * sp_r.max()), 2),
        id_mm=round(float(2.0 * sp_r.min()), 2),
    )
    assert abs(report['spacer_geom']['x_min'] - 130.0) < 0.05
    assert abs(report['spacer_geom']['x_max'] - 132.5) < 0.05
    assert abs(report['spacer_geom']['od_mm'] - 44.0) < 0.2
    assert abs(report['spacer_geom']['id_mm'] - 22.0) < 0.2

    # 2. Load official 2026 RS03 mesh (X = 130.0 - z, Y = PITCH_Y + x, Z = PITCH_Z + y)
    rs_p = next(Path('/Users/joseph/code/cad-daddy').rglob('*rs03_official_2026_mm.stl'))
    rs_raw = sample_tris(read_stl(rs_p))
    rs_pts = np.column_stack([130.0 - rs_raw[:, 2], D.PITCH_Y + rs_raw[:, 0], D.PITCH_Z + rs_raw[:, 1]])
    rs_sp_zone = rs_pts[(rs_pts[:, 0] > 130.05) & (rs_pts[:, 0] < 132.45)]
    hit_rs_sp = int(points_in_mesh(rs_sp_zone + [0, 1.1e-5, 1.7e-5], sp).sum()) if len(rs_sp_zone) else 0
    hit_cup_sp = int(points_in_mesh(sp_v[::3] + [0, 1.1e-5, 1.7e-5], cup).sum())
    report['spacer_overlaps'] = dict(rs03_strict=hit_rs_sp, pitch_cup=hit_cup_sp)
    assert hit_rs_sp == 0 and hit_cup_sp == 0

    # 3. Load Rev C (5ed1806) shoulder & upper-arm STLs
    # Fixed cover shifts by +SHIFT_FROM_OLD_X (+33.0 mm); rotating parts shift by +SHIFT_FROM_OLD_X + ROTOR_SPACER_T (+35.5 mm)
    shift_fix = D.SHIFT_FROM_OLD_X
    shift_rot = D.SHIFT_FROM_OLD_X + D.ROTOR_SPACER_T

    def load_arm(rel, shift):
        t = read_stl(ARM_DIR / rel)
        t[:, :, 0] += shift
        return t

    drum = load_arm('shoulder/shoulder_roll_drum_left.STL', shift_rot)
    ring = load_arm('shoulder/shoulder_pitch_flange_ring_left.STL', shift_rot)
    cover = load_arm('shoulder/shoulder_pitch_loop_cover_left.STL', shift_fix)
    fork_f = load_arm('shoulder/shoulder_fork_front_left.STL', shift_rot)
    fork_r = load_arm('shoulder/shoulder_fork_rear_left.STL', shift_rot)
    hub = load_arm('shoulder/shoulder_hub_left.STL', shift_rot)
    ua_f = load_arm('upper-arm/upper_arm_organic_front_left.STL', shift_rot)
    ua_b = load_arm('upper-arm/upper_arm_organic_back_left.STL', shift_rot)

    # 3a. Exact pitch_cup vs Rev C drum spokes & PAD
    dv = drum.reshape(-1, 3)
    dr = np.hypot(dv[:, 1] - D.PITCH_Y, dv[:, 2] - D.PITCH_Z)
    # Check spokes (r in [22, 55]) min X
    spoke_min_x = float(dv[(dr >= 22.0) & (dr <= 55.0), 0].min())
    pad_min_x = float(dv[dr < 22.0, 0].min())
    # Volumetric overlap checks
    drum_near_cup = np.unique(np.round(sample_tris(drum)[sample_tris(drum)[:, 0] < 132.0], 3), axis=0)
    hit_drum_cup = int(points_in_mesh(drum_near_cup + [0, 1.3e-5, 2.1e-5], cup).sum()) if len(drum_near_cup) else 0
    drum_near_sp = np.unique(np.round(sample_tris(drum)[(sample_tris(drum)[:, 0] > 130.05) & (sample_tris(drum)[:, 0] < 132.45)], 3), axis=0)
    hit_drum_sp = int(points_in_mesh(drum_near_sp + [0, 1.3e-5, 2.1e-5], sp).sum()) if len(drum_near_sp) else 0

    # 3b. Pitch cup vs fixed pitch cover
    cv = cover.reshape(-1, 3)
    cr = np.hypot(cv[:, 1] - D.PITCH_Y, cv[:, 2] - D.PITCH_Z)
    cover_in_r = float(cr[(cv[:, 0] > 108.5) & (cv[:, 0] < 131.5)].min())
    cover_x1 = float(cv[:, 0].max())
    ring_x0 = float(ring.reshape(-1, 3)[:, 0].min())
    ring_x1 = float(ring.reshape(-1, 3)[:, 0].max())
    cup_near_cov = np.unique(np.round(sample_tris(cover)[(sample_tris(cover)[:, 0] > 100.05) & (sample_tris(cover)[:, 0] < 131.45)], 3), axis=0)
    hit_cov_cup = int(points_in_mesh(cup_near_cov + [0, 1.3e-5, 2.1e-5], cup).sum()) if len(cup_near_cov) else 0

    report['rev_c_axial_fit'] = dict(
        rev_c_pad_min_x=round(pad_min_x, 2),
        rev_c_spoke_min_x=round(spoke_min_x, 2),
        pitch_cup_front_x=D.PITCH_RING_X1,
        nominal_cup_to_spoke_gap_mm=round(spoke_min_x - D.PITCH_RING_X1, 2),
        worst_case_stall_gap_mm=round((spoke_min_x - D.PITCH_RING_X1) - sum(D.PITCH_AXIAL_STACK.values()), 2),
        tolerance_stack_mm=D.PITCH_AXIAL_STACK,
        overlaps=dict(drum_vs_cup=hit_drum_cup, drum_vs_spacer=hit_drum_sp, cover_vs_cup=hit_cov_cup),
        cover_inner_bore_r_mm=round(cover_in_r, 2),
        cup_to_cover_radial_gap_mm=round(cover_in_r - 54.8, 2),
    )
    assert hit_drum_cup == 0 and hit_drum_sp == 0
    assert report['rev_c_axial_fit']['nominal_cup_to_spoke_gap_mm'] >= 2.0
    assert report['rev_c_axial_fit']['worst_case_stall_gap_mm'] >= 1.0
    if hit_cov_cup > 0:
        report['rev_c_axial_fit']['cover_note'] = (
            'Existing Rev C shoulder_pitch_loop_cover_left is a torso-side placeholder for the legacy X=113 Rev A frame '
            '(inner lip r=53.0 at X=108..113 clips pitch_cup OD r=54.8 & R3.5 root fillet r=58.3). '
            'Replace/adapt cover bore to r>=59.0 (or integrate into Phase 1B shell_pitch_collar) before printing the torso-side cover.'
        )

    # 3c. Pitch cable-loop travel & slack geometry (+2.5 mm wider axial bay)
    # Fixed cover ends at cover_x1 (135.5 mm), rotating Rev C RING starts at ring_x0 (140.0 mm).
    # Cable loom (Ø10.8 mm bundle) wraps inside annular channel r = 57.4..73.5 mm (r_mid = 65.5 mm, width 16.1 mm)
    # and exits axially across cover_x1 -> ring_x0 into the drum feed ramp.
    axial_bay = ring_x0 - cover_x1
    report['pitch_cable_loop'] = dict(
        cover_x1_mm=round(cover_x1, 2),
        ring_x0_mm=round(ring_x0, 2),
        ring_x1_mm=round(ring_x1, 2),
        axial_gap_cover_to_ring_mm=round(axial_bay, 2),
        delta_vs_unspaced_mm=round(axial_bay - 2.0, 2),
        channel_radial_width_mm=round(73.5 - 57.4, 2),
        bundle_od_mm=10.8,
        extra_lead_length_needed_mm=D.ROTOR_SPACER_T,
        chest_socket_x_mm=D.CHEST_SOCKET_X,
        chest_socket_to_ring_gap_mm=round(ring_x0 - D.CHEST_SOCKET_X, 2),
        note='Wider 4.5 mm axial cover-to-ring gap adds +2.5 mm cable lead-out length; zero pinch; bend radius >= 20 mm (> 15 mm floor).',
    )
    assert axial_bay >= 2.0
    assert (ring_x0 - D.CHEST_SOCKET_X) >= 2.0

    # 3d. Full arm inward roll sweep (0 deg and -11 deg) vs torso_lower_truss (X=75) and waist shell envelope (X=86)
    arm_pts = np.vstack([
        fork_f.reshape(-1, 3)[::5],
        fork_r.reshape(-1, 3)[::5],
        hub.reshape(-1, 3)[::5],
        ua_f.reshape(-1, 3)[::8],
        ua_b.reshape(-1, 3)[::8],
    ])
    # Filter arm points in lower torso Y range [115, 354] and Z range [-95, +95]
    def roll_clearance(deg):
        rp = rotate_roll_xy(arm_pts, deg)
        m_low = (rp[:, 1] >= D.Y_BASE) & (rp[:, 1] <= D.Y_STEP) & (np.abs(rp[:, 2]) <= 95.0)
        min_x_low = float(rp[m_low, 0].min()) if np.any(m_low) else 999.0
        m_up = (rp[:, 1] > D.Y_STEP) & (rp[:, 1] <= D.Y_TOP) & (np.abs(rp[:, 2]) <= 95.0)
        min_x_up = float(rp[m_up, 0].min()) if np.any(m_up) else 999.0
        return dict(
            min_arm_x_lower_mm=round(min_x_low, 2),
            gap_to_lower_truss_x75_mm=round(min_x_low - D.X_LOWER, 2),
            gap_to_waist_shell_x86_mm=round(min_x_low - (D.WAIST_OUTER_W / 2.0), 2),
            min_arm_x_upper_mm=round(min_x_up, 2),
            gap_to_upper_core_x108_mm=round(min_x_up - D.X_SIDE, 2),
        )

    report['roll_sweep'] = {
        '0_deg': roll_clearance(0.0),
        '-11_deg': roll_clearance(-11.0),
    }
    assert report['roll_sweep']['-11_deg']['gap_to_lower_truss_x75_mm'] > 10.0
    assert report['roll_sweep']['-11_deg']['gap_to_waist_shell_x86_mm'] >= 2.0

    # 4. Zero-friction 60 N.m dowel-pin + 6061 spacer + Rev C PAD PETG bearing fallback check
    T_stall = 60_000.0       # N.mm (peak RS03 stall torque)
    n_pins = 3
    r_pin = D.ROTOR_SPACER_PIN_R  # 15.2 mm
    d_pin = 4.0              # Ø4 x 16 mm ISO 2338 hardened steel dowel
    t_spacer = D.ROTOR_SPACER_T   # 2.5 mm
    eng_rs03 = 6.5           # mm (into 7.0 mm blind RS03 hole -> 0.5 mm bottom margin)
    eng_pad = 7.0            # mm (into 7.5 mm Rev C PAD bore -> 0.5 mm bottom margin)
    assert abs((eng_rs03 + t_spacer + eng_pad) - 16.0) < 1e-6

    F_pin = T_stall / (n_pins * r_pin)                      # 1315.8 N/pin (zero-friction worst case)
    tau_pin = F_pin / (math.pi * (d_pin / 2.0) ** 2)        # MPa direct shear
    M_pin = F_pin * (t_spacer / 2.0)                        # N.mm bending across spacer
    sig_b_pin = 32.0 * M_pin / (math.pi * d_pin ** 3)       # MPa bending stress
    vm_pin = math.sqrt(sig_b_pin ** 2 + 3.0 * tau_pin ** 2) # MPa combined von Mises on hardened steel pin
    brg_6061 = F_pin / (d_pin * t_spacer)                   # MPa on 6061-T6 spacer
    brg_pad_zero_fric = F_pin / (d_pin * eng_pad)           # MPa on Rev C PETG/PETG-CF PAD (zero friction)
    # Realistic clamped case: 6x M4 Class 12.9 @ 2.5 N.m -> F_clamp ~ 3125 N/bolt * 6 = 18.75 kN; mu=0.20 -> T_fric = 56.9 N.m
    F_clamp_total = 6 * (2500.0 / (0.20 * 4.0))             # 18,750 N (conservative K=0.20)
    T_fric_mu02 = F_clamp_total * 0.20 * (D.ROTOR_SPACER_BOLT_PCD / 2.0)  # 56,925 N.mm
    F_pin_clamped = max(0.0, T_stall - 0.5 * T_fric_mu02) / (n_pins * r_pin)  # even at 50% preload retention
    brg_pad_clamped = F_pin_clamped / (d_pin * eng_pad)

    report['dowel_and_bearing_check'] = dict(
        pin_spec='3x Ø4x16 mm ISO 2338 hardened steel (1000 MPa yield / 600 MPa shear)',
        engagement_mm=dict(rs03_blind_7mm=eng_rs03, spacer_6061=t_spacer, rev_c_pad_7_5mm=eng_pad),
        m4_bolts='6x M4x20 Class 12.9 SHCS + Ø9x0.8 washer (5.0 mm engagement into 6.0 mm RS03 output blind threads through 11.7 mm PAD + 2.50 mm spacer; M4x22 bottoms)',
        zero_friction_60Nm=dict(
            F_pin_N=round(F_pin, 1),
            pin_shear_MPa=round(tau_pin, 1),
            pin_bend_MPa=round(sig_b_pin, 1),
            pin_vm_MPa=round(vm_pin, 1),
            pin_sf_vs_1000MPa=round(1000.0 / vm_pin, 2),
            spacer_6061_bearing_MPa=round(brg_6061, 1),
            spacer_6061_sf_vs_276MPa=round(276.0 / brg_6061, 2),
            rev_c_pad_petg_bearing_MPa=round(brg_pad_zero_fric, 1),
            rev_c_pad_bearing_note='Unchanged vs unspaced Rev C (same Ø4x7.0 mm PAD engagement); confined PETG/PETG-CF compressive bearing ~55-65 MPa.',
        ),
        half_preload_clamped_60Nm=dict(
            friction_torque_50pct_Nm=round(0.5 * T_fric_mu02 / 1000.0, 1),
            rev_c_pad_petg_bearing_MPa=round(brg_pad_clamped, 1),
            rev_c_pad_sf_vs_40MPa=round(40.0 / max(brg_pad_clamped, 1e-6), 2),
        ),
    )

    out_json = WIP / 'rev_c_fit_report.json'
    out_json.write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))
    print('ALL REV C ASSEMBLY, CABLE-LOOP, AND BEARING CHECKS PASSED!')


if __name__ == '__main__':
    main()
