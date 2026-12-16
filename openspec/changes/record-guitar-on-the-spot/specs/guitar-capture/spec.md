# Spec Delta

## Purpose

Lets the player record a short piece of their own guitar exactly when a measurement needs it, without leaving the tone room.

## ADDED Requirements

### Requirement: Recording is requested when needed
Every action that compares the tone with the recording SHALL ask the player to play at that moment, and SHALL start by itself once the recording is good.

#### Scenario: Getting closer to the recording
- **WHEN** the player clicks "Chegar mais perto da gravação"
- **THEN** a dialog lets them hear the original guitar and record themselves, and the measurement starts when the recording ends

#### Scenario: No take was ever recorded
- **WHEN** the player has no takes
- **THEN** the actions are still available and the dialog asks them to play

#### Scenario: Giving up
- **WHEN** the player closes the dialog before or during the recording
- **THEN** nothing is measured and an earlier recording is kept

### Requirement: The recording guides the player
The recording SHALL have a part with the hands still followed by a part playing, and the dialog SHALL show which part is running, the time left and the level of the guitar.

#### Scenario: Recording
- **WHEN** the recording starts
- **THEN** the dialog says to keep the hands still for 3 s and then to play for 12 s, with a moving level

### Requirement: Bad recordings are refused
The system SHALL refuse a recording with too little guitar or a clipped signal, explain why, and keep any earlier recording.

#### Scenario: Almost nothing played
- **WHEN** less than 4 s of guitar is found
- **THEN** no measurement starts, and the dialog says so and offers to record again

#### Scenario: Pedal unplugged
- **WHEN** the pedal is not connected, or is unplugged while recording
- **THEN** the dialog says that the pedal is needed and nothing is stored

### Requirement: Earlier recordings can be reused
The dialog SHALL offer the recording already made for this tone and the player's takes.

#### Scenario: Second attempt
- **WHEN** the player runs another measurement on the same tone
- **THEN** one click reuses what they played before, and recording again is still offered
