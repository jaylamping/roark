# runtime

The one realtime process (PLAN item 3, [architecture.md](https://github.com/jaylamping/roark/blob/main/conventions/architecture.md)
section 1): the only program that writes to the robot's CAN buses. It loads the skeleton, records the session, runs one bus
thread per wired bus and the control thread on one schedule origin, and takes the operator's requests.

## What it does

- **Start** (`Runtime::start`): reads the skeleton once, maps it onto one bus thread per wired bus (`plan`), and starts
  the session recording, the bus threads and the control thread on one schedule. Nothing is enabled, at start or after a
  restart.
- **Realtime** (`RuntimeConfig::realtime`): with `Realtime::Fifo`, the robot's setting and the binary's default, the
  process's memory is locked and every bus thread runs at `SCHED_FIFO` `BUS_PRIORITY` (80) and the control thread at
  `CONTROL_PRIORITY` (79), all before tick 0, or the start is refused. `Realtime::Off` (`--no-realtime`) is for the sim
  suite and runs by hand off the robot.
- **The control thread** runs once a tick, after the buses' collect deadline: it reads each bus's snapshot, steps the
  running enable, holds every enabled joint, turns stops and clears into orders for the buses, and publishes the next
  tick's batches.
- **Enable** (`Runtime::enables`): one at a time. Every named joint passes preflight (`safety`), then all are enabled
  together, and each reads its `canTimeout` back once in Run. A refusal before any Enable may have gone stops nothing; a
  failure after stops every limb the enable named.
  A joint with null facts or caps enables at its model's commissioning caps (PLAN item 1).
- **Hold**: each enabled joint gets a slack MIT command every tick (zero gains, zero torque) until real control modes
  exist.
- **Stop** (`Runtime::stop`): a latch, never a queue. Always accepted, taken each tick before any clear.
- **Clear** (`Runtime::clears`): re-arms one stopped limb on every bus it is on.
- **Scan and set-ID** (`Runtime::identity`): one at a time, never beside an enable, and only on a bus whose limbs are
  all idle.
- **End**: every bus stops its limbs, then the session closes. The run also ends on its own if control loses its clock
  or a bus thread ends.
- **Watchdog**: systemd's is fed only while control and every bus make progress, so a hang gets the process killed and
  `ExecStopPost` runs the independent disable.
- **Events**: every stop, enable, refusal and clear control handles is recorded on the session's `/event` channel with
  its rule or reason.

What each request refuses, the event kinds and the known limits are under [In detail](#in-detail).

## Must never

Enable a drive on its own, or one an enable didn't name. Send an Enable before every named joint's preflight has passed. Send Disables in a batch: a stop is an order to the bus (step 7 design, D2). Let a clear reach a
bus before a stop asked before it. Block the control thread on a client: stops go through a latch, clears and replies
through bounded rings, and a full ring drops and counts.

## Talks to

`api` (the local Unix-domain socket wire contract), `can` (bus threads and their rings), `safety` (preflight and the enable sequence), `robstride` (the hold's MIT
frames), `skeleton` (the file it runs), `telemetry` (the session). The sim suite drives it on
`vcan` (`crates/sim-suite/tests/runtime.rs` and `crates/sim-suite/tests/api.rs`). See the
[map](https://github.com/jaylamping/roark/blob/main/conventions/architecture.md).

## Using it

```bash
runtime [--skeleton <file>] [--sessions <dir>] [--hz <n>] [--lock <file>] [--socket <path>] [--operator-uid <uid>] [--no-realtime]
# on the dev box, with vcan up and sim-drive serving the skeleton's buses:
scripts/devbox.sh run cargo run -p runtime -- --sessions /tmp/sessions --lock /tmp/runtime.lock
# then, once it has exited, the independent stop with the same lock:
scripts/devbox.sh run cargo run -p robot-cli -- disable --lock /tmp/runtime.lock
```

Defaults: `config/skeleton.yaml`, `/var/lib/robot/sessions`, 250 Hz, `/run/robot/runtime.lock`. Before anything else it
takes its lock and refuses to start if the lock is held: by another runtime, so two never write to one bus, or by
`robot-cli disable`, which refuses in turn while a runtime holds it. The kernel drops the lock when the process dies.
systemd runs `robot-cli disable` after every exit (`deploy/systemd/runtime.service`). It logs what it checked at startup (build, skeleton
hash, each bus's settings and joints, the offline joints) and, at the end, control's counts. SIGUSR1 also ends it: the binary raises it itself when the run ends on its own. The build's git revision,
with `-dirty` for a changed tree, is embedded at build time and recorded in every session.

In code, the plan and the routing are pure. With the test robot in `tests/skeleton.yaml`, whose right arm spans two
buses:

```rust
use skeleton::LimbName;

let text = std::fs::read_to_string("tests/skeleton.yaml").unwrap();
let plans = runtime::plan(&skeleton::parse(&text).unwrap()).unwrap();
let stop = runtime::route_stop(&plans, runtime::Scope::Limb(LimbName::RightArm));
assert_eq!(stop.count(), 2);
assert_eq!(runtime::route_clear(&plans, LimbName::LeftLeg).count(), 0);
```

## In detail

- **`plan`** maps the skeleton onto bus threads: one per bus with a joint on it, slots limb by limb in file order, each
  bus's limb indices naming the skeleton limb they stand for. A joint with no bus is offline and on none (`offline`); a
  skeleton with no joint on any bus is refused.
- **`Runtime::start`** reads the skeleton once (the session records the hash of exactly what was parsed), starts the
  session (`telemetry`), every bus thread (`can::spawn`) and the control thread, all on one schedule origin a few ticks
  out. Nothing is enabled: the runtime never enables on its own, not at start and not after a restart (PLAN item 3). A
  start that fails ends every thread it started.
- **The control thread** runs once a tick, a quarter of the slack after the buses' collect deadline. It takes each bus's
  newest snapshot (handed on as a `View` when asked for) and its re-arm answers, steps the operator's enable and holds
  every enabled joint into the next tick's batches, turns the operator's stops (and any its enables and holds asked) and
  then clears into each bus's orders, and publishes the batches. A batch with nothing in it still tells its bus control
  is alive. It counts what it can't do on time (`ControlExit`): stale snapshots, ticks it slept through, dropped batches,
  replies and views.
- **Enables** (`Enable`, through `Runtime::enables`, of joints named by `Runtime::joints`) are answered by one
  `EnableReply`. One runs at a time. An enable is refused before anything is sent if it names nothing, a joint already
  enabled or of a limb held on any bus, or a joint whose skeleton entry can't pass (no bus, a model without settled MIT
  scales, a cap its model can't take), or while the session's recording has failed (`host.logging`). A joint with null
  facts or caps isn't refused: it enables at its model's commissioning caps (PLAN item 1). Otherwise every named joint's preflight runs (`safety`,
  over its bus's slow requests); in the tick the last one passes every enable sequence starts. Each drive in Run and MIT
  mode is held, and reads its `canTimeout` back (`safety::Recheck`, one slow read): a drive that rebooted since its
  preflight passed (while its enable waited for a mate's proof, say) is back at every default, `canTimeout` 0 and no
  host-loss timeout, with nothing else on the bus to say so. Once every drive has read back 1000 the enable is answered
  `Ok`; another value, or no usable answer within `safety::ANSWER_WITHIN_NS`, stops every limb the enable named under
  `drive.can_timeout`. A refusal before any Enable may have gone stops nothing; a failure
  after one stops every limb the enable named. A limb is one limb over every bus it is on: a part of it stopped on any
  bus fails the enable, so a limb over two buses enables only once both are cleared. Another host's frame on a named
  joint's bus during the enable fails it too, since its writes could change what preflight proved, as does a named
  drive its bus hasn't shown within preflight's answer window.
- **Scans and set-IDs** (`IdentityRequest` naming a bus, through `Runtime::identity`) are answered by one
  `IdentityReply`, one at a time, in turn, and never beside an enable: one asked while an enable runs is refused `Busy`,
  and an enable asked while one runs is too. A scan probes every ID from 1 to 127 (type 0) and lists what answered at
  each (`ScanTable`): one UID, two sharing the ID, or unsure once a probe's window couldn't be trusted three times. A
  set-ID sends its type 7 only once probes have just shown exactly one drive at the old ID and none at the new, sends it
  once, then probes the new ID and the old: `Moved` when the same UID answers at the new ID alone, `Unconfirmed` with
  what answered at each otherwise (the only refusal that says a type 7 may have gone). The bus refuses every probe and
  set-ID unless every limb on it is idle (`BusNotIdle`), so neither feeds a running or stopped drive (PLAN item 3, Scan
  and identity; item 2). A request with no result a second after it was asked (`safety::ANSWER_WITHIN_NS`: the bus
  dropped it, or is far behind) is given up: a probe is asked again, at most three times, and a type 7 counts as one
  that may have gone, so no job waits for ever.
- **The hold**: every enabled joint gets a slack MIT command each tick from the tick its own drive is in Run (zero gains,
  zero torque: watched by the bus's rules, holding nothing, so the motion rules have nothing to check yet) until real
  control modes and gains exist. A joint stops being held when its limb stops on any bus, and a stop on one bus is then
  asked of the whole limb. While a limb is held, a drive of it on any bus that this host never enabled, seen out of
  Reset or not seen at all, stops the whole limb (`safety::limb_mates`, `host.mode`, PLAN item 6); the same clause fails
  the enable running once an Enable of it may have gone, so it is never answered `Ok` over such a mate.
- **Stops** (`Runtime::stop(Scope)`) go through a latch, never a queue: always accepted, never waiting, and taken each tick
  before any clear (PLAN item 3a). A stop a bus's full order ring didn't take is pushed again each tick, ahead of anything
  else for that bus.
- **Clears** (`Clear`, through the in-process queue `Runtime::clears`) re-arm one stopped limb on every bus it is on,
  answered by one `Reply` per bus under the requester's tag. A clear behind a stop still waiting for its bus is refused
  (`Busy`), as is one to a bus thread that has ended (`BusEnded`), one while the run ends (`Ending`, once per bus), and one
  of a limb on no bus (`Offline`, once). A clear pushed after the run has finished gets no reply.
- **The run ends** with `Runtime::end` (or SIGINT and SIGTERM in the binary): every bus stops its limbs and ends once
  control has taken a snapshot with every limb at rest, then the session closes. It also ends on its own if control loses
  its clock or a bus thread ends: `Runtime::finished` is set, and the binary then ends the runtime and exits with failure.
- **The watchdog** (PLAN item 3: fed only when the control loop and every bus in an active run make progress): each
  control pass that completes counts up `Runtime::progress`, unless some bus hasn't published that tick's snapshot
  (the rule, and why every bus counts, is on `control::progressing`). Under systemd (`Type=notify`,
  `deploy/systemd/runtime.service`) the binary says `READY=1` once every thread runs, before it waits for a signal; if
  that send fails, the watcher retries it each look until it goes or the run is ending. The watcher then sends `WATCHDOG=1` each time it looks (every 50 ms) and the count has risen; `STOPPING=1` goes as the
  run ends. No send waits: a full socket fails it, logged. So a hung control thread, or a bus hanging or falling
  behind for the unit's `WatchdogSec`, gets the process killed, and `ExecStopPost` runs the independent disable. The
  count stops once the run ends on its own. Without `NOTIFY_SOCKET` (run by hand, or by a test) it tells nobody. The
  power board's heartbeat is to come from the same count (PLAN item 10).

- **Realtime**, under `Realtime::Fifo`: `mlockall(MCL_CURRENT | MCL_FUTURE)` once the recorder runs and before any
  realtime thread is spawned, so their stacks are locked as they are made. Each bus thread and then the control thread
  is put at `SCHED_FIFO` by its handle right after its spawn, while it still sleeps toward the schedule's origin
  (`ORIGIN_PERIODS` ahead), so no tick runs at the default priority. The recorder and the binary's watcher keep the
  default. Every thread is kept as soon as it is spawned, so a refusal (`StartError::Realtime`) ends every one started.
  Bus threads sit above `PREEMPT_RT`'s interrupt threads (50 by default), at the priority the realtime measurements
  ran `cyclictest` at; whether the CAN controller's interrupt thread needs raising is for `can-bench` to measure.
  Pinning to cores waits for the isolation that measurement decides (deploy.md section 5). The binary logs the
  setting at startup; `runtime.service` grants it (`LimitMEMLOCK`, `LimitRTPRIO`, `CAP_IPC_LOCK`, `CAP_SYS_NICE`).

The `api` socket (and so any way for the binary's operator to enable) comes in the PRs that follow (PLAN step 7).

- **Events** (safety.md section 8): every stop control takes, enable it starts, enable answer and clear answer is an
  event on the session's `/event` channel, handed to the recorder through its lock-free event ring (`Recording::events`),
  so control never writes to disk. Kinds are `telemetry::EventKind` (logging.md section 2):
  - `limb.stopped` and `robot.stopped`: one per cause the stop was asked for, each limb's kept even when a robot stop
    covers it. The cause is a rule (an enable's failure under its failure's rule, a limb mate under `host.mode`, a hold
    that couldn't be encoded or placed under `host.hang`, a bus's own stop of a held limb under that stop's rule when it
    is one, as `host.fault` for a fault), or a reason: `operator`, `shutdown`, or `follows_bus_stop` when a held limb's
    bus stop names no rule because it was asked (by the operator or control, whose own event names the cause) and
    control carries it to the whole limb. The stop latch keeps every cause asked of each scope until
    control takes it, in the same atomic word as the stop, so a stop is never taken without its cause. The run's end is
    the robot's stop. Control asks it under `host.hang` for a lost clock or `host.bus` for a bus thread that ended. The
    owner's end is asked as `shutdown` when it comes first: control sees it first, or finds it already set as it
    decides its own before any pass has seen the end. Each cause is one `robot.stopped`. An owner's end after control's
    own changes nothing and isn't recorded; a lost clock after the run has ended is still recorded under `host.hang`.
    The bus behind `host.bus` is named in the exit and on stderr, not in the event. A take is written robot
    first, then each limb in `LimbName::ALL` order, each one's causes in bit order, all with the pass's stamp, so stops
    taken together aren't in the order they were asked. A cause bit nothing decodes is written as `unknown_cause`.
  - `enable.started`: one per joint of an enable that passed its checks, under its tag. `enable.succeeded` carries the
    tag; `enable.refused` carries the tag, the rule (none for a request that was wrong or came at the wrong time, which
    no rule refused), a reason word, and whichever of joint (with its limb), limb or bus the refusal names.
  - `limb.cleared` and `clear.refused`: per bus, with the limb, the bus, the tag and, refused, a reason word.
  - `scan.started`, `scan.finished` and `scan.refused`, and `set_id.started`, `set_id.succeeded` and `set_id.refused`:
    with the bus, the tag and, refused, a reason word; `unconfirmed` is the one that says a type 7 may have gone. The
    IDs and UIDs are in the reply and the recording's frames.

  Events carry no measured values yet: the operator's message (`Refusal::message`) has them, and the client gets the
  reply itself. Stops a bus thread makes on its own are in its snapshots, not yet on `/event`, except as the cause of the
  stop control carries to the limb's other buses.

Known limits, each failing closed or only delaying a stop by a pass: control decides on the newest snapshots, so a stop
seen on one bus reaches the limb's other buses a control pass later; a limb-mate's view carries no age, so a bus that
missed its tick shows its last one; a bus with no snapshot yet when an enable is taken counts every other host's frame
it later reports as new, refusing the enable; the recording's `Health` fails on write errors only, not on frames the
recorder's ring dropped; a full slow ring is reported as `NoStatus`; a full event ring drops the event, counted in the
file's end marker.

A drive that reboots after its preflight passed runs without a host-loss timeout from its Run until its `canTimeout`
read-back answers, held all the while: about a tick for each drive reading back on its bus, and never past
`safety::ANSWER_WITHIN_NS`. After that read, a reboot drops it out of Run, which `host.mode` stops.
