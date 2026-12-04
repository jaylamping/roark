"""Build Phase 4 parts: Official 2026 RS00 import + Forearm Rev 2 (5.5 mm pocket, RS00 belly, FA_POSTS Y=156.5) + Wide-Spaced 6808 Yaw Stack."""
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARM = HERE / "arm"
CAD = HERE.parent


def run_step(title: str, cmd: list[str], cwd: Path, extra_env: dict[str, str]) -> None:
    env = os.environ.copy()
    env.update(extra_env)
    env["SW_VISIBLE"] = "0"
    print(f"\n================ {title} ================", flush=True)
    res = subprocess.run(cmd, cwd=str(cwd), env=env)
    if res.returncode != 0:
        raise SystemExit(f"{title} failed with exit code {res.returncode}")


def import_rs00_step() -> None:
    """Import official 2026 RS00 STEP -> SLDPRT + fine STL via cad-daddy swkit.import_step()."""
    step = CAD / "vendor" / "robstride" / "vendor_robstride_rs00.stp"
    out_dir = CAD / "_wip" / "phase4_arm"
    out_dir.mkdir(parents=True, exist_ok=True)
    sldprt = CAD / "vendor" / "robstride" / "vendor_robstride_rs00.SLDPRT"
    sldasm = CAD / "vendor" / "robstride" / "vendor_robstride_rs00.SLDASM"
    stl = out_dir / "rs00_official_2026.stl"
    if (sldprt.exists() or sldasm.exists()) and stl.exists():
        print(f"RS00 already imported: {sldprt if sldprt.exists() else sldasm} & {stl}", flush=True)
        return
    code = f"""
import sys
from pathlib import Path
sys.path.insert(0, r"{CAD.parent / 'tools' / 'cad'}")
from cad_daddy import find_cad_daddy_root
sys.path.insert(0, str(find_cad_daddy_root() / "solidworks"))
import swkit, swlib
sw = swlib.app()
doc, saved = swkit.import_step(sw, r"{step}", r"{sldprt}")
print("RS00 imported:", saved, flush=True)
sw.SetUserPreferenceToggle(69, True)
sw.SetUserPreferenceToggle(71, True)
sw.SetUserPreferenceIntegerValue(211, 0)
sw.SetUserPreferenceIntegerValue(78, 2)
from swlib import L, VARIANT, pythoncom
NUL = VARIANT(pythoncom.VT_DISPATCH, None)
e, w = L(), L()
ok = doc.Extension.SaveAs(r"{stl}", 0, 1, NUL, e, w)
print("RS00 STL export:", ok, e.value, flush=True)
sw.CloseDoc(doc.GetTitle)
"""
    run_step("Import official 2026 RS00 STEP", [sys.executable, "-c", code], ARM, {})


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else "build"
    arm_env = {
        "ARM_REV": "2",
        "ARM_WIP_TAG": "phase4_arm",
    }
    try:
        if mode in ("rs00", "build", "all"):
            import_rs00_step()
        if mode in ("fore", "build", "all"):
            run_step(
                "Build Forearm Rev 2 master (CHEEKS[0]=123.5, 6.5 mm loom pocket, 14 mm drop, RS00 belly, rim inserts r=32.2)",
                [sys.executable, "-u", str(ARM / "organic_master.py"), "fore"],
                ARM,
                arm_env,
            )
        if mode in ("fore", "fore_parts", "build", "all"):
            run_step(
                "Build Forearm Rev 2 shell/cheek/cap parts (inboard, outboard, disc_in, disc_out, caps)",
                [sys.executable, "-u", str(ARM / "organic_parts.py"), "inboard", "outboard", "disc_in", "disc_out", "caps"],
                ARM,
                arm_env,
            )
        if mode in ("rot", "fore_parts", "build", "all"):
            run_step(
                "Build Forearm Yaw Stack Rev 2 (18 mm 6808 span, bolted retainer, 6-tooth spline, 13 mm FFC slot, zero breakouts)",
                [
                    sys.executable,
                    "-u",
                    str(ARM / "organic_rot.py"),
                    "stub_ring",
                    "stub_nut",
                    "brg_spacers",
                    "drive_shaft",
                    "hub",
                    "drive_plate",
                    "wrist_plate",
                    "shell",
                    "fea_rot",
                    "fea_stub",
                ],
                ARM,
                arm_env,
            )
    finally:
        subprocess.run(
            [sys.executable, "-c", "import swlib; swlib.finish()"],
            cwd=str(ARM),
            env=os.environ.copy(),
        )
    print("\nPHASE 4 COMPLETE", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
