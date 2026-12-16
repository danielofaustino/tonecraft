# Proposal

## Why

The website now invites Ampero II Stage owners from any country, and the English page has to warn them that the app itself is in Portuguese. Someone who does not read Portuguese cannot follow the cloning steps, the warnings shown before saving to the pedal, or the error messages, so the feedback the site asks for would come only from Brazil.

## What Changes

- Settings ("Configurações") gets a **language choice: Português or English**. The choice is kept on the computer and takes effect right away, without losing the tone that is open.
- On a new installation the app follows the language of the computer: Portuguese when it is Portuguese, English otherwise. An installation that already has settings stays in Portuguese until the player changes it.
- In English, everything the player reads is in English: menus, buttons, tooltips, the tone room, dialogs, the lessons in "Aprender", the reasons given for each suggestion, progress and error messages. Numbers and dates follow the language too (2.5 instead of 2,5).
- Tones cloned before this change also show their explanations in English.
- Names stay as they are in both languages: patches, songs, tones, guitars, and the pedal's own models and knobs.
- The English page of the website stops saying that the app is in Portuguese and shows demos recorded in English.

### Out of scope

- Other languages. The choice is built for two; a third would need its own change.
- The command line (`guitartone`, `guitarreel`) and the log files, which stay in Portuguese.
- A README in English: the English page of the website already has the install steps.
- Renaming tones, folders or files already on the computer, and anything stored on the pedal.
- Messages written by other programs, such as a YouTube download error, which appear as they come.

## Capabilities

### New Capabilities

- `interface-language`: which language the app speaks, how it is chosen and kept, what is translated and what never is.

### Modified Capabilities

None.

## Impact

- `ui/`: every screen. About 800 pieces of text, plus a new file with the English version.
- `guitarreel-ui`: keeps the language in `config.json`. The measuring and pedal code keeps its texts and is not changed.
- `tests/`: a check that fails when a text has no English version.
- `openspec/config.yaml`: the rule that app text is only in Portuguese changes to "both languages".
- `site/`: one note and the demos of the English page.
- No new dependencies. Nothing different is sent to the pedal.
