//! The read-back of `canTimeout` once a drive is in Run (PLAN Open with Joey 21). Preflight proves the drive holds
//! `canTimeout` 1000 when it passes, but a drive that reboots between its preflight and its Enable (while its enable
//! waits for a mate's proof, say) comes back in Reset with every register at its default (`canTimeout` 0, no host-loss
//! timeout) and shows nothing on the bus to say so. Its Enable then puts it in Run with no timeout. Once a drive is in
//! Run, a reboot drops it out of Run, which `host.mode` sees; so one read of `canTimeout` after the sequence ends closes
//! the gap: the enable is answered only once every drive has read back 1000, and any other answer stops the limb.
//!
//! One read, one slow request, answered like a preflight read: a result for another slot or tag is ignored and counted,
//! and every unknown fails closed, since the Enable has gone (an unanswered, late or refused read, or an answer of
//! another kind).

use can::{SlowKind, SlowOutcome, SlowRequest, SlowResult};
use robstride::{CanTimeout, Param, ParamOutcome, ParamValue};

use crate::enable::EnableFailure;
use crate::preflight::ANSWER_WITHIN_NS;
use crate::refusal::Unanswered;

/// What the read-back wants this tick.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum RecheckStep {
    /// Put this request on the drive's bus's slow ring.
    Submit(SlowRequest),
    /// Nothing this tick: the read is in flight.
    Wait,
    /// `canTimeout` read back 1000: the drive keeps its host-loss timeout.
    Passed,
    /// The read failed or read another value: stop the drive's limb.
    Stop(EnableFailure),
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum State {
    Asking { submitted_ns: Option<u64> },
    Passed,
    Failed(EnableFailure),
}

/// One drive's read-back of `canTimeout`, made only from a finished enable sequence ([`crate::Enabling::recheck`]),
/// and stepped by the control thread each tick until it passes or fails. Not `Copy` or `Clone`: a copy could pass twice.
#[derive(Debug, PartialEq, Eq)]
pub struct Recheck {
    /// The drive's slot on its bus.
    slot: usize,
    /// The read's tag.
    tag: u32,
    /// Results handed over that answered no read in flight.
    ignored: u32,
    state: State,
}

impl Recheck {
    /// The tags one read-back puts on its request.
    pub const TAGS: u32 = 1;

    /// For the drive in `slot`, its request tagged `tag`, which no other request on the bus uses while it runs.
    pub(crate) const fn new(slot: usize, tag: u32) -> Self {
        Self {
            slot,
            tag,
            ignored: 0,
            state: State::Asking { submitted_ns: None },
        }
    }

    /// Whether `result` is for this read-back's request, by its slot and tag: control routes it here then.
    #[must_use]
    pub const fn awaits(&self, result: &SlowResult) -> bool {
        result.slot == self.slot && result.tag == self.tag
    }

    /// Results handed to [`Self::answered`] that answered no read in flight. For the log; each was ignored.
    #[must_use]
    pub const fn ignored(&self) -> u32 {
        self.ignored
    }

    /// The next step at `now_ns`: the read to submit, then a wait for its result, which must come within
    /// [`ANSWER_WITHIN_NS`] of its submission.
    pub fn poll(&mut self, now_ns: u64) -> RecheckStep {
        match self.state {
            State::Asking { submitted_ns: None } => {
                self.state = State::Asking {
                    submitted_ns: Some(now_ns),
                };
                RecheckStep::Submit(SlowRequest {
                    tag: self.tag,
                    slot: self.slot,
                    kind: SlowKind::Read(Param::CanTimeout),
                })
            }
            State::Asking {
                submitted_ns: Some(at),
            } if now_ns.saturating_sub(at) > ANSWER_WITHIN_NS => {
                self.fail(EnableFailure::NoCanTimeoutRead {
                    how: Unanswered::TimedOut,
                })
            }
            State::Asking { .. } => RecheckStep::Wait,
            State::Passed => RecheckStep::Passed,
            State::Failed(failure) => RecheckStep::Stop(failure),
        }
    }

    /// A result from the drive's bus, handed over at `now_ns`. Only the read in flight's result counts, by its slot
    /// and tag; any other is ignored and counted ([`Self::ignored`]). One handed over after [`ANSWER_WITHIN_NS`] fails
    /// as [`Unanswered::Late`].
    pub fn answered(&mut self, result: SlowResult, now_ns: u64) {
        let State::Asking {
            submitted_ns: Some(at),
        } = self.state
        else {
            self.ignored = self.ignored.saturating_add(1);
            return;
        };
        if result.slot != self.slot || result.tag != self.tag {
            self.ignored = self.ignored.saturating_add(1);
            return;
        }
        let unanswered = |how| EnableFailure::NoCanTimeoutRead { how };
        self.state = if now_ns.saturating_sub(at) > ANSWER_WITHIN_NS {
            State::Failed(unanswered(Unanswered::Late))
        } else {
            match result.outcome {
                SlowOutcome::Read(ParamOutcome::Read(ParamValue::CanTimeout(read))) => {
                    if read == CanTimeout::RUNTIME {
                        State::Passed
                    } else {
                        State::Failed(EnableFailure::CanTimeoutLost { read })
                    }
                }
                SlowOutcome::Read(ParamOutcome::Refused) => {
                    State::Failed(unanswered(Unanswered::ReadRefused))
                }
                SlowOutcome::TimedOut => State::Failed(unanswered(Unanswered::TimedOut)),
                SlowOutcome::NotSent(unsent) => {
                    State::Failed(unanswered(Unanswered::NotSent(unsent)))
                }
                SlowOutcome::Refused(refusal) => {
                    State::Failed(unanswered(Unanswered::Refused(refusal)))
                }
                SlowOutcome::Read(ParamOutcome::Read(_))
                | SlowOutcome::Identity(_)
                | SlowOutcome::Found { .. }
                | SlowOutcome::Unsure
                | SlowOutcome::WriteAnswered => State::Failed(unanswered(Unanswered::WrongAnswer)),
            }
        };
    }

    fn fail(&mut self, failure: EnableFailure) -> RecheckStep {
        self.state = State::Failed(failure);
        RecheckStep::Stop(failure)
    }
}
