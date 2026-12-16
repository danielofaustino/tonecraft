# Tasks

## 1. Base

- [x] 1.1 Add the translation functions (plain text, text with values, server messages, static HTML, numbers and dates) and the start of `ui/en.js`; verify in a new `tests/validate_language.py` with a missing entry, a text with values, a name that is also an app word, and two messages that match the same text
- [x] 1.2 Keep `lang` in `config.json`, pick the first language and deliver the page already in it; verify with no settings and a computer in Portuguese, English and German, with settings from before, and with an invalid value
- [x] 1.3 Add the choice to Settings, disabled while recording; verify in the browser with the simulated pedal that versions A and B, the audition and a running task survive the change, and that a disk error is shown

## 2. Screens

- [x] 2.1 Translate the menu, Início, Patches, Clonar and the dialogs to open and save; verify each one in the browser in both languages
- [x] 2.2 Translate the tone room: equipment, A/B, Da gravação, Dar acabamento, Ajuste fino and the recording dialog; verify that "mais escuro" and its English equivalent send the same request
- [x] 2.3 Translate Gravar, Finalizar, NAM, IR, Ampero II Stage, Guitarras and Configurações; verify each one in the browser in both languages
- [x] 2.4 Write the English lessons; verify in the test that both versions have the same lessons and the same blocks
- [x] 2.5 Accept comma and point in every number field; verify "2,5" and "2.5" in both languages

## 3. Messages from the server

- [x] 3.1 Translate task names, progress, errors, reasons, warnings and finishing suggestions where they are shown; verify with the pedal unplugged, a slot with content, a refused recording and a tone cloned before the change
- [x] 3.2 Make the test collect every text from `ui/` and from the Python files and fail on a missing, different or unused entry; verify by removing one entry of each kind

## 4. Documents and website

- [x] 4.1 Update the README, CHANGELOG.md and the language rule in `openspec/config.yaml`; verify against what is on screen
- [x] 4.2 Record the four demos in English with the simulated pedal, use them on the English page and remove its notes about Portuguese; verify the page in the browser on a computer and on a phone

## 5. Whole app

- [x] 5.1 Go through every screen in English with the simulated pedal looking for leftover Portuguese and broken layout, and run all the tests
- [ ] 5.2 On the real Ampero, in English: open a patch, change a knob live, save a copy to an empty slot and confirm the read-back matches
- [ ] 5.3 The player reviews the guitar words in English, such as the ones in Ajuste fino
