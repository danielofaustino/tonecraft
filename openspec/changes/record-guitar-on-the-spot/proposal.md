# Proposal

## Why

Getting closer to the recording compares the cloned guitar with the player's own dry signal, so it needs the player to have played something similar. Today that means leaving the tone room, recording a video take, coming back and picking it from a list by date and time. With no take the button is just disabled. The player asked for the app to request the performance at that moment.

## What Changes

- "Chegar mais perto da gravação", "Procurar amp, ganho, caixa e EQ" and "Só caixa e EQ" open a small dialog that lets the player hear the original guitar and records the player on the spot: 3 s with the hands still, then 12 s playing. The measurement starts by itself afterwards.
- It records sound only. No webcam, and nothing appears in "Finalizar".
- The recording is kept with the tone, so a second attempt can reuse it. Takes already recorded can still be chosen.
- The same recording gives the noise gate its noise level (change `suggest-finishing-blocks`).
- The take list in the "Da gravação" panel goes away: the dialog replaces it.

### Out of scope

- Making the measurements themselves faster (still about 2 to 4 minutes).
- Checking whether what was played resembles the song.
- The "Medir com" list used by fine tuning by words, which also accepts a test signal.

## Capabilities

### New Capabilities

- `guitar-capture`: records the player's dry guitar on request, for the measurements that need it.

### Modified Capabilities

None.

## Impact

- `guitarreel`: new command for the short recording; `guitarreel-ui`: route to record it and to use it in the measurements; `ui/room.js`, `ui/index.html`: the dialog.
- Files: `tones/<tone>/toque/`, about 30 MB per tone, replaced at each recording and never published.
