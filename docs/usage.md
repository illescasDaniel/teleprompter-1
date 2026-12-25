# Using the page

One row of the script at a time. The header shows the row number, the row's heading and its tag; the bar under the
text shows how far into the row playback is, and the clock shows elapsed / estimated time at the current speed.

## Keys

| Key | Action |
|---|---|
| → Space Enter PageDown, swipe left | Next row |
| ← Backspace PageUp, swipe right | Previous row |
| Home / End | First / last row |
| P | Play / pause (Play waits for the countdown first) |
| R | Play the row from its first word |
| Esc, ↺ Reset | Stop and go back to the row's first word |
| ] or ↑ / [ or ↓ | Faster / slower (10 words per minute; 60 to 300, default 180) |
| C | Continue: when a row ends, keep playing the next one |
| H | Phrases: outline each sentence in Scroll and Normal (on by default) |
| T | Cycle the countdown: none, 3, 5 (default), 10, 15, 20, 30 s |
| M | Cycle the mode: Scroll (default), Normal, Focus, Page |
| I | Italics: conjunctions (and, but, because, y, pero…) in italics, to see the joints of a sentence; on by default |
| O | Cycle the font: Auto, Atkinson, Atkinson Mono, OpenDyslexic |
| W | Words around the current one in Focus (±0 to ±5); words per page in Page (1 to 11) |
| + / − / 0 | Bigger / smaller text / back to the automatic size (Scroll: the default big size; the others: what fits the screen) |
| F | Full screen (in full screen the browser takes Esc; use the Reset button there) |

Click a word to play from it; in Focus and Page, clicking the current word plays or pauses.

## Scroll

The default mode works like a TV teleprompter: the text is big and rolls up while it plays, so the line being read stays
a little above the middle of the screen. It moves at the pace of the words, about one line up in the time that line
takes to say, so changing the speed changes the scrolling too. The first lines, the end of the row and a row that fits
the screen do not move. The default size depends on the screen (83 px in a 1280×720 window, 43 px on a phone); a size set with
A− / A+ is kept in the browser. While paused you can scroll by hand; Play goes back to the current word.

## Timing

Time is counted in beats: one beat is one average word at the chosen speed (60 / wpm seconds). Each word lasts in
proportion to how long it takes to say: its syllables (numbers by digits, acronyms such as "API" by letters), a little
more per extra consonant, and short function words ("a", "the", "of") about half as long. This is scaled so that the
average word of a 13k-word sample of English scripts is one beat, so the speed and the row clock stay true on
average, while "a" is about 0.4 beat and "Desktop" about 1.5. Punctuation then adds a pause: comma 0.55 beat,
`;` and `:` 0.8, a dash 0.6, a sentence end 1.3, an ellipsis 1.7, a line break 1.0, a blank line 1.8.

In Scroll and Normal, each phrase (a sentence: it ends after a `.`, `!`, `?` or `…`, through closing quotes, or at a blank line) is
outlined in a thin rounded box, and neighbouring phrases alternate between three muted colours (teal, violet, slate),
so you can see where each starts and ends and how many there are in the paragraph. A phrase that wraps gets a box on
every line. Commas and semicolons do not split a phrase. The outline sits a little outside the first and last letters but
never changes the text size or the line breaks; the outline of a phrase already read fades. The Phrases button (or H) turns it off.

The current word fills up like a glass over the time it should be said, and stays full during the pause after it.
The speed can change while playing; it applies from the current moment.

## Fonts

Auto uses Atkinson Hyperlegible Next in Scroll and Normal and Atkinson Hyperlegible Mono in Focus and Page. Any other choice is
used in every mode; Focus and Page measure each word in that font, so every slot is as wide as the row's widest word
even with a proportional font. OpenDyslexic has wide letter spacing by design, so it fits less text per screen.

## Italics

Conjunctions are set in italics (the Italics button or the I key, on by default): and, or, but, nor, yet, so, because,
although, though, while, whereas, if, unless, until, since, when, whenever, whether, than, as, once, after, before,
both, either, neither, and in Spanish y, e, o, u, pero, sino, porque, aunque, si, que, ni, pues, cuando, mientras.
"that" and "for" are left out (mostly a pronoun and a preposition). Only the word is slanted, not the punctuation next
to it. The fonts have no italic face, so the browser slants the upright one. It works in every mode.

## Live edits

The page asks the server for the script every 2 seconds. When it changed, the page stays on the same row (matched by
the row's `ref`, see [sources.md](sources.md)); playback goes on unless the text of the current row itself changed.
The row number is in the address (`#12`), so a reload stays on it.

## Settings kept in the browser

Speed, mode, font, words around, countdown, Continue, Phrases, Italics and the Scroll and Focus sizes are saved in the browser's local storage, per
address; the Normal size (when set by hand) lasts for the tab.
