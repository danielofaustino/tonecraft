# guitarreel — Ampero II Stage on Linux: record, film, publish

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

It does **not** recover the exact effect chain: it estimates gain class and delay and suggests amp/cab.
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
