# Spec Delta

## Purpose

Helps the player turn a cloned tone into a finished patch by suggesting, explaining and adding the processing that recordings and stage patches usually have and that cloning does not recover.

## ADDED Requirements

### Requirement: Suggestions after cloning
The system SHALL show finishing suggestions in the tone room for every tone that came from cloning a recording, and SHALL open them by itself the first time a new clone is shown.

#### Scenario: New clone
- **WHEN** cloning finishes and the tone opens in the tone room
- **THEN** the "Dar acabamento" panel is open with the suggestions for that tone

#### Scenario: Clone made before this feature
- **WHEN** the player opens a tone cloned by an earlier version
- **THEN** the panel can be opened and shows suggestions for it

#### Scenario: Tone that is not a clone
- **WHEN** the player opens a patch from the pedal or a tone built from scratch
- **THEN** the panel is not offered

### Requirement: Suggestions fit the tone
The system SHALL choose and group suggestions by how distorted the cloned guitar is, and SHALL NOT suggest something the chain already has.

#### Scenario: Clean clone
- **WHEN** the recording was measured as clean
- **THEN** the compressor and the cuts are recommended, and the noise gate is optional

#### Scenario: Crunch clone
- **WHEN** the recording was measured as crunch
- **THEN** the noise gate and the cuts are recommended, and the compressor is optional

#### Scenario: Distorted clone
- **WHEN** the recording was measured as drive
- **THEN** the noise gate and the cuts are recommended, and no compressor is suggested

#### Scenario: Already in the chain
- **WHEN** the clone already has a reverb, a gate or a compressor
- **THEN** that item is not suggested

### Requirement: Each suggestion explains itself
Each suggestion SHALL say what it changes in the sound, why it is suggested for this tone, where it goes in the chain and its estimated DSP cost.

#### Scenario: Reading a suggestion
- **WHEN** the player looks at the noise gate suggestion
- **THEN** it reads, in Portuguese and without technical units in the main line, that it silences the hiss when the player stops, and shows its place and DSP cost

### Requirement: Adding keeps the original clone
Adding suggestions SHALL put the result in the other version (A or B) and leave the version the player was hearing unchanged. Adding more items SHALL keep building on that result.

#### Scenario: Adding the recommended group
- **WHEN** the player is on version A and clicks "Adicionar os recomendados"
- **THEN** version B holds the clone plus the recommended items, B is selected, and A is still the clone as it came

#### Scenario: Adding a second item
- **WHEN** the player then adds an optional item
- **THEN** it joins the same finished version, and the clone in the other version stays unchanged

#### Scenario: Other version already in use
- **WHEN** the other version holds the player's own adjustments
- **THEN** the system asks before replacing them

### Requirement: Nothing is written to the pedal
Suggestions SHALL only change the tone being edited. The pedal's saved patches SHALL change only when the player saves.

#### Scenario: Listening live
- **WHEN** the tone is playing live and an item is added
- **THEN** the player hears it on the pedal, and the saved patch stays as it was

#### Scenario: Pedal unplugged
- **WHEN** the pedal is not connected
- **THEN** items that need no new measurement can still be added, and the panel says listening needs the pedal

### Requirement: Limits of the pedal
The system SHALL NOT add an item that would exceed 12 blocks or the estimated DSP, and SHALL say which limit was hit.

#### Scenario: No DSP left
- **WHEN** an item would take the estimated DSP above 100%
- **THEN** its button is disabled and the item says how much DSP is missing

#### Scenario: Group does not fit
- **WHEN** the recommended items do not all fit
- **THEN** they are added in priority order (cuts, noise gate, compressor) and the player is told which were left out

### Requirement: Noise gate set from the player's guitar
The system SHALL set the gate threshold from the measured noise and playing level of the player's own dry signal and from a calibration of the gate on this pedal. It SHALL NOT add a gate with a factory threshold.

#### Scenario: Calibrated, with a recording of the player
- **WHEN** the gate is calibrated and the player has recorded at least one take
- **THEN** the threshold is set above the noise of that take and at least 30 dB below its playing level

#### Scenario: No recording of the player
- **WHEN** there is no take to measure
- **THEN** the panel asks for a few seconds of silence and a few of playing, and uses them instead

#### Scenario: Not calibrated yet
- **WHEN** the gate was never calibrated on this pedal
- **THEN** the panel offers to calibrate, says how long it takes, and the gate cannot be added before that

#### Scenario: Noise too close to the playing level
- **WHEN** no threshold is above the noise and 30 dB below the playing level
- **THEN** the gate is not added and the panel explains that it would cut notes

### Requirement: Gate calibration is done once
The system SHALL keep the calibration and reuse it for every tone. Calibrating SHALL save nothing on the pedal and SHALL return to the patch that was selected.

#### Scenario: Second clone
- **WHEN** the player clones another song after calibrating
- **THEN** no calibration is asked for

#### Scenario: Calibration interrupted or not repeatable
- **WHEN** the pedal is unplugged, someone plays, or two readings disagree during calibration
- **THEN** nothing is stored, an earlier calibration is kept, and the player is told what happened

### Requirement: Cuts use the cab already in the chain
The cuts SHALL be made with the low and high cut controls of the cab or IR in the chain, adding no block, and only where those controls are still at their open position.

#### Scenario: Cab with open cuts
- **WHEN** the clone has a cab or IR with both cuts open
- **THEN** the item sets them and adds no block and no DSP

#### Scenario: NAM capture that includes the cab
- **WHEN** the chain has no cab or IR block
- **THEN** the cuts are not suggested

### Requirement: Solo boost starts switched off
The solo boost SHALL be added switched off, so the tone sounds the same until the player turns it on.

#### Scenario: Adding the boost
- **WHEN** the player adds the solo boost
- **THEN** the block is in the chain, off, and the sound does not change
