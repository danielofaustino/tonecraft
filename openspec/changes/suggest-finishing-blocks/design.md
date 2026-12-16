# Design

## Context

See proposal.md for the motivation. What exists today:

- `dynamics.py` already has rules for a gate (crunch and drive), a compressor (only clean recordings that measure as compressed) and a limiter (only when asked), plus a priority order for when DSP runs out. `build_plan` applies them while cloning.
- The gate rule needs `pedal.json["gate_cal"]`. Nothing creates it: the `gate-cal` command the messages mention was never written, so no new clone gets a gate.
- The tone room already has versions A and B, undo, live edits that send only the differences, and the pattern of a result landing in the other version (fine tuning).

**Measured on the pedal**
- NAM alone takes 78% DSP; NAM with drive, delay and reverb takes 91%; a cab adds nothing to a NAM (2026-12-03).
- Smooth Gate with its factory threshold cut notes: level variation 11 dB against 2.4 in the reference (2026-12-03).
- One live edit takes about 0.7 s from the command line (2026-12-16).

**From the model catalog, not measured**
- Cabs and IRs have a low cut from 19 to 2000 and a high cut from 2000 to 20001; the defaults, 19 and 20001, are the open positions. The high cut is called "Hi Cut" on cabs and "High Cut" on IRs.

**Assumed**
- A dynamics block takes about 3% DSP and an extra reverb about 5%. Neither was measured alone.
- The gate threshold follows the knob in a repeatable way, so a few points are enough to interpolate.
- The cut frequencies and compressor settings below are common studio practice, not taken from the recordings.

## Goals / Non-Goals

**Goals:**
- One list of suggestions, computed by testable functions that do not need the pedal.
- Reuse versions A and B, undo and live edits as they are.

**Non-Goals:**
- Learning from the player's patches. They justify the feature; the rules stay fixed and readable.
- Tuning the suggested blocks by re-amping.

## Decisions

### Suggestions are computed when the tone opens, not stored while cloning
`dynamics.suggest(plan, noise, calibration)` returns a list of items: kind, group, text, blocks or knob changes, place, DSP cost, and what is missing if it cannot be added yet. The server returns it for a tone on request. Older clones work with no migration, and a new calibration or take changes the answer right away.
*Alternative:* store the list in the plan while cloning. Rejected: it goes stale as soon as the chain is edited.

### Cloning stops adding a gate and a compressor by itself
The clone stays what was measured in the recording and everything else is a suggestion, so version A is always a faithful clone. The existing rule for recordings that measure as compressed becomes the reason shown on the compressor item.
*Alternative:* keep adding them while cloning. Rejected: the player could not hear the difference, and the same item would appear in two places.

### Cuts go on the cab, at 80 Hz and 8 kHz
Free in DSP and slots. The matching step compares the tone with the recording between 100 Hz and 6 kHz, so cuts outside that range do not undo it.
*Alternative:* a separate EQ block. Rejected: costs a slot and DSP for the same result.

### Compressor: Comprosso, low Sustain (about 25)
It is the compressor most used in the player's own patches. The Blue Sustainer rule stays for recordings that measure as compressed, with the Sustain computed from the recording.

### Gate: existing choice of model, first in the chain, new calibration
Smooth Gate for clean and crunch, AI Gate for drive. It is the first block: the calibration and the noise reading are both of the dry signal, and a compressor in front would raise the noise and make the threshold wrong. The player's patches use both orders. `guitartone gate-cal` plays a tone that falls slowly in level through each gate at about six threshold positions and notes the level at which it closes. Estimated at 8 listens of 5 s per model, about 90 s for both; the real time is measured in the tasks. It runs in the buffer of an empty slot, like the other measurements, and checks one position twice before storing.
*Alternative:* let the player set the threshold by ear. Rejected as the default because it is the step that went wrong before; the knob stays editable.

### Where the noise level comes from
The newest recording in which the player actually played: a take, or the short recording defined in the change `record-guitar-on-the-spot` (3 s still, then playing). Without one, the panel opens that same short recording.

### Adding writes to the other version
Same path as a fine tuning result. The finished version is remembered for the session, so a second item joins it instead of starting from the clone again.

## Risks / Trade-offs

- [Estimated DSP is wrong and the pedal refuses a block] → The save step already reads the patch back and reports it; measure one gate and one compressor on the pedal and store the real costs.
- [The gate still cuts quiet endings] → Threshold capped 30 dB below playing level, and a trial on the real pedal with sustained notes before this is considered done.
- [A second guitar is noisier than the one in the last take] → The item names the take it used and offers to measure again.
- [The panel gets in the way] → It opens by itself only once per clone.
- [Clones that used to get a compressor no longer do] → It appears as recommended, with the same settings.
