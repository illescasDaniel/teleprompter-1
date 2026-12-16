# Changelog

## [0.2.2] - 2026-12-16

- The default speed is now 180 wpm (was 150). Normal was already the default reading mode. Saved settings are kept.

## [0.2.1] - 2026-12-14

- Normal mode: the line height now scales with the font's ascent + descent, so with a tall font such as OpenDyslexic
  the current-word glass and the big punctuation no longer overlap the lines above and below. Atkinson keeps its 1.32.

## [0.2.0] - 2026-12-14

- Font selector (and the O key): Auto (Atkinson Hyperlegible Next in Normal, Atkinson Hyperlegible Mono in Focus and
  Page), Atkinson, Atkinson Mono or OpenDyslexic, used in every mode and remembered in the browser. OpenDyslexic
  (SIL OFL 1.1) is bundled and only loaded when chosen.
- Focus and Page measure the words in the chosen font, so proportional fonts keep equal, non-overlapping slots.

## [0.1.0] - 2026-12-14

First release: a full-screen browser teleprompter served on the local network. Word-by-word playback at a chosen
speed, each word timed by how long it takes to say, with pauses after punctuation; the current word fills up like a
glass over its time. Normal, Focus and Page reading modes, auto-fit text, countdown, big coloured punctuation in HDR,
and live reload. Script sources: Markdown / plain text, JSON, CSV, or your own Python class (`--source`).
