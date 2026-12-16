# Design

## Context

See proposal.md for motivation. What shapes the approach, seen in the code:

- About 800 texts live in `ui/` (static HTML, plus strings and template strings in JavaScript). About 160 error messages and 23 task names are written in Python, along with the reasons stored in each tone (`why`, `avisos`) and the finishing suggestions.
- Part of the logic reads Portuguese text: the recording dialog compares the task name with "Gravando você tocando", another check matches "Montando", "Voltando", "Salvando na Ampero", and the save dialog looks for "tem conteudo" in the error.
- Reasons are stored in Portuguese in `plan.json` when a tone is cloned, so translating while writing would leave existing tones in Portuguese.
- The page has no build step, and the app runs offline.
- Open tones are kept as drafts and the pedal audition lives in the server, so reloading the page does not lose them. This was read in the code; the scenarios for it still have to be tried.

## Goals / Non-Goals

**Goals:**
- One place for the English texts, and a test that notices when one is missing.
- No change to the code that measures or talks to the pedal.

**Non-Goals:**
- A general translation system (plural rules, other alphabets, files for translators).

## Decisions

### Translate only at the moment of showing, in the page
The server, the tools and the stored tones keep Portuguese as today. The page translates what it shows. This makes old tones work, leaves every comparison in the logic untouched, and keeps the risk away from the pedal code.

Alternative: translating in Python as well. It needs the language passed to each tool, leaves old tones in Portuguese and breaks the comparisons listed above.

### The Portuguese text is the key
`ui/en.js` maps each Portuguese text to the English one, with numbered places for values, for example "O {0} não está vazio". The code stays readable and a missing entry falls back to Portuguese by itself.

Alternative: short codes such as `save.warning`. It means rewriting 800 places to hide the text being read, and a missing entry would show a code to the player.

### Explicit marking in the page, matching for server messages
- JavaScript: texts are marked where they are written, with a short function for plain text and a template tag for text with values.
- Static HTML: translated once when the page opens, including tooltips, placeholders and screen reader labels.
- Messages from the server: matched against the entries with places for values, only at the points that show them (messages, task name, reasons, warnings, suggestions). The longest match wins.
- Values inserted in a text are never translated, which is what protects patch and song names.

Alternative: translating everything that goes through the function that creates elements. Less work, but it would translate a patch called "Vazio".

### Lessons are separate texts
"Aprender" has whole paragraphs. It gets a full English version next to the Portuguese one, with the same lessons in the same order, instead of entries sentence by sentence.

### The choice is kept with the other settings, and changing it reloads the page
`config.json` gets `lang`. The server puts the language in the page as it is delivered, so the app never opens in one language and switches to the other. Changing it saves the drafts, stores the choice and reloads.

Alternative: redrawing every screen in place. Each screen would have to know how to redraw all of its fixed texts, for something done once.

### First language
With no stored `lang`: Portuguese if `config.json` already exists, otherwise the language the browser asks for. Looking only at the computer would change the app for people who use a computer in English and the app in Portuguese today.

### The test reads the code
A test collects the marked texts, the static HTML and the messages in Python, and fails when one has no English version, when the places for values differ, or when an entry is no longer used. A second part opens the main screens with the simulated pedal, in English, and looks for leftover Portuguese.

## Risks / Trade-offs

- [A message is reworded in Python and no longer matches] → the test fails; until it is fixed the player sees Portuguese, not an error.
- [Two messages with values match the same text] → the longest one wins, and the test checks each message against its own entry.
- [English is longer or shorter and breaks a button or a panel] → the main screens are looked at in both languages, at the sizes used today.
- [Guitar words translated literally sound wrong, such as "embolado" or "aparece na banda"] → use the words guitarists use ("muddy", "cuts through"), listed together in one part of the file so they can be reviewed at once.
- [New features forget the English text] → the project rule in `openspec/config.yaml` changes, and the test blocks it.

## Migration Plan

Nothing to migrate: without the new setting the app behaves as today. Going back means removing the choice; an unknown `lang` in `config.json` is ignored by the older version.
