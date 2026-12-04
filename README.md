# ToneCraft: Ampero II Stage on Linux (tone, record, film, publish)

    ./tonecraft                          # opens the app in its own window (starts the local server if needed)
    ./install-desktop.sh                 # adds ToneCraft to the Ubuntu app menu (remove: ~/.local/share/applications/tonecraft.desktop)

The app (sidebar): Criar (Música → Timbre → Gravar → Finalizar), Pedaleira (NAM Manager, IR e Sound Clone, Patches,
Ampero II Stage info), Guitarras (pick your guitar type from drawings) and Aprender (tone lessons for live and recording).
Under the hood it is still `guitarreel-ui` (local server on 127.0.0.1) + the `guitarreel` and `guitartone` CLIs below.

## Command line (formerly "guitarreel")

Unofficial Linux tools for the **Hotone Ampero II Stage**: record guitar + backing track + webcam in sync,
render a vertical 1080x1920 video (Shorts / Reels / TikTok), and draft a pedal patch from a recording.
Not affiliated with or endorsed by Hotone. "Hotone" and "Ampero" are trademarks of their owner.

    ./setup.sh
    ./guitarreel-ui                      # local web app (127.0.0.1): YouTube search, live 9:16 preview, record, mix, patch
    ./guitarreel doctor                  # checks pedal, webcam, disk
    ./guitarreel track FILE_or_URL       # backing -> tracks/*.wav (use audio you have the right to use)
    ./guitarreel rec tracks/X.wav        # 8 pedal channels + backing + webcam
    ./guitarreel render --layout crop    # or: blur, rot-cw, rot-ccw
    ./guitarreel stems                   # aligned wavs for Ardour; then: render --mix mix.wav
    ./guitarreel calibrate               # round-trip latency (cable FX SEND -> RETURN)

    ./guitartone analyze FILE_or_URL --start 30 --end 75
    ./guitartone backup                                      # reads all 300 patches (it selects each one)
    ./guitartone apply tones/X/plan.json A58-3 NAME          # dry run
    ./guitartone apply tones/X/plan.json A58-3 NAME --write  # writes

    ./guitartone cabs                                        # measures every CAB/IR once (~4 min, edit buffer only, nothing saved)
    ./guitartone match tones/X/plan.json --take takes/T      # picks CAB or IR + EQ by re-amping your dry take

    ./guitartone device                                      # Phase 0 checks: firmware, loaded NAM/IR, USB rate (docs/device.md)
    ./guitartone analyze FILE --strategy nam                 # NAM A2 model loaded on the pedal + cab/IR + Ampero FX
    ./guitartone nam-slot tones/X/plan.json 5                # point the plan's NAM block at NAM Slot 5
    ./guitartone search tones/X/plan.json --take takes/T --nam   # loaded NAM models compete with Hotone amps by reamp
    ./guitartone ir tones/X/plan.json                        # custom IR (44.1 kHz/2048/24-bit) = matched cab + EQ + residual
    ./guitartone ir-upload tones/X/custom_ir_44.1k_2048_24b.wav 7          # dry run; --write sends to an EMPTY User IR

Firmware 1.7.0 adds a native NAM module (A2 models only, ~78% DSP for one model). Plans carry a DSP estimate
(`plan.dsp`) and drop optional blocks (EQ first) when it would not fit. We cannot train a NAM model from a recording
(there is no DI): `--strategy nam` picks the closest loaded capture by amp family, and the IR/EQ/effects correct around it.
`.nam` files are imported with the official editor (desktop 1.5.1+ / mobile 1.2.2+); there is no Linux converter.
Every estimate in `plan.json` carries a confidence (0..1). Device facts and what is still unmeasured: [docs/device.md](docs/device.md).

Reamp notes: PipeWire varies playback speed for ~12 s after a stream starts (so we warm up and average power);
USB OUT 3/4 reaches the chain 20 dB hotter than the guitar input does on USB 7. `cabs` refuses to save if a re-measure
differs by more than 1.5 dB. Distance compares tonal balance only (100 Hz-6 kHz). Guitar profiles live in `guitars.json`.

## Status (2026-11-25, one pedal, firmware V1.7.0, Ubuntu 26.04)

| Part | Status |
|---|---|
| Patch write over USB on Linux | one patch written, read back and compared (models + knobs + name); 8 other patches re-read byte-identical |
| Full read of 300 patches | works, size and index validated |
| Capture, A/V sync, render | one real 20 s take (guitar + browser backing + webcam); both guide tracks agree within 1 ms; lip/hand sync not judged by eye |
| Web UI | download, record with live preview, cancel, render and patch dry run driven by a scripted Chrome; patch write and calibrate not exercised from the UI; Firefox not tested |
| `calibrate` (guitar vs backing latency) | not tested |
| Gain / delay estimator | validated on synthetic guitar only (`tests/validate_estimator.py`); one real song run, not judged by ear |
| NAM strategy, DSP budget, custom IR | synthetic tests only (`tests/validate_effects.py`); DSP costs other than NAM are guesses; `ir-upload --write` never run on hardware |

It does **not** recover the exact effect chain: it estimates gain class and delay and suggests amp (or a loaded NAM model) and cab.
Modulation, wah, reverb, mic/IR and EQ are not estimated.

## Things we measured that you may need

- PipeWire's "Surround 7.1" profile reorders the pedal's channels: USB 3/4 show up as FC/LFE and 5/6 as RL/RR.
- USB 1/2 = chain A, 3/4 = chain B, 5/6 = FX return, 7/8 = dry input.
- Reading a patch over SysEx also **selects** it: unsaved edits are lost.
- A patch named "Empty" can hold content. `apply` checks the 12 slots, not the name.
- A dump can return a late 8-byte frame; validate size (7705) and index.
- Firmware V1.5.1 uses a different image (7609 bytes); `apply --write` refuses anything but V1.7.0 unless you pass `--force-firmware` (untested, do not).

## Safety

`apply` without `--write` sends nothing. With it: firmware check, backup of the target, content check, read-back.
Wrong ids or values can hang the pedal until a power cycle. Make an official Hotone backup first. Use at your own risk.

## Credits and licences

Our code is MIT. Nothing below is bundled; `setup.sh` fetches it.
Protocol: [jpfaria/hotone-ampero-2](https://github.com/jpfaria/hotone-ampero-2) (MIT), see also
[dtnprt/ampero2-com-re](https://github.com/dtnprt/ampero2-com-re) (MIT). Separation: Demucs (code MIT; the licence of the
`htdemucs_6s` **weights** is disputed, check before commercial use). yt-dlp (Unlicense), ffmpeg, PipeWire, Ardour.
No Hotone firmware, presets, IRs or manuals, and no third-party audio, are included.
