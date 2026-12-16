# Spec Delta

## Purpose

Lets the player use the whole app in Brazilian Portuguese or in English, and defines what is translated and what is left untouched.

## ADDED Requirements

### Requirement: Choosing the language
Settings SHALL offer Português and English, each written in its own language, and the choice SHALL be kept on the computer between sessions.

#### Scenario: Changing to English
- **WHEN** the player chooses English in Settings
- **THEN** the app is shown in English right away, and is still in English the next time it opens

#### Scenario: A tone is open with unsaved adjustments
- **WHEN** the language is changed while a tone has adjustments not saved to the pedal
- **THEN** versions A and B keep the same adjustments, and what is playing on the pedal does not change

#### Scenario: A measurement is running
- **WHEN** the language is changed during a clone or a measurement
- **THEN** the task goes on to the end and its result is shown in the new language

#### Scenario: Recording in progress
- **WHEN** a video is being recorded
- **THEN** the language cannot be changed until the recording ends, and the choice says why

#### Scenario: The choice cannot be kept
- **WHEN** the disk refuses to store the choice
- **THEN** the app says so and stays in the language it was in

### Requirement: First language
Without a stored choice, a new installation SHALL use Portuguese when the computer is set to Portuguese and English otherwise. An installation that already has settings SHALL stay in Portuguese.

#### Scenario: New installation on a computer in German
- **WHEN** the app opens for the first time on a computer set to German
- **THEN** it opens in English

#### Scenario: Update of an installation in use
- **WHEN** an installation that already has settings is updated, on a computer set to English
- **THEN** the app stays in Portuguese until the player changes it

### Requirement: Everything readable is translated
In English, the app SHALL show in English every text it writes itself: screens, tooltips, texts for screen readers, dialogs, lessons, the reasons for each suggestion, warnings, progress and errors.

#### Scenario: Warning before saving over a patch
- **WHEN** the player saves over a patch that has content, in English
- **THEN** the warning, including the name and position of the patch, is in English

#### Scenario: Tone cloned before the change
- **WHEN** a tone cloned while the app was only in Portuguese is opened in English
- **THEN** the reason given for each block is in English

#### Scenario: Pedal unplugged
- **WHEN** an action needs the pedal and it is not connected, in English
- **THEN** the message explaining it is in English

#### Scenario: A text has no English version
- **WHEN** the app has to show a text whose English version is missing
- **THEN** it shows the Portuguese text, and never an empty space or a code

### Requirement: Names are never translated
Names of patches, songs, tones, guitars, files and pedal models SHALL appear exactly as they are in both languages.

#### Scenario: Patch whose name is also an app word
- **WHEN** a patch is called "Limpo" and the app is in English
- **THEN** its name still appears as "Limpo"

### Requirement: Numbers and dates
Numbers and dates SHALL follow the chosen language, and number fields SHALL accept both a comma and a point as the decimal separator.

#### Scenario: Typing a value with a comma in English
- **WHEN** the player types "2,5" in a knob with the app in English
- **THEN** the knob goes to 2.5

### Requirement: Same behaviour in both languages
The language SHALL change only what is read. Measurements, suggestions, values sent to the pedal and files written SHALL be the same in both languages.

#### Scenario: Same adjustment in the two languages
- **WHEN** "mais escuro" is chosen in Portuguese, or its English equivalent in English, on the same tone
- **THEN** the same adjustment is requested from the pedal
