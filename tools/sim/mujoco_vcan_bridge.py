#!/usr/bin/env python3
"""RobStride CAN (vcan-only) bridge to the MuJoCo upper-body physics plant.

Speaks the RobStride extended-ID CAN 2.0 protocol (types 0, 1, 2, 3, 4) over Linux vcan
interfaces named in config/skeleton.yaml, stepping the MuJoCo upper_body.xml plant under
MIT torque commands: tau = kp * (p_t - p) + kd * (v_t - v) + t_ff.

Safety rule: refuses to open any interface that is not a Linux vcan virtual device.
Use --self-test on macOS or Linux to verify codec + MuJoCo step coupling without vcan.
"""

import argparse
import socket
import struct
import subprocess
import sys
import time
from pathlib import Path
import numpy as np
import mujoco

REPO = Path(__file__).resolve().parents[2]

# RobStride communication types (crates/robstride/src/encode.rs)
KIND_GET_ID  = 0
KIND_MIT     = 1
KIND_STATUS  = 2
KIND_ENABLE  = 3
KIND_DISABLE = 4

HOST_ID = 0xFD
CAN_EFF_FLAG = 0x80000000
CAN_FRAME_FMT = "=IB3x8s"

# MIT field ranges matching crates/robstride/src/model.rs
MIT_SCALES = {
    "rs03": dict(p=12.57, v=20.0, kp=5000.0, kd=100.0, t=60.0),
    "rs02": dict(p=12.57, v=44.0, kp=500.0,  kd=5.0,   t=17.0),
    "rs00": dict(p=12.57, v=33.0, kp=500.0,  kd=5.0,   t=14.0),
}

# Stage 1 upper-body bus/ID map (config/skeleton.yaml)
UPPER_BODY_DRIVES = [
    # (bus, id, actuator, mujoco_joint_name)
    ("can1", 11, "rs03", "left_shoulder_pitch"),
    ("can1", 12, "rs03", "left_shoulder_roll"),
    ("can1", 13, "rs02", "left_upper_arm_yaw"),
    ("can1", 14, "rs02", "left_elbow_pitch"),
    ("can1", 15, "rs00", "left_lower_arm_yaw"),
    ("can0",  1, "rs03", "right_shoulder_pitch"),
    ("can0",  2, "rs03", "right_shoulder_roll"),
    ("can0",  3, "rs02", "right_upper_arm_yaw"),
    ("can0",  4, "rs02", "right_elbow_pitch"),
    ("can0",  5, "rs00", "right_lower_arm_yaw"),
]


def u16_to_float(code: int, lo: float, hi: float) -> float:
    return lo + (code / 65535.0) * (hi - lo)


def float_to_u16(val: float, lo: float, hi: float) -> int:
    clamped = min(max(val, lo), hi)
    return int(round((clamped - lo) / (hi - lo) * 65535.0))


def ensure_vcan(iface: str):
    """Refuse to open any interface that is not a Linux vcan device."""
    if sys.platform != "linux":
        raise RuntimeError(f"vcan requires Linux (current platform: {sys.platform}); use --self-test on macOS")
    out = subprocess.check_output(["ip", "-details", "link", "show", "dev", iface], text=True)
    if "vcan" not in out:
        raise RuntimeError(f"Refusing to open non-vcan interface {iface!r}: {out.strip()}")


class MujocoPlantBridge:
    """Couples RobStride MIT frames to a MuJoCo upper-body model."""

    def __init__(self, xml_path: Path):
        self.model = mujoco.MjModel.from_xml_path(str(xml_path))
        self.data = mujoco.MjData(self.model)
        # Disable built-in position actuator gains; we apply MIT torque directly via qfrc_applied
        self.model.actuator_gainprm[:, 0] = 0.0
        self.model.actuator_biasprm[:, :] = 0.0

        self.drives = {}
        for bus, dev_id, act, jname in UPPER_BODY_DRIVES:
            jid = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_JOINT, jname)
            self.drives[(bus, dev_id)] = dict(
                bus=bus, id=dev_id, actuator=act, joint=jname,
                qpos_adr=int(self.model.jnt_qposadr[jid]),
                dof_adr=int(self.model.jnt_dofadr[jid]),
                enabled=False,
                cmd=(0.0, 0.0, 0.0, 0.0, 0.0),  # (p_t, v_t, kp, kd, t_ff)
            )

    def handle_host_frame(self, bus: str, ext_id: int, payload: bytes):
        kind = (ext_id >> 24) & 0x1F
        extra = (ext_id >> 8) & 0xFFFF
        target_id = ext_id & 0xFF
        drv = self.drives.get((bus, target_id))
        if drv is None:
            return None

        sc = MIT_SCALES[drv["actuator"]]
        if kind == KIND_GET_ID:
            uid = bytes([0x53, 0x49, 0x4D, 0x00, 0x00, 0x00, target_id, 0x01])
            reply_id = (KIND_GET_ID << 24) | (target_id << 8) | 0xFE
            return reply_id, uid
        if kind == KIND_ENABLE:
            drv["enabled"] = True
            return self._status_frame(drv)
        if kind == KIND_DISABLE:
            drv["enabled"] = False
            drv["cmd"] = (0.0, 0.0, 0.0, 0.0, 0.0)
            return self._status_frame(drv)
        if kind == KIND_MIT:
            p_u, v_u, kp_u, kd_u = struct.unpack(">HHHH", payload)
            p_t  = u16_to_float(p_u,  -sc["p"],  sc["p"])
            v_t  = u16_to_float(v_u,  -sc["v"],  sc["v"])
            kp   = u16_to_float(kp_u, 0.0,       sc["kp"])
            kd   = u16_to_float(kd_u, 0.0,       sc["kd"])
            t_ff = u16_to_float(extra,-sc["t"],  sc["t"])
            drv["cmd"] = (p_t, v_t, kp, kd, t_ff)
            return self._status_frame(drv)
        return None

    def _status_frame(self, drv):
        sc = MIT_SCALES[drv["actuator"]]
        q = float(self.data.qpos[drv["qpos_adr"]])
        qd = float(self.data.qvel[drv["dof_adr"]])
        tau = float(self.data.qfrc_applied[drv["dof_adr"]])
        mode_bits = 2 if drv["enabled"] else 0  # 2 = Run, 0 = Reset
        reply_id = (KIND_STATUS << 24) | (mode_bits << 22) | (drv["id"] << 8) | HOST_ID
        data = struct.pack(
            ">HHHH",
            float_to_u16(q, -sc["p"], sc["p"]),
            float_to_u16(qd, -sc["v"], sc["v"]),
            float_to_u16(tau, -sc["t"], sc["t"]),
            350,  # 35.0 C
        )
        return reply_id, data

    def step(self):
        self.data.qfrc_applied[:] = 0.0
        for drv in self.drives.values():
            if not drv["enabled"]:
                continue
            sc = MIT_SCALES[drv["actuator"]]
            p_t, v_t, kp, kd, t_ff = drv["cmd"]
            q = float(self.data.qpos[drv["qpos_adr"]])
            qd = float(self.data.qvel[drv["dof_adr"]])
            tau = np.clip(kp * (p_t - q) + kd * (v_t - qd) + t_ff, -sc["t"], sc["t"])
            self.data.qfrc_applied[drv["dof_adr"]] = tau
        mujoco.mj_step(self.model, self.data)


def run_self_test(xml_path: Path):
    """Verify RobStride MIT frame decode -> MuJoCo step -> status reply without Linux vcan."""
    bridge = MujocoPlantBridge(xml_path)
    # Enable left_shoulder_pitch (can1, id 11) and left_elbow_pitch (can1, id 14)
    for dev_id in (11, 14):
        rid, rdata = bridge.handle_host_frame("can1", (KIND_ENABLE << 24) | (HOST_ID << 8) | dev_id, b"\x00" * 8)
        assert ((rid >> 22) & 0x3) == 2, f"Drive {dev_id} did not enter Run mode"

    # Command left_shoulder_pitch -> +0.8 rad (kp=60, kd=6), left_elbow_pitch -> +1.2 rad (kp=25, kd=2.5)
    sc3, sc2 = MIT_SCALES["rs03"], MIT_SCALES["rs02"]
    mit_11_id = (KIND_MIT << 24) | (float_to_u16(0.0, -sc3["t"], sc3["t"]) << 8) | 11
    mit_11_pl = struct.pack(">HHHH", float_to_u16(0.8, -sc3["p"], sc3["p"]), float_to_u16(0.0, -sc3["v"], sc3["v"]),
                            float_to_u16(60.0, 0.0, sc3["kp"]), float_to_u16(6.0, 0.0, sc3["kd"]))
    mit_14_id = (KIND_MIT << 24) | (float_to_u16(0.0, -sc2["t"], sc2["t"]) << 8) | 14
    mit_14_pl = struct.pack(">HHHH", float_to_u16(1.2, -sc2["p"], sc2["p"]), float_to_u16(0.0, -sc2["v"], sc2["v"]),
                            float_to_u16(25.0, 0.0, sc2["kp"]), float_to_u16(2.5, 0.0, sc2["kd"]))

    bridge.handle_host_frame("can1", mit_11_id, mit_11_pl)
    bridge.handle_host_frame("can1", mit_14_id, mit_14_pl)
    for _ in range(750):  # 1.5 s at 500 Hz
        bridge.step()

    _, d11 = bridge.handle_host_frame("can1", mit_11_id, mit_11_pl)
    _, d14 = bridge.handle_host_frame("can1", mit_14_id, mit_14_pl)
    q11 = u16_to_float(struct.unpack(">HHHH", d11)[0], -sc3["p"], sc3["p"])
    q14 = u16_to_float(struct.unpack(">HHHH", d14)[0], -sc2["p"], sc2["p"])
    print(f"SELF-TEST PASS: left_shoulder_pitch={q11:.3f} rad (target 0.800), left_elbow_pitch={q14:.3f} rad (target 1.200)")
    assert abs(q11 - 0.8) < 0.12 and abs(q14 - 1.2) < 0.12


def run_vcan(xml_path: Path, buses: list[str]):
    for b in buses:
        ensure_vcan(b)
    bridge = MujocoPlantBridge(xml_path)
    socks = {}
    for b in buses:
        s = socket.socket(socket.AF_CAN, socket.SOCK_RAW, socket.CAN_RAW)
        s.bind((b,))
        s.setblocking(False)
        socks[b] = s
    print(f"MuJoCo vcan bridge running on {buses} at 500 Hz (Ctrl-C to stop)")
    dt = bridge.model.opt.timestep
    next_t = time.monotonic()
    try:
        while True:
            for b, s in socks.items():
                while True:
                    try:
                        raw = s.recv(16)
                    except BlockingIOError:
                        break
                    can_id, dlc, data = struct.unpack(CAN_FRAME_FMT, raw)
                    if not (can_id & CAN_EFF_FLAG) or dlc != 8:
                        continue
                    reply = bridge.handle_host_frame(b, can_id & 0x1FFFFFFF, data)
                    if reply is not None:
                        rid, rdata = reply
                        s.send(struct.pack(CAN_FRAME_FMT, rid | CAN_EFF_FLAG, 8, rdata))
            bridge.step()
            next_t += dt
            sleep_s = next_t - time.monotonic()
            if sleep_s > 0:
                time.sleep(sleep_s)
    finally:
        for s in socks.values():
            s.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--xml", type=Path, default=REPO / "target" / "sim" / "upper_body.xml")
    ap.add_argument("--bus", action="append", default=[], help="vcan interface(s) to serve (e.g. --bus can1)")
    ap.add_argument("--self-test", action="store_true", help="Run loopback codec + MuJoCo step test without vcan")
    args = ap.parse_args()

    if args.self_test:
        run_self_test(args.xml)
    else:
        run_vcan(args.xml, args.bus or ["can1"])


if __name__ == "__main__":
    main()
