# Changelog

Notable changes to ToneCraft, newest first. Format based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Earlier history is in the git log.

## [Unreleased]

### Added

- The app in English. The first run follows the browser (Portuguese, or English for any other language) and Settings has "Idioma · Language" to change it; versions A and B, what is playing on the pedal and a running task are kept. Existing installations stay in Portuguese. Not used with the real pedal yet.
- Number fields accept both a comma and a point ("2,5" and "2.5").
- Website in `site/`: one page in Portuguese and English, with demos recorded from the app running on a simulated pedal, in the language of each page.
- "Dar acabamento" panel: after cloning, suggests a noise gate, compressor, low and high cuts, reverb and a solo boost, with the reason, place and DSP cost of each. Items go to the other version (A or B). Not run on the real pedal yet.
- `guitartone gate-cal` measures once where each noise gate closes, so its threshold is set from the player's own noise and playing level.
- `guitarreel play` records 15 s of guitar only, for the measurements.
- Favorite patches: a star on each patch and a Favorites filter in the patch list and the open dialog. Kept on the computer; nothing is written to the pedal.
- OpenSpec: new features start as a proposal in `openspec/`.

### Changed

- Getting closer to the recording (fine tuning, amp search, cab and EQ) asks the player to play at that moment instead of needing a take recorded before. Earlier recordings can be reused.
- Cloning no longer adds a noise gate or a compressor by itself; they are suggestions now.
- The "from the recording" panel says when cabs and IRs were measured and asks for a new measurement only if the IRs on the pedal changed.
- Turning a block on or off in the tone room sends one command instead of up to five.
- Unexpected server errors show their message on screen instead of "Failed to fetch".

### Fixed

- The live camera and the guitar and backing waveforms are drawn again. The tone room had replaced both drawing functions with its own of the same name.
- Saving a patch no longer stores the expression pedal position as its volume.
- Scenes: the app now knows which scenes follow scene 1 and which keep their own value, and says so before saving.
- YouTube search and download work again after the project folder is moved.
