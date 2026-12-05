//! Which bench supplies the loader accepts (PLAN item 1; Stage 1 tethered 48 V bench PSU).

use skeleton::PowerSource;

const FIXTURE: &str = "\
schema: 2
name: power_robot
power:
  source: bench_24v
  vbus_v: [22.0, 26.0]
  current_budget_a: 25.0
buses:
  bus0:
    bitrate_bps: 1000000
    sample_point: 0.75
    driver: mcp251xfd
    adapter_serial: null
limbs:
  left_arm:
    joints:
      - name: set
        actuator: rs03
        bus: bus0
        id: 11
        uid: null
        direction: -1
        zero_rad: 3.0
        reference_pose: null
        hard_rad: [-0.5, 1.5]
        soft_rad: null
        torque_cap_nm: 10.0
        current_cap_a: 12.0
        speed_cap_rad_s: 1.0
  right_arm:
    joints: []
  waist:
    joints: []
  left_leg:
    joints: []
  right_leg:
    joints: []
";

/// Guards: safety - preflight's VBUS window comes from the skeleton's power block (PLAN item 6), so the 48 V bench
/// supply must be a loadable source with its own window, and the 24 V supply stays loadable for board bring-up.
#[test]
fn bench_supplies_load_with_their_windows() {
    let cases = [
        (FIXTURE.to_owned(), PowerSource::Bench24V, (22.0, 26.0)),
        (
            FIXTURE
                .replace("source: bench_24v", "source: bench_48v")
                .replace("vbus_v: [22.0, 26.0]", "vbus_v: [44.0, 52.0]"),
            PowerSource::Bench48V,
            (44.0, 52.0),
        ),
    ];
    for (text, source, (lower, upper)) in cases {
        let parsed = skeleton::parse(&text).expect("a named bench supply loads");
        assert!(parsed.power.source == source, "{source:?}");
        let window = (
            parsed.power.vbus_v.lower.get(),
            parsed.power.vbus_v.upper.get(),
        );
        assert!(window == (lower, upper), "{source:?}: {window:?}");
    }
}
