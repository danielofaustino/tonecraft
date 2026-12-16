# Ampero II Stage: device facts and Phase 0 checklist

What the tone side (`guitartone`, `reamp.py`, `pedal.py`, `irgen.py`) assumes about the pedal, where each fact came from,
and what is still to be measured on your unit. Numbers live in `pedal.py`; anything you measure goes into `pedal.json`
(local, git-ignored) and overrides the default.

Confidence key: **measured** (on this unit, in this repo) · **vendor** (Hotone spec/release notes) · **review** (third-party test) · **guess**.

## Firmware 1.7.0 (2026-07-22)

| Fact | Source | Used by |
|---|---|---|
| Native NAM module, runs NAM **A2** models at A2-Lite size; ~30 NAM slots | vendor | `--strategy nam`, `pedal.NAM_SLOTS` |
| Import: Ampero II desktop **1.5.1+** or Stage mobile **1.2.2+**, "NAM Manage" | vendor | `plan.nam_todo` |
| A1 `.nam` files do not load; old path is `.clo` via Sound Clone (CLONE, 30 slots) | vendor | `pedal.NAM_IMPORT` |
| One NAM model **78%** DSP (measured 2026-12-03, top-right meter on the unit, NAM block alone); NAM + CAB still **78%** (cab ~0%); Green Drive + NAM + Digital Delay S + Small Plate **91%** (all measured 2026-12-03, matching the review) | measured + review | `pedal.DSP_COST` |
| Our SysEx path (`ampero2`) reads/writes patches on V1.7.0; V1.5.1 image differs (7609 vs 7705 bytes) | measured | `apply` firmware guard |
| `.nam` -> `.namb` conversion needs the editor's own library (macOS path in `ampero2.namb`); **no Linux converter** | measured (code) | NAM upload stays in the official editor |

## Audio over USB

| Fact | Source |
|---|---|
| DSP core 24-bit / 44.1 kHz; NAM A2 is trained at 48 kHz (the pedal resamples; quality impact not measured) | vendor |
| USB Audio 2.0 class compliant, 8 in / 8 out, works on PipeWire without a driver | measured |
| Pedal -> PC: 1/2 chain A, 3/4 chain B, 5/6 FX loop return, 7/8 dry input | measured (`pedal.USB_IN`) |
| PC -> pedal: 1/2 main, 3/4..7/8 assignable; reamp uses 3/4 | vendor + measured (`pedal.USB_OUT`) |
| Reamp: chain input source = USB OUT 3/4 (`input-source usb34`), record wet on USB 1/2 and dry on 7/8 | measured (`reamp.Rig`) |
| USB OUT 3/4 reaches the chain ~20 dB hotter than the guitar input does on USB 7 | measured (`reamp.USB_GAIN`) |
| PipeWire varies playback speed for ~12-15 s after a stream starts | measured (`reamp.WARM`) |
| Global EQ does **not** affect USB audio; unit bypass **also** bypasses USB | vendor |
| PipeWire "Surround 7.1" profile reorders channels (3/4 -> FC/LFE, 5/6 -> RL/RR) | measured |

## Factory IRs (York Audio)

**Measured 2026-12-03:** on this unit the York Audio IRs are **User IRs 1-5** ("YA VLUX 210 P10R", "YA PRNC 110 OX 5",
"YA MRSH 412 M20", "YA MRSH 412 M25"), not the factory list. User IRs 6-29 hold "PJ mesa recti" IRs; 30 was empty and now
holds our test IR "V30 412 Fat" (uploaded over USB from Linux, verified). Sound Clone 5 holds "CORY WONG" (same).
USB audio: 8x8, PipeWire default 48 kHz (44.1-192 kHz supported), S32.


The pedal ships with cabinet IRs, some made by **York Audio** (per the owner; the `ampero2` catalog names them only by
speaker/cab, e.g. "V30 4x12", "G12M-C 2x12 Open", "Blue 1x12 Close"). They are already usable as `IR` blocks:
`guitartone cabs` measures their magnitude response by reamp (into the local `cabs.json`), so `match` and `search`
consider them next to the CAB models and your User IRs.

Which of them are York Audio is not in the catalog. Mark them in `pedal.json` as you identify them (the editor or the
manual may name the vendor); `match` then says "IR de York Audio, ja na pedaleira (sem upload)" when it picks one:
```json
{"factory_ir_vendor": {"V30 4x12": "York Audio", "G12M-C 2x12 Open": "York Audio"}}
```
Factory IRs never need an upload, so prefer them over a User IR when `match` reports a tie.

Their audio files are **not** something we copy out or ship:
- there is no known USB command to read an IR back from the pedal (the protocol only lists IR names and uploads);
- they are third-party, licensed content. Same rule as `nams_irs/`: keep any York Audio files you buy or download from
  York Audio locally (git-ignored), never in the repository or a release.

## From the Ampero II Stage manual (technical specifications, p. 90-91)

- DSP 24-bit / 44.1 kHz; USB Audio 2.0, 44.1-192 kHz switching.
- **User IRs: 24-bit / 44.1 kHz mono WAV, 1024 and 2048 points, up to 50.** The "Resolution" knob (0/1) on User IR
  blocks most likely selects 1024 or 2048 (not verified). This settles the IR limits: `irgen` and `ir-convert` produce
  2048 points at 44.1 kHz / 24-bit.
- Input impedance: E.GT 1 MΩ, A.GT 4.7 MΩ, LINE 10 kΩ; XLR 5 kΩ; FX return 100 kΩ.
- **Maximum input level (dBu) is not published for the Stage.** The Ampero II Stomp lists +14.5 dBu max, which ToneCraft
  uses provisionally as the input full scale for NAM input calibration (`pedal.INPUT_FULLSCALE_DBU`). Measure it and
  write `"input_fullscale_dbu"` in `pedal.json`.

## NAM level and input calibration (ToneCraft)

- **Output:** every NAM block gets an Output trim so all captures play at the same volume (median of the 30 measured
  reamp levels in `nams.json`; without measurements, the `loudness` stored in the `.nam`, aiming at -18 dB). Limited to ±12 dB.
  The loudness of the 30 loaded captures spans -10.6 to -29.9 dB, almost 20 dB.
- **Input:** a calibrated capture stores the level its amp was recorded at (`input_level_dbu`). NAM Input =
  Ampero input full scale (dBu) − capture level, so your guitar hits the captured amp the way the original did.
  Uncalibrated captures keep the Input chosen by the measured profile.

## Patches

| Fact | Source |
|---|---|
| 300 patches, 12 slots (2 chains x 6), 5 scenes; native file `.prst` (format undocumented; we use the SysEx image instead) | vendor |
| Reading a patch over SysEx **selects** it (unsaved edits are lost) | measured |
| Scenes: for every knob and every block on/off the patch image holds one byte of "follow" flags, bit n = scene n+1 follows scene 1. On/off flags at 6343 + slot, knob flags at 6355 + 25 x slot + knob | measured 2026-12-16 (on/off: 5214 of 5214 followers equal scene 1; knobs: 25951 equal, 484 differ, all of them Volume) |
| `param` and `powers` change the edit buffer of one scene only; on **save**, every scene that follows scene 1 receives its value and scenes with their own value keep it. `powers` for a follower scene is lost on save | measured 2026-12-16 |
| Changing or removing the model of a slot clears its own-value flags: all 5 scenes follow again | measured 2026-12-16 |
| Volume on the expression pedal: reading a patch returns the pedal position in scene 1 (0 with the heel down) and the stored value in the follower scenes. Saving as is writes the pedal position to all of them, so `apply` sends the stored value first | measured 2026-12-16 (that the pedal is the cause: owner's check on the same day, not logged) |
| A patch named "Empty" can hold content; `apply` checks the 12 slots | measured |
| Chain order we generate: Comp -> Drive -> Amp/NAM -> Cab/IR -> EQ -> Mod -> Delay -> Reverb | design |
| Two strategies: **blocks** (Hotone amp + cab) and **nam** (NAM A2 + cab/IR + Ampero FX) | design |

## Phone app and USB at the same time

Measured 2026-12-03: after importing NAMs with the phone app, the unit stayed in "Previewing patch playback" and a USB
`load` did not clear it; the reamp level came back ~32 dB low while it lasted. Close the app or turn off the phone's
Bluetooth before using `guitartone` (cabs, match, search, uploads).

## MIDI

USB MIDI, 3.5 mm TRS and BT MIDI exist; PC/CC are documented. Parameter-level CC/SysEx is **not** documented by Hotone.
We do not depend on it: parameter changes go through the reverse-engineered SysEx editor protocol
([jpfaria/hotone-ampero-2](https://github.com/jpfaria/hotone-ampero-2)), already verified on V1.7.0 here
(patch write + read-back, live `param` during `audition`). If a future firmware breaks it, the fallback is the dry-run
command list from `apply` (dial it in by hand) and a fresh capture of the editor's traffic (below).

## Phase 0 checklist (run with the pedal connected)

1. `./guitartone device` - firmware, USB MIDI, loaded NAM / CLONE / IR names, PipeWire node rates. Saved to `pedal.json["device"]`.
   - [ ] firmware is V1.7.0 (`nam_firmware_ok: true`)
   - [ ] PipeWire node rate: ______ Hz (44.1 or 48 kHz? the reamp runs at 48 kHz today)
2. `./guitarreel doctor` - pedal, webcam, disk (recording side, unchanged).
3. `./guitartone backup` - all 300 patches to `backups/` before any write.
4. `./guitartone cabs` - measures every CAB and loaded User IR once (~4 min, edit buffer only, nothing saved).
5. DSP cost per block, read off the unit's DSP meter (or the editor). Fill `pedal.json`:
   ```json
   {"dsp_cost": {"NAM": 0.78, "AMP": 0.0, "CAB": 0.0, "IR": 0.0, "DRV": 0.0, "DLY": 0.0, "RVB": 0.0, "MOD": 0.0, "EQ": 0.0, "DYN": 0.0}}
   ```
   - [ ] NAM alone ____ %  - [ ] NAM + CAB ____ %  - [ ] NAM + IR ____ %  - [ ] NAM + DRV + DLY + RVB ____ %
   - [ ] what happens when a block does not fit (refused? silent?) ________
6. IR limits (unpublished). Generate the test matrix and import each through the **official editor**:
   ```bash
   for n in 512 1024 2048 4096; do for r in 44100 48000; do for b in 16 24 32; do
     ./guitartone ir tones/X/plan.json --samples $n --rate $r --bits $b; done; done; done
   ```
   | samples | 44.1k/16 | 44.1k/24 | 44.1k/32f | 48k/16 | 48k/24 | 48k/32f |
   |---|---|---|---|---|---|---|
   | 512  | | | | | | |
   | 1024 | | | | | | |
   | 2048 | | | | | | |
   | 4096 | | | | | | |

   Mark: accepted / truncated / resampled / refused. Our own USB upload (`guitartone ir-upload`) always sends 2048 samples,
   24-bit, 44.1 kHz (that is the editor's wire format in `ampero2.ir`). Record the result in `pedal.json`:
   `{"ir": {"rate": 44100, "samples": 2048, "bits": 24}}`.
   - [ ] User IR "Resolution" knob (0/1): what does it change? ________
   - [ ] number of User IR slots shown by the editor: ____ (`ampero2` assumes 50)
7. NAM import: load one A2 capture through the editor (desktop 1.5.1+ / mobile 1.2.2+) and run `./guitartone device` again.
   - [ ] the name shows under `nams`
   - [ ] an A1 file is refused (expected)
8. `guitartone ir-upload` (**not yet tested on hardware**): dry run first, then `--write` into an **empty** User IR slot only.
   It refuses occupied slots (there is no IR backup over USB) and checks the inventory afterwards.

## Capturing the official editor (only if the SysEx library stops working)

The editor runs on Windows/macOS/iOS/Android, not Linux. Run it in a Windows VM with the pedal passed through, and capture
on the Ubuntu host with `usbmon` + Wireshark (`sudo modprobe usbmon`, filter on the pedal's bus/device). Flows worth
recording, one capture each, with a note of what you clicked: read patch, write patch / `.prst` import, set one parameter,
select slot, **IR upload**, **NAM upload**, CLONE upload. Keep captures out of git (`*.pcapng` holds your presets).
