# Changelog

Notable changes to ToneCraft, newest first. Format based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Earlier history is in the git log.

## [Unreleased]

### Added

- Favorite patches: a star on each patch and a Favorites filter in the patch list and the open dialog. Kept on the computer; nothing is written to the pedal.
- OpenSpec: new features start as a proposal in `openspec/`.

### Changed

- The "from the recording" panel says when cabs and IRs were measured and asks for a new measurement only if the IRs on the pedal changed.
- Turning a block on or off in the tone room sends one command instead of up to five.
- Unexpected server errors show their message on screen instead of "Failed to fetch".

### Fixed

- The live camera and the guitar and backing waveforms are drawn again. The tone room had replaced both drawing functions with its own of the same name.
- Saving a patch no longer stores the expression pedal position as its volume.
- Scenes: the app now knows which scenes follow scene 1 and which keep their own value, and says so before saving.
- YouTube search and download work again after the project folder is moved.
