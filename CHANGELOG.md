# Changelog

## [0.4.0] - 2026-12-25

- New Scroll mode, now the default: big text that rolls up slowly at reading pace, like a TV teleprompter, keeping the
  line being read a little above the middle of the screen. A− / A+ change its size, which is remembered in the browser.
  A mode already chosen in a browser is kept; M or the mode selector switches.
- Phones and small windows: the control bar wraps to fit the screen (it ran off the right edge), with previous, Play and
  next on the first row.

## [0.3.1] - 2026-12-19

- OpenDyslexic: the text now uses its Bold face (the regular one looked thin); auto-fit and line height measure with it.

## [0.3.0] - 2026-12-19

- Normal mode: each phrase (sentence) is outlined in a thin rounded box, alternating between three muted colours
  (teal, violet, slate), so you can see where each starts and ends and how many there are. The outline sits a little
  outside the letters but never changes the text size or line breaks; the outline of a phrase already read fades. New Phrases button
  and H key turn it off (on by default, remembered in the browser).
- Italics (button and the I key, on by default, remembered in the browser): conjunctions such as and, but, because,
  although, if, y, pero, porque are set in italics in every mode, so the joints of a sentence show at a glance.
- More space between lines (line height 1.6, was 1.32), and the phrase outlines grow into it, so every punctuation mark
  fits inside its outline. Punctuation is a little smaller to fit: 1.6× (was 2×), and 1.25× for the tall `?` and `!`.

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
