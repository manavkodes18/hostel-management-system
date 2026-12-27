# Design notes: Hostel Management dashboard

## Direction
A light, neutral product dashboard. Colour carries meaning, not decoration. One primary colour (indigo), with status colours only where they say something: paid, partial, full.

## Palette
| Token | Hex | Used for |
|---|---|---|
| background | #F7F8FA | Page background |
| surface | #FFFFFF | Cards, forms, sidebar |
| line | #E5E7EB | Hairline borders |
| ink / ink-2 / ink-3 | #111827 / #4B5563 / #6B7280 | Headings, body, secondary text |
| primary | #4F46E5 (hover #4338CA, tint #EEF2FF) | Buttons, active nav, partly filled beds, focus rings |
| green | #059669 | Paid, available, collected fees |
| amber | #D97706 | Warning |
| red | #DC2626 | Balance due, full rooms |

That is five hues plus neutrals. Each hue has a tint for pill and icon backgrounds.

Avatar tones come from `tone_for(name)`, which sums the character codes and picks one of four tones. The same name gets the same tone on every rerun and in every process.

## Type scale (weights 400, 500, 600 only)
- Page title: 28 px, 600, line height 1.2
- Section title: 14–16 px, 600
- Body and names: 14 px, 400 or 500
- Secondary text: 13 px, 400
- Labels: 12 px, 500, uppercase, 0.04em tracking
- KPI value: 28–32 px, 600, tabular figures, tight tracking
- Stack: `-apple-system, BlinkMacSystemFont, "SF Pro Text", "Helvetica Neue", Helvetica, Arial, sans-serif`

## Spacing scale
Layout spacing uses 8, 16, 24, 32, and 48 px, with 4 and 12 px in places. Card padding is 16 or 24 px. Section gaps are 32 px. Page padding is 32 px on desktop and 24 / 16 px on phones. Sizing values (control height 40 px, row height 44 px, bar height 8 px) are not spacing and are not on the scale.

## Surfaces
- Cards: 1 px border, 16 px radius, one resting shadow (`--shadow`).
- Hover on a card: lifts 1 px and uses a slightly stronger version of the same soft shadow.
- Focus: a 3 px indigo tint ring.
- Pills: 24 px high, fully rounded.

## Components
- **KPI cards:** tinted icon chip, uppercase label, large value, one line of context. Students, Occupancy, and Fees collected carry a progress bar. Occupancy also shows occupied and available counts.
- **Fee collection:** a ring for the collected share, with a Collected and Outstanding legend and a Billed / Collected / Outstanding footer.
- **Room occupancy:** one horizontal bar per room, with a legend (Full, Partly filled, Empty).
- **Rooms at a glance:** a tile per room with name, status pill, occupancy bar, and "N of M beds filled".
- **Fees outstanding and Recent complaints:** ranked lists with initials chips, amounts, and short notes.
- **Students table:** a grid with a small-caps header, row dividers, right-aligned money, and a hover state. Rows are 44 px minimum. On phones the table drops to two compact columns.
- **Rooms page:** room cards with one segment per bed. Full rooms show red segments.
- **Forms:** white card, labels above fields, 40 px controls, one solid primary button.
- **Sidebar:** line icons drawn as CSS masks, the active item in a primary tint, a "Menu" label, and the credit pinned to the bottom.
- **Empty states:** an icon chip, a title, and one line of guidance. No illustrations.

## Motion
A single 250 ms fade on page entry, a 1 px card lift on hover, and a one-time bar fill. Nothing ambient. `prefers-reduced-motion` turns all of it off.

## Left out on purpose
Checked by search in `streamlit_app.py`:
- No gradients, no `backdrop-filter`, no emoji. The page icon is a Material icon (`:material/apartment:`). The only non-ASCII characters are in copy and currency symbols.
- No page eyebrow line above titles.
- No duplicate table view under the student cards.
- No purple or blue gradient hero, no identical rounded blobs, no centred layout.

## Checks run
- Pages captured at 1440 px and 390 px in `screenshots/` after the last code change.
- Dashboard reviewed at both widths after the last change. Other pages were reviewed in earlier rounds, before the padding and row-height change.
- Known issues: at 1440 px the seventh room tile sits alone on the second row. The fee-collection card has empty space between its legend and footer on desktop.
