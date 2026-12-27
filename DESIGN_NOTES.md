# Design notes: Hostel Management dashboard (revamp)

## Status
Reviewed in three capture rounds at 1440 px and 390 px, using the demo data. Every page has been reviewed at both widths after its last change. Round 2 fixed the sidebar icon font and the tile layout. Round 3 fixed the Record fee gap.

## Fonts and why
- **Inter** (UI and body): buttons, inputs, tables, sidebar, labels. Built for screen UI, with clear small sizes and tabular figures.
- **Manrope** (display): page titles, section titles, KPI numbers, the donut centre label, avatar initials. Its geometric numerals hold up at 600 to 700 weight, so the headings look deliberate and not like a default sans.
- **JetBrains Mono** (data): student IDs, money amounts, percentages in bars. Fixed-width digits line up in dense lists.
- Loaded with `@import` from Google Fonts inside the injected stylesheet, with `display=swap`. Fallbacks are the system UI stack. The viewer needs internet access for the webfonts; without it the page falls back to the system font.

## Type scale (as implemented)
| Role | Font | Size | Weight | Notes |
|---|---|---|---|---|
| Page title | Manrope | 30 px | 700 | -0.02em, line height 1.15 (26 px on phones) |
| Section title | Manrope | 16 px | 600 | -0.01em |
| Card title | Inter | 14 px | 600 | |
| Body | Inter | 14 px | 400 | line height 1.55 |
| Secondary | Inter | 13 px | 400 | grey, ink-3 |
| Label and caption | Inter | 11 px | 600 | uppercase, +0.06em |
| KPI value | Manrope | 32 px | 700 | tabular figures, -0.02em |
| Table header | Inter | 11 px | 600 | uppercase |
| Table cell | Inter | 14 px | 400 or 500 | |
| IDs and money | JetBrains Mono | 12 to 13 px | 400 or 500 | tabular |

Weights in use: Inter 400, 500, 600; Manrope 600, 700; JetBrains Mono 400, 500. Earlier brief asked for at most three weights. Across the three families there are four weights (400, 500, 600, 700). Manrope 700 is only for page titles and KPI numbers. If you need a strict three, drop Manrope 700 to 600.

## Palette
Indigo primary (#4F46E5, with a lighter stop #818CF8 and tint #EEF2FF). Green, amber, and red only for status. Neutrals: #F7F8FA background, white surfaces, #E5E7EB hairlines, ink #111827 / #4B5563 / #6B7280. A faint indigo wash fades out over the top 280 px of the page. That is the only decorative background element.

## Button system
- **Primary:** indigo two-stop gradient (#5B55F0 to #4338CA), white 600-weight label, 10 px radius, 42 px high. Inner top highlight plus a soft indigo shadow. Hover lifts 1 px and the shadow grows. Press drops to 98% scale. Focus shows a 3 px indigo ring. Transition 160 ms.
- **Disabled:** neutral grey fill, grey text, no shadow, not-allowed cursor.
- **Secondary:** white surface, hairline border, ink text. Styled in CSS but the app has no secondary buttons on any page.
- **Nav:** transparent; hover tints grey; active item gets an indigo tint, indigo text, and a 3 px left indicator.
- **Danger:** not used. No red buttons anywhere.

## Inputs and selects
42 px high, white, 1 px border, 10 px radius. Caption-style labels above (11 px, 600, uppercase). Focus: indigo border and a 3 px soft ring. Dropdown menus are restyled: rounded, hairline border, soft shadow, grey hover, indigo tint on the selected option. Number steppers are restyled to match.

## Cards, KPIs, charts
- **Cards:** 16 px radius, 24 px padding, 1 px border, one resting shadow. Hover adds a 1 px lift and a stronger version of the same soft shadow.
- **KPI cards:** icon chips with a tinted gradient and inset hairline. Manrope numbers. Context line led by a coloured dot. Students, Occupancy, and Fees collected carry progress bars. Equal heights.
- **Fee collection donut:** gradient stroke with round caps. Manrope centre label. Legend uses gradient swatches.
- **Room occupancy bars:** gradient fills per status (indigo, red for full). Status pills in the row.
- **Rooms at a glance:** tiles with name, status pill (stacked under the name), occupancy bar, and "N of M beds filled".
- **Tables:** 11 px uppercase header on a faint tint, 1 px row dividers, 44 px minimum rows, right-aligned tabular money, row hover tint.
- **Pills:** tinted fill, same-hue text, 6 px dot on status pills only, 24 px high.
- **Avatars:** tone from `tone_for(name)`, which is deterministic. Inset hairline.

## Motion
One fade on page entry. Bars grow once on load. Flash messages slide in once. Hovers take 160 to 200 ms. `prefers-reduced-motion` switches all of it off. No count-up animation: skipped because it would replay on every Streamlit rerun.

## What was deliberately kept minimal
No gradient hero, no emoji, no glass or blur, no glow, no drop shadow on every element, no centred layout. The sidebar is flat white with a hairline divider. Charts stay simple.

## Known issues (open)
- **Rooms at a glance** at 1440 px: the seventh tile sits alone on the second row. A 7-item grid will always leave one orphan in a 6-column layout.
- **Donut card** at 1440 px has empty space between the legend and the footer.
- **Number count-up** was skipped on purpose (it would replay on every Streamlit rerun).
- **Review depth:** the critique was done from screenshots at normal zoom. Button, input, and pill details were not inspected at high zoom.

## Logic and data
`logic.py`, `main.py`, and `tkinter_app.py` are not touched. The logic section of `streamlit_app.py` above the stylesheet is byte-identical to the previous version. Every success and error message string is identical. Widget keys and data handling are unchanged.
