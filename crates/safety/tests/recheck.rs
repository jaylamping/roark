//! The read-back of `canTimeout` once a drive is in Run (PLAN Open with Joey 21), stepped against the results its bus
//! would hand back.

#[expect(dead_code, reason = "each test file uses some of the shared helpers")]
mod common;

use can::{SlowKind, SlowOutcome, SlowRefusal, SlowRequest, SlowResult, Unsent};
use common::enable::{MIT, PERIOD, to_mit, with_status};
use common::{echoed, shown};
use robstride::{CanTimeout, Mode, Param, ParamOutcome, ParamValue, Volts};
use safety::{
    ANSWER_WITHIN_NS, EnableFailure, Enabling, Next, Recheck, RecheckStep, RuleId, Unanswered,
};

/// The sequence for the fixture's first joint, carried to [`Next::Enabled`] at the returned time.
fn enabled(t0: u64) -> (Enabling, u64) {
    let (mut enabling, run, mit_at) = to_mit(t0);
    let answered = echoed(with_status(run, Mode::Run, mit_at + 20), MIT, mit_at + 10);
    let at = mit_at + PERIOD;
    assert_eq!(enabling.step(shown(&answered).seen(), 4, at), Next::Enabled);
    (enabling, at)
}

/// A read-back with its request submitted at `at`.
#[expect(
    clippy::unwrap_used,
    clippy::panic,
    reason = "test helper: an enabled sequence gives a read-back, which submits its read first"
)]
fn asked(at: u64) -> (Recheck, SlowRequest) {
    let (enabling, _) = enabled(at - 10 * PERIOD);
    let mut recheck = enabling.recheck(7).unwrap();
    match recheck.poll(at) {
        RecheckStep::Submit(request) => (recheck, request),
        step => panic!("{step:?}"),
    }
}

/// `request`'s result with `outcome`.
const fn result(request: SlowRequest, outcome: SlowOutcome) -> SlowResult {
    SlowResult {
        tag: request.tag,
        slot: request.slot,
        outcome,
    }
}

/// Guards: safety - `drive.can_timeout`, read once more after Run (PLAN Open with Joey 21): a drive in Run passes only by
/// reading `canTimeout` back as 1000; another value (it rebooted since preflight, so every register is back at its
/// default), no answer within a second, or a late, refused, unsent or wrong-kind answer stops its limb under
/// `drive.can_timeout`. A read-back is made only from a finished sequence, and a result for another slot or tag never
/// answers it.
#[test]
fn a_drive_in_run_passes_only_by_reading_can_timeout_back_as_1000() {
    let t0 = 100 * PERIOD;
    let (mid, _, _) = to_mit(t0);
    assert_eq!(
        mid.recheck(7),
        None,
        "no read-back before the sequence ends"
    );

    let at = 400 * PERIOD;
    let (mut recheck, request) = asked(at);
    assert_eq!(
        request,
        SlowRequest {
            tag: 7,
            slot: 0,
            kind: SlowKind::Read(Param::CanTimeout),
        }
    );
    assert_eq!(recheck.poll(at + PERIOD), RecheckStep::Wait);
    let lost = |outcome| result(request, outcome);
    let mut other = lost(SlowOutcome::Read(ParamOutcome::Read(
        ParamValue::CanTimeout(CanTimeout::OFF),
    )));
    other.tag = 8;
    assert!(!recheck.awaits(&other));
    recheck.answered(other, at + PERIOD);
    other.tag = 7;
    other.slot = 1;
    recheck.answered(other, at + PERIOD);
    assert_eq!(recheck.ignored(), 2);
    assert_eq!(
        recheck.poll(at + 2 * PERIOD),
        RecheckStep::Wait,
        "a stray answers nothing"
    );

    let no_read = |how| RecheckStep::Stop(EnableFailure::NoCanTimeoutRead { how });
    for (outcome, after, expected) in outcomes() {
        let (mut recheck, request) = asked(at);
        recheck.answered(result(request, outcome), at + after);
        assert_eq!(
            recheck.poll(at + after),
            expected,
            "{outcome:?} after {after} ns"
        );
        assert_eq!(
            recheck.poll(at + after + PERIOD),
            expected,
            "{outcome:?}: it stays"
        );
        if let RecheckStep::Stop(failure) = expected {
            assert_eq!(failure.rule(), RuleId::DriveCanTimeout, "{failure:?}");
        }
    }

    let (mut silent, _) = asked(at);
    assert_eq!(silent.poll(at + ANSWER_WITHIN_NS), RecheckStep::Wait);
    assert_eq!(
        silent.poll(at + ANSWER_WITHIN_NS + 1),
        no_read(Unanswered::TimedOut),
        "no result within a second"
    );
}

/// Each result the read-back can be handed, how long after its submission, and the step it gives.
#[expect(clippy::unwrap_used, reason = "24 V is a valid reading")]
fn outcomes() -> [(SlowOutcome, u64, RecheckStep); 9] {
    let read = |value| SlowOutcome::Read(ParamOutcome::Read(value));
    let no_read = |how| RecheckStep::Stop(EnableFailure::NoCanTimeoutRead { how });
    [
        (
            read(ParamValue::CanTimeout(CanTimeout::RUNTIME)),
            PERIOD,
            RecheckStep::Passed,
        ),
        (
            read(ParamValue::CanTimeout(CanTimeout::OFF)),
            PERIOD,
            RecheckStep::Stop(EnableFailure::CanTimeoutLost {
                read: CanTimeout::OFF,
            }),
        ),
        (
            read(ParamValue::CanTimeout(CanTimeout::RUNTIME)),
            ANSWER_WITHIN_NS + 1,
            no_read(Unanswered::Late),
        ),
        (
            SlowOutcome::Read(ParamOutcome::Refused),
            PERIOD,
            no_read(Unanswered::ReadRefused),
        ),
        (SlowOutcome::TimedOut, PERIOD, no_read(Unanswered::TimedOut)),
        (
            SlowOutcome::NotSent(Unsent::Expired),
            PERIOD,
            no_read(Unanswered::NotSent(Unsent::Expired)),
        ),
        (
            SlowOutcome::Refused(SlowRefusal::LimbStopped),
            PERIOD,
            no_read(Unanswered::Refused(SlowRefusal::LimbStopped)),
        ),
        (
            SlowOutcome::WriteAnswered,
            PERIOD,
            no_read(Unanswered::WrongAnswer),
        ),
        (
            read(ParamValue::Volts(Volts::new(24.0).unwrap())),
            PERIOD,
            no_read(Unanswered::WrongAnswer),
        ),
    ]
}
