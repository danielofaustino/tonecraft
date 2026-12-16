# Tasks

## 1. Short recording

- [x] 1.1 Add `guitarreel play`, which records the dry guitar into a tone folder, reports progress, and replaces the earlier recording only if the new one is good; verify in `tests/validate_room.py` with synthetic signals: good, silent, short and clipped
- [x] 1.2 Add the route to record and let `tone/tune`, `tone/search` and `tone/match` use it; verify that a tone without a recording and an invalid name are refused with a readable message

## 2. Dialog

- [x] 2.1 Build the dialog: original guitar, record button, still and playing parts, level, earlier recordings; verify in the browser with a simulated pedal
- [x] 2.2 Use it for the three actions and remove the take list from the panel; verify each one starts its measurement after the recording, and that closing starts nothing
- [x] 2.3 Update the README and CHANGELOG.md; verify against what is on screen

## 3. On the real pedal

- [ ] 3.1 Record on the real Ampero with the player and run one "Chegar mais perto da gravação" from start to end
