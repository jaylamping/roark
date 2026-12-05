#!/usr/bin/env python3
"""Automated 3D geometry, clash, thin-wall, and swept-insertion audit for the left arm.

Uses cad-daddy's numpy-only sheet.py ray engine so it runs on macOS or Windows without
needing SolidWorks or trimesh. Catches the five classes of defect that escaped static checks:
  1. Solid-to-solid interpenetration across static/mated AND cross-branch STL pairs.
  2. Minimum opposing-face solid wall thickness (catches knife edges, 0.15-0.8 mm webs).
  3. Rigid-body swept insertion paths (screws + washers, plugs + bend cones).
  4. Fastener head / washer / pin envelopes against channels, counterbores, and moving parts.
  5. Passage cross-section clearance checks (cable ducts, ribbon slots, dog-leg tunnels).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools" / "cad"))
from cad_daddy import find_cad_daddy_root  # noqa: E402

CAD_DADDY = find_cad_daddy_root()
sys.path.insert(0, str(CAD_DADDY / "solidworks"))
import sheet  # noqa: E402


def transform_tris(tris: np.ndarray, M: np.ndarray | None) -> np.ndarray:
    if M is None:
        return tris
    pts = tris.reshape(-1, 3)
    out = pts @ M[:3, :3].T + M[:3, 3]
    return out.reshape(-1, 3, 3)


def bbox_of(tris: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    pts = tris.reshape(-1, 3)
    return pts.min(axis=0), pts.max(axis=0)


def aabb_overlap(
    lo_a: np.ndarray, hi_a: np.ndarray, lo_b: np.ndarray, hi_b: np.ndarray, pad: float = 0.0
) -> tuple[np.ndarray, np.ndarray] | None:
    lo = np.maximum(lo_a, lo_b) - pad
    hi = np.minimum(hi_a, hi_b) + pad
    if np.any(lo >= hi):
        return None
    return lo, hi


def check_solid_clash(
    tris_a: np.ndarray,
    tris_b: np.ndarray,
    inset: float = 0.25,
    n_samples: int = 4000,
    seed: int = 7,
) -> dict:
    """Detect real interior solid-to-solid interpenetration between two watertight STLs.

    Samples surface points of each mesh inside the AABB overlap, shifts them inward by
    `inset` mm along -normal (keeping only points strictly inside their own solid), and
    checks whether they fall strictly inside the other solid. Runs in <1 s per pair with
    zero coplanar/flush false positives.
    """
    lo_a, hi_a = bbox_of(tris_a)
    lo_b, hi_b = bbox_of(tris_b)
    ov = aabb_overlap(lo_a, hi_a, lo_b, hi_b, pad=0.5)
    if ov is None:
        return {"clash": False, "hits": 0, "est_depth_mm": 0.0, "box": None}
    lo, hi = ov

    def probe_dir(src_tris: np.ndarray, dst_tris: np.ndarray) -> np.ndarray:
        nrm, areas = sheet._normals(src_tris)
        c = src_tris.mean(axis=1)
        m = (
            (areas > 1e-6)
            & (c[:, 0] >= lo[0]) & (c[:, 0] <= hi[0])
            & (c[:, 1] >= lo[1]) & (c[:, 1] <= hi[1])
            & (c[:, 2] >= lo[2]) & (c[:, 2] <= hi[2])
        )
        idx = np.flatnonzero(m)
        if not len(idx):
            return np.empty((0, 3))
        rng = np.random.default_rng(seed)
        probs = areas[idx] / areas[idx].sum()
        k = min(n_samples, max(600, len(idx) * 2))
        chosen = rng.choice(idx, size=k, replace=True, p=probs)
        r1 = np.sqrt(rng.random(k))[:, None]
        r2 = rng.random(k)[:, None]
        pts = (1 - r1) * src_tris[chosen, 0] + r1 * (1 - r2) * src_tris[chosen, 1] + r1 * r2 * src_tris[chosen, 2]
        # Shift inward along -normal so flush/coplanar touching faces stay outside dst_tris
        inward = pts - nrm[chosen] * inset
        # Must remain strictly inside own solid (guards against ultra-thin blades)
        own = sheet.inside(src_tris, inward)
        if not np.any(own):
            return np.empty((0, 3))
        cand = inward[own]
        hit = sheet.inside(dst_tris, cand)
        return cand[hit]

    h_ab = probe_dir(tris_a, tris_b)
    h_ba = probe_dir(tris_b, tris_a)
    both = np.vstack([h_ab, h_ba]) if (len(h_ab) or len(h_ba)) else np.empty((0, 3))
    if len(both) == 0:
        return {"clash": False, "hits": 0, "span_mm": None, "box": None}
    blo, bhi = both.min(axis=0), both.max(axis=0)
    span = bhi - blo
    return {
        "clash": True,
        "hits": int(len(both)),
        "span_mm": [round(float(v), 2) for v in span],
        "box": [round(float(v), 2) for v in (*blo, *bhi)],
    }


def _ray_first_hit(tris: np.ndarray, normals: np.ndarray, origins: np.ndarray, dirs: np.ndarray, t_min: float = 0.02, t_max: float = 15.0) -> tuple[np.ndarray, np.ndarray]:
    """Moller-Trumbore raycast returning (min_dist, hit_normal_dot) for each ray."""
    v0 = tris[:, 0]
    e1 = tris[:, 1] - v0
    e2 = tris[:, 2] - v0
    tri_lo = tris.min(axis=1)
    tri_hi = tris.max(axis=1)

    n_rays = len(origins)
    best_t = np.full(n_rays, np.inf)
    best_dot = np.zeros(n_rays)
    eps = 1e-8

    for i in range(n_rays):
        ro = origins[i]
        rd = dirs[i]
        # Ray segment AABB culling
        p1 = ro + rd * t_max
        rlo = np.minimum(ro, p1) - 1e-4
        rhi = np.maximum(ro, p1) + 1e-4
        cand = np.flatnonzero(
            (tri_hi[:, 0] >= rlo[0]) & (tri_lo[:, 0] <= rhi[0])
            & (tri_hi[:, 1] >= rlo[1]) & (tri_lo[:, 1] <= rhi[1])
            & (tri_hi[:, 2] >= rlo[2]) & (tri_lo[:, 2] <= rhi[2])
        )
        if not len(cand):
            continue
        c_v0, c_e1, c_e2 = v0[cand], e1[cand], e2[cand]
        h = np.cross(rd, c_e2)
        a = np.einsum("ij,ij->i", c_e1, h)
        valid = np.abs(a) > eps
        if not np.any(valid):
            continue
        cand, c_v0, c_e1, c_e2, h, a = cand[valid], c_v0[valid], c_e1[valid], c_e2[valid], h[valid], a[valid]
        f = 1.0 / a
        s = ro - c_v0
        u = f * np.einsum("ij,ij->i", s, h)
        ok = (u >= -1e-6) & (u <= 1.0 + 1e-6)
        if not np.any(ok):
            continue
        cand, c_e1, c_e2, f, s, u = cand[ok], c_e1[ok], c_e2[ok], f[ok], s[ok], u[ok]
        q = np.cross(s, c_e1)
        v = f * (q @ rd)
        ok2 = (v >= -1e-6) & (u + v <= 1.0 + 1e-6)
        if not np.any(ok2):
            continue
        cand, c_e2, f, q = cand[ok2], c_e2[ok2], f[ok2], q[ok2]
        t = f * np.einsum("ij,ij->i", c_e2, q)
        ok3 = (t > t_min) & (t < t_max)
        if not np.any(ok3):
            continue
        t = t[ok3]
        cand = cand[ok3]
        k = int(np.argmin(t))
        best_t[i] = float(t[k])
        # Opposite wall faces outward against ray origin's outward normal (-rd)
        best_dot[i] = float(np.dot(normals[cand[k]], -rd))
    return best_t, best_dot


def scan_thin_walls(
    tris: np.ndarray,
    min_wall_mm: float = 1.6,
    n_samples: int = 1200,
    seed: int = 42,
    region_box: tuple[float, float, float, float, float, float] | None = None,
) -> dict:
    """Measure opposing-face solid wall thickness by casting inward rays from surface samples.

    Filters to roughly parallel opposing walls (dot(n_start, n_hit) <= -0.65) so chamfer
    corners and acute fillet edges are not miscounted as thin walls.
    """
    normals, areas = sheet._normals(tris)
    ok = areas > 1e-6
    tris, normals, areas = tris[ok], normals[ok], areas[ok]
    if region_box is not None:
        x0, y0, z0, x1, y1, z1 = region_box
        c = tris.mean(axis=1)
        m = (
            (c[:, 0] >= x0) & (c[:, 0] <= x1)
            & (c[:, 1] >= y0) & (c[:, 1] <= y1)
            & (c[:, 2] >= z0) & (c[:, 2] <= z1)
        )
        sample_idx = np.flatnonzero(m)
    else:
        sample_idx = np.arange(len(tris))
    if not len(sample_idx):
        return {"min_wall_mm": None, "thin_count": 0, "worst": []}

    rng = np.random.default_rng(seed)
    probs = areas[sample_idx] / areas[sample_idx].sum()
    chosen = rng.choice(sample_idx, size=min(n_samples, len(sample_idx) * 2), replace=True, p=probs)
    r1 = np.sqrt(rng.random(len(chosen)))[:, None]
    r2 = rng.random(len(chosen))[:, None]
    pts = (1 - r1) * tris[chosen, 0] + r1 * (1 - r2) * tris[chosen, 1] + r1 * r2 * tris[chosen, 2]
    dirs = -normals[chosen]
    # Nudge slightly inside so ray starts cleanly in solid
    origins = pts + dirs * 0.01
    dists, dots = _ray_first_hit(tris, normals, origins, dirs, t_min=0.02, t_max=min_wall_mm + 4.0)
    # Opposing wall has outward normal opposite to start outward normal (dot <= -0.65)
    valid = np.isfinite(dists) & (dots <= -0.65)
    if not np.any(valid):
        return {"min_wall_mm": None, "thin_count": 0, "worst": []}
    v_dists = dists[valid] + 0.01
    v_pts = pts[valid]
    thin = v_dists < min_wall_mm
    order = np.argsort(v_dists)
    worst = [
        {"thickness_mm": round(float(v_dists[j]), 3), "pt": [round(float(x), 2) for x in v_pts[j]]}
        for j in order[:10]
    ]
    return {
        "min_wall_mm": round(float(v_dists[order[0]]), 3),
        "thin_count": int(thin.sum()),
        "threshold_mm": min_wall_mm,
        "worst": worst,
    }


def sample_cylinder(r: float, z0: float, z1: float, n_theta: int = 16, n_z: int = 12) -> np.ndarray:
    """Dense point shell + endcaps of a cylinder along local +Z from z0 to z1."""
    pts = []
    thetas = np.linspace(0, 2 * math.pi, n_theta, endpoint=False)
    zs = np.linspace(z0, z1, n_z)
    for z in zs:
        for th in thetas:
            pts.append((r * math.cos(th), r * math.sin(th), z))
    for z in (z0, z1):
        for rr in (0.0, r * 0.5):
            if rr == 0.0:
                pts.append((0.0, 0.0, z))
            else:
                for th in thetas[::2]:
                    pts.append((rr * math.cos(th), rr * math.sin(th), z))
    return np.asarray(pts, float)


def sample_box(lo: tuple[float, float, float], hi: tuple[float, float, float], step: float = 2.0) -> np.ndarray:
    """Surface-shell sampling (all 6 faces + edges/corners) of an axis-aligned box."""
    xs = np.linspace(lo[0], hi[0], max(2, int(math.ceil((hi[0] - lo[0]) / step)) + 1))
    ys = np.linspace(lo[1], hi[1], max(2, int(math.ceil((hi[1] - lo[1]) / step)) + 1))
    zs = np.linspace(lo[2], hi[2], max(2, int(math.ceil((hi[2] - lo[2]) / step)) + 1))
    faces = []
    # X faces
    gy, gz = np.meshgrid(ys, zs, indexing="ij")
    for x in (lo[0], hi[0]):
        faces.append(np.column_stack([np.full(gy.size, x), gy.ravel(), gz.ravel()]))
    # Y faces
    gx, gz = np.meshgrid(xs, zs, indexing="ij")
    for y in (lo[1], hi[1]):
        faces.append(np.column_stack([gx.ravel(), np.full(gx.size, y), gz.ravel()]))
    # Z faces
    gx, gy = np.meshgrid(xs, ys, indexing="ij")
    for z in (lo[2], hi[2]):
        faces.append(np.column_stack([gx.ravel(), gy.ravel(), np.full(gx.size, z)]))
    return np.unique(np.vstack(faces), axis=0)


def check_swept_body(tris: np.ndarray, body_pts_local: np.ndarray, poses: list[np.ndarray]) -> dict:
    """Test a rigid body point cloud along a sequence of 4x4 poses against a watertight STL.

    Pre-filters mesh triangles to the swept trajectory AABB for 10-30x faster ray checks.
    """
    all_world = np.vstack([body_pts_local @ M[:3, :3].T + M[:3, 3] for M in poses])
    slo, shi = all_world.min(axis=0) - 1.0, all_world.max(axis=0) + 1.0
    tlo, thi = tris.min(axis=1), tris.max(axis=1)
    # Keep triangles overlapping the XY footprint (sheet.inside casts +Z rays!)
    keep = (
        (thi[:, 0] >= slo[0]) & (tlo[:, 0] <= shi[0])
        & (thi[:, 1] >= slo[1]) & (tlo[:, 1] <= shi[1])
        & (thi[:, 2] >= slo[2])
    )
    sub_tris = tris[keep]
    worst_hits = 0
    first_fail = None
    for idx, M in enumerate(poses):
        world = body_pts_local @ M[:3, :3].T + M[:3, 3]
        hits = sheet.inside(sub_tris, world)
        n = int(hits.sum())
        if n > 0:
            if first_fail is None:
                c = world[hits].mean(axis=0)
                first_fail = {"step": idx, "hits": n, "center": [round(float(v), 2) for v in c]}
            worst_hits = max(worst_hits, n)
    return {
        "pass": first_fail is None,
        "steps": len(poses),
        "worst_hits": worst_hits,
        "first_fail": first_fail,
    }


def check_passage_clear(tris: np.ndarray, pts: np.ndarray) -> dict:
    """Verify every point in a passage envelope is strictly outside the solid (open air)."""
    hits = sheet.inside(tris, pts)
    n = int(hits.sum())
    out = {"clear": n == 0, "blocked_pts": n, "total_pts": int(len(pts))}
    if n > 0:
        b = pts[hits]
        out["blocked_box"] = [round(float(v), 2) for v in (*b.min(axis=0), *b.max(axis=0))]
    return out


def run_baseline_audit(repo: Path) -> dict:
    """Run key cross-part, static-pair, and thin-wall checks on currently exported STLs."""
    exp_s = repo / "cad" / "exports" / "shoulder"
    exp_u = repo / "cad" / "exports" / "upper-arm"
    exp_f = repo / "cad" / "exports" / "forearm"

    def load(p: Path) -> np.ndarray:
        return sheet.read_stl(p)

    report = {"pairs": {}, "thin_walls": {}}

    # 1. Cross-branch Hub E1 vs Upper-Arm halves (with -3.0 mm HUB_ARM_DROP)
    hub = load(exp_s / "shoulder_hub_left.STL")
    drop = np.eye(4)
    drop[1, 3] = -3.0
    for nm in ("upper_arm_organic_front_left.STL", "upper_arm_organic_back_left.STL"):
        p = exp_u / nm
        if p.exists():
            ua = transform_tris(load(p), drop)
            report["pairs"][f"hub_vs_{nm}_drop3"] = check_solid_clash(hub, ua)

    # 2. Forearm cap_inboard vs shell_inboard
    cap_in = exp_f / "forearm_organic_cap_inboard_left.STL"
    sh_in = exp_f / "forearm_organic_shell_inboard_left.STL"
    if cap_in.exists() and sh_in.exists():
        report["pairs"]["forearm_cap_in_vs_shell_in"] = check_solid_clash(load(cap_in), load(sh_in))

    # 3. Fork front vs Fork rear
    ff = load(exp_s / "shoulder_fork_front_left.STL")
    fr = load(exp_s / "shoulder_fork_rear_left.STL")
    report["pairs"]["fork_front_vs_fork_rear"] = check_solid_clash(ff, fr)

    # 4. Drum vs Rear Cap and Flange Ring
    drum = load(exp_s / "shoulder_roll_drum_left.STL")
    cap = load(exp_s / "shoulder_roll_cap_left.STL")
    ring = load(exp_s / "shoulder_pitch_flange_ring_left.STL")
    report["pairs"]["drum_vs_cap"] = check_solid_clash(drum, cap)
    report["pairs"]["drum_vs_flange_ring"] = check_solid_clash(drum, ring)

    # 5. Thin-wall scan on critical regions
    report["thin_walls"]["fork_front_plug_roof"] = scan_thin_walls(
        ff, min_wall_mm=1.6, n_samples=600, region_box=(120, 350, -50, 175, 365, -10)
    )
    report["thin_walls"]["fork_rear_joint_zone"] = scan_thin_walls(
        fr, min_wall_mm=1.6, n_samples=600, region_box=(140, 345, -60, 200, 368, -44)
    )
    report["thin_walls"]["drum_front_lip"] = scan_thin_walls(
        drum, min_wall_mm=1.6, n_samples=800, region_box=(110, 365, 28, 230, 485, 37)
    )
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", action="store_true", help="Print full JSON report")
    args = ap.parse_args()
    rep = run_baseline_audit(REPO)
    if args.json:
        print(json.dumps(rep, indent=2))
    else:
        print("=== SOLID CLASH PAIRS ===")
        for k, v in rep["pairs"].items():
            st = "FAIL CLASH" if v["clash"] else "PASS"
            print(f"  {k:40s} {st:10s} hits={v['hits']} span={v.get('span_mm')} box={v['box']}")
        print("=== THIN WALL SCANS (< 1.6 mm) ===")
        for k, v in rep["thin_walls"].items():
            st = "WARN THIN" if v["thin_count"] else "PASS"
            print(f"  {k:40s} {st:10s} min={v['min_wall_mm']} mm thin_hits={v['thin_count']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
