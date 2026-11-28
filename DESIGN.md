# Design

The dashboard reads like an almanac of rhythms: a reference you look things up in, not a trading screen.
Mode: Read/Operate. The answer to each question comes first; the evidence follows.

## Colour
- Shell: a deep ink rail (`--shell` #16233a) carries navigation; content sits on cool paper (`--bg` #eef1f4) with white cards.
- Green / amber / red / grey mean verdicts only (Holds up / Partly holds / Doesn't hold / Can't be tested), via `--good`, `--warn`, `--bad`, `--muted` and the `.v-*` classes that set `--v`.
- One accent (`--accent`) for links, focus and selection. Chart series use `--accent`, `--accent-2`, `--c3`…`--c6`.
- Dark mode is composed explicitly (`prefers-color-scheme` and `[data-theme]`), not inverted.

## Type
- System UI stack, 16px body, tabular numerals in all data.
- Page title 26–34px/700; section headings 20px/700 in sentence case; card titles 16px/650.
- Takeaways are the largest body text (19–22px/650) and capped near 62ch; prose caps at 68–75ch.

## Signature move
The verdict strip on the home page: every claim on the site as one proportional bar, split by verdict, each segment a link to its group.

## Rules
- No coloured stripe down one side of a box; verdict containers use a full tinted border and background.
- No eyebrow labels above headings; position ("Area 4 of 10") lives in the breadcrumb.
- No boxes inside cards: readings sit on hairlines.
- Icons are inline SVG, not emoji or Unicode glyphs; staleness is written as "Stale".
- Focus rings, selection, scrollbars and `accent-color` follow the palette.
