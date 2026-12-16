/* ToneCraft · Learn: the English version of ui/learn.js, with the same lessons, in the same order and with the same blocks.
   "Measured" = measured on the author's unit (firmware 1.7.0, Dec/2026). The rest is general practice: a starting point, not a rule. */
const LESSONS_EN = [
  {
    id: 'ordem', title: 'The order of effects', tags: ['ao vivo', 'gravação'], body: [
      ['p', 'Order changes the sound as much as settings do. This is the classic chain, the one ToneCraft builds by itself:'],
      ['chain', ['Gate / Compressor', 'Wah', 'Drive', 'Amp or NAM', 'Cab or IR', 'EQ', 'Modulation', 'Delay', 'Reverb']],
      ['ul', [
        'Gate at the start: cuts the hiss of the guitar before the drive and the amp make it louder.',
        'Compressor before the drive: controls the dynamics on clean and funk tones. High gain almost never needs it: the gain already compresses.',
        'Drive before the amp: pushes the amp, like a real pedal in front of an amplifier.',
        'Cab or IR right after the amp: this is the "speaker + microphone". Without it, straight into a line input, the sound is harsh.',
        'Delay and reverb at the end: that way the repeats come out clean, not distorted by the amp.',
      ]],
      ['tip', 'The Ampero II Stage has 12 blocks per patch (2 chains of 6) and 5 scenes.'],
    ]
  },
  {
    id: 'ganho', title: 'Gain, hiss and noise gate', tags: ['ao vivo', 'gravação'], body: [
      ['p', 'Hiss is normal with high gain: the amp makes the noise from the guitar and cables louder along with the notes. The answer is not less gain; it is choosing where the gain comes from.'],
      ['ul', [
        'Split the gain: a bit on the drive, a bit on the amp. Too much total gain only adds hiss and compression.',
        'On a NAM, the Input knob plays the role of gain: −6 dB usually cleans it up a lot without losing character.',
        'The gate should open a few dB above the hiss of YOUR guitar and well below the level you play at, so it does not cut the sustain or the end of the notes.',
        'Test the gate by playing a long note and letting it die: if it "suddenly disappears", the threshold is too high.',
      ]],
      ['measured', 'Measured: with the gate at its factory setting, the tone ended up less like the original recording (the notes were cut). That is why ToneCraft only adds a gate after calibrating it.'],
    ]
  },
  {
    id: 'nam', title: 'NAM, Hotone amps and Sound Clone', tags: ['ao vivo', 'gravação'], body: [
      ['p', 'All three reproduce an amplifier, with different cost and flexibility.'],
      ['ul', [
        'Hotone amp: light on DSP, and every knob works like on the real amp. Great for tweaking live.',
        'NAM (A2, firmware 1.7.0): a very faithful "photo" of a real amp at one specific setting. The knobs are limited to Input, Output and EQ.',
        'Sound Clone (.clo): captures in the Hotone format, lighter than NAM.',
        '"Full rig" capture (amp + cab): do not add a cab/IR after it, or you get two cabs and a dull sound.',
        '"Amp only" capture: needs a cab or IR after it.',
      ]],
      ['measured', 'Measured: one NAM takes 78% of the DSP. NAM + cab is still 78%; NAM + drive + delay + reverb goes to 91%.'],
    ]
  },
  {
    id: 'ir', title: 'Cab and IR', tags: ['ao vivo', 'gravação'], body: [
      ['p', 'An IR is the "fingerprint" of a cab + microphone. It defines much of the lows, mids and brightness you hear.'],
      ['ul', [
        'Going direct (mixer, PA, interface, headphones), always use a cab or IR.',
        'Into a real guitar amp (input or return), remove the cab: the real speaker already does that job.',
        '"Dark", "Fat" and "Balanced" versions of the same IR change the microphone: start with Balanced and adjust.',
        'V30 sounds mid-forward and aggressive (rock and metal); Greenback is more vintage; Creamback sits between the two.',
      ]],
      ['measured', 'Measured: the Ampero uses IRs of 2048 samples at 44.1 kHz. ToneCraft converts any WAV to that format; trimming a 500 ms IR keeps more than 99.9% of its energy.'],
    ]
  },
  {
    id: 'eq', title: 'EQ for the stage × for recording', tags: ['ao vivo', 'gravação'], body: [
      ['p', 'The same tone sounds different in headphones, on a PA speaker and in a mix. Adjust it for where it is going.'],
      ['ul', [
        'Live, cut the lows below ~80–100 Hz: the PA and the bass player will thank you, and the guitar gets more defined.',
        'To cut through the band, the 1.5–3 kHz range matters more than the lows.',
        'When recording, leave room for the bass and the vocals: the guitar can sound thin on its own and still fit in the mix.',
        'Volume fools you: a quieter sound seems thinner and short on lows. Always compare at the same volume.',
      ]],
      ['measured', 'Measured: the recording seemed "worse" than the headphones only because the laptop volume was at 30%. At the same loudness, it was the same sound.'],
    ]
  },
  {
    id: 'cenas', title: 'Scenes and footswitches live', tags: ['ao vivo'], body: [
      ['p', 'Each patch has 5 scenes. A scene turns blocks on and off and changes knobs without changing patches, so without the "gap" in the sound that a patch change makes.'],
      ['ul', [
        'Use one patch per song, and scenes for rhythm, solo and clean.',
        'In the solo scene, raise the volume (Output) and the delay a little instead of adding gain.',
        'Turn on "trail" on the delay and the reverb so the repeats are not cut when you change scenes.',
      ]],
      ['tip', 'In ToneCraft, editing the patch over USB only works in scene 1; it goes back to it by itself.'],
    ]
  },
  {
    id: 'dsp', title: 'DSP budget', tags: ['ao vivo', 'gravação'], body: [
      ['p', 'Each block uses part of the processor. The percentage is in the top right corner of the Ampero screen.'],
      ['measured', 'Measured: NAM 78%, cab ~0%, drive + delay + reverb together 13%.'],
      ['ul', [
        'With a NAM there is ~20% left: enough for a drive, an EQ, a delay and a reverb.',
        'If space runs out, ToneCraft removes the modulation first, then the compressor, the reverb and the EQ. The gate is the last one to go.',
      ]],
    ]
  },
  {
    id: 'saidas', title: 'Levels, outputs and USB', tags: ['ao vivo', 'gravação'], body: [
      ['ul', [
        'For the PA, use the balanced output (XLR) at line level. For a guitar amp, use instrument level.',
        'In mono, use the L/MONO output: stereo effects are summed.',
        'The Ampero global EQ does not affect USB: what goes to the computer is taken before it.',
        'REC LEVEL (Global › USB Audio) sets the recorded level. Aim for peaks between −12 and −6 dB on the meter.',
        'Leave the volume of the "Ampero" output at 100% on the computer and control the volume with the knob on the pedal.',
      ]],
      ['measured', 'Measured: REC LEVEL 1/2 was at −12 dB and the recorded guitar never went above −28 dB. 0 dB still leaves headroom.'],
    ]
  },
  {
    id: 'gravar', title: 'Recording with later in mind', tags: ['gravação'], body: [
      ['p', 'ToneCraft records the sound with effects (USB 1/2) and the dry guitar signal (USB 7/8) at the same time.'],
      ['ul', [
        'With the dry signal you can redo the tone later (reamp) without playing again.',
        'Your dry signal is what "Get closer to the recording" uses to compare and adjust cab, EQ and NAM.',
        'Record a few seconds of silence at the start: ToneCraft uses it to measure the hiss and calibrate the gate.',
      ]],
    ]
  },
  {
    id: 'ambiente', title: 'Delay and reverb on stage', tags: ['ao vivo'], body: [
      ['ul', [
        'The room already adds reverb: live, use less mix than when recording.',
        'A delay in time with the song (tap tempo) sounds cleaner than a random time.',
        'A delay with a low mix and few repeats fattens the solo without getting muddy.',
      ]],
    ]
  },
];
if (EN_ON) window.LESSONS = LESSONS_EN;
