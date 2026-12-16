# Tasks

## 1. Suggestion rules

- [x] 1.1 Add `dynamics.suggest()` with groups by gain class, skipping what the chain already has; verify with cases for clean, crunch, drive and already-present blocks in `tests/validate_effects.py`
- [x] 1.2 Add the cuts as knob changes on the cab or IR, only when the cuts are open; verify with cases for cab, User IR, cuts already set and NAM without a cab
- [x] 1.3 Apply the 12-block and DSP limits with the priority cuts, gate, compressor; verify with a NAM chain at 91% and a chain of 12 blocks
- [x] 1.4 Make cloning stop adding the gate and the compressor by itself; verify that a compressed clean recording yields no DYN block and a recommended compressor with the computed Sustain

## 2. Gate calibration

- [x] 2.1 Add `guitartone gate-cal`, running in the buffer of an empty slot and storing `gate_cal` only when a repeated position agrees; verify with a simulated gate that the stored curve matches the known thresholds and that a disagreeing repeat stores nothing
- [x] 2.2 Read noise and playing level from the dry USB channel when there is no take; verify with a synthetic signal of known levels
- [x] 2.3 Refuse a gate when no safe threshold exists; verify with noise 25 dB below the playing level
- [ ] 2.4 Run the calibration on the real Ampero, record the time and the curves in `docs/device.md`, and confirm the selected patch and its content are unchanged afterwards

## 3. Panel in the tone room

- [x] 3.1 Add the server routes for the suggestions, the calibration and the live noise reading; verify invalid tones and an unplugged pedal return a readable message in `tests/validate_room.py`
- [x] 3.2 Build the "Dar acabamento" panel with the two groups, texts, places and DSP cost; verify in the browser with the simulated pedal that it opens by itself once for a new clone and not for pedal patches
- [x] 3.3 Add one item or the recommended group to the other version, asking before replacing the player's adjustments; verify in the browser that the first version is unchanged and that undo works
- [ ] 3.4 Add the solo boost switched off; verify the live edit does not change the output level
- [x] 3.5 Describe the panel in the README, with a screenshot, and add the CHANGELOG.md entry; verify both against what is on screen

## 4. On the real pedal

- [ ] 4.1 Clone one clean and one distorted song, add the recommended items live, save to an empty slot and confirm the read-back matches
- [ ] 4.2 Play long sustained notes and silences through the gate on both tones; verify endings are not cut and the hiss stops
- [ ] 4.3 Read the DSP on the pedal's screen with one gate and with one compressor, and replace the estimates in `pedal.json` and `docs/device.md`
