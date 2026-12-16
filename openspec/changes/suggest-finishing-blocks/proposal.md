# Proposal

## Why

A cloned tone gets the amp, cab and echo of the recording, but it sounds unfinished next to a patch the player built: it hisses between phrases, clean parts jump in volume, and the low end is loose. Of the 13 patches at the end of the player's bank (A57-5 to A60-5), 13 have a noise gate and 10 have a compressor; of 13 clones made so far, 2 have a gate and 1 has a compressor. Today the app only prints a line saying that a gate is recommended and was not added, and the player has to know what to add, where, and how to set it.

## What Changes

- After a clone, the tone room opens a **"Dar acabamento"** panel listing what would complete this tone. Each item says in plain words what it does to the sound, why it is suggested for this clone, where it goes in the chain and how much DSP it takes.
- Items, split into "Recomendados" and "Opcionais" according to how distorted the cloned guitar is:
  - **Noise gate**, set from the noise of the player's own guitar
  - **Compressor**, gentle, for clean and crunch tones
  - **Low and high cuts** on the cab or IR already in the chain
  - **Short reverb**, when the recording did not show one
  - **Solo boost**, added switched off, ready for a footswitch
- One click adds an item; "Adicionar os recomendados" adds the whole group. The result goes to the other version (A or B), so the clone as it came stays one key away.
- A one-time gate calibration on the pedal, so a gate never goes in with a factory threshold. On 2026-12-03 a factory threshold cut the notes and took the distance to the recording from 6.7 to 13.2 dB.

### Out of scope

- Adding anything without a click, or writing anything to the pedal: saving stays a separate step.
- Chorus, phaser, wah and other effects that are a matter of style and that cloning cannot detect.
- A limiter: the project's rule is that it only goes in when asked for.
- Assigning footswitches, or using scenes to turn the boost on.
- Suggestions for patches opened from the pedal or built from scratch.
- Making cloning itself faster (a separate change).

## Capabilities

### New Capabilities

- `tone-finishing`: suggests, explains and adds the blocks and settings that complete a cloned tone, including how the noise gate threshold is obtained.

### Modified Capabilities

None.

## Impact

- `dynamics.py`: the gate and compressor rules become part of a suggestion list; `guitartone`: new gate calibration command, and cloning stores the suggestions in the tone plan.
- `guitarreel-ui`, `ui/room.js`, `ui/room.css`: the panel, adding items to the other version, and the calibration and noise measurements.
- `pedal.json` (local, not published) gains the gate calibration. Tones cloned before this change get suggestions computed when they are opened.
- No new dependencies. The pedal is used for the calibration and for listening live; nothing is saved on it.
