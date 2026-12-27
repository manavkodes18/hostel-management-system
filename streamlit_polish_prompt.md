You are a senior product designer + Streamlit engineer with the taste level of the teams behind Linear, Stripe, Raycast, and Arc. I have uploaded all the project files. Your job: a full visual revamp of `streamlit_app.py` — professional typography in every section, and every individual element (buttons, inputs, cards, pills, tables, sidebar, charts) styled to perfection.

## Where we are

The current version is a light, colourful dashboard. The dashboard's visual representations are GOOD — keep them and build on them: the 4 KPI cards, fee-collection donut, room-occupancy bars, rooms-at-a-glance tiles, fees-outstanding list. Do not remove or dumb these down.

Two problems to fix:
1. **The fonts look bad.** Right now it relies on system fallbacks, so on many machines it renders in an ugly default serif/sans mix. It needs real, professional, deliberately chosen fonts per section.
2. **We went too minimalist.** The UI is clean but basic and a bit plain. I want MORE style in the individual elements — richer, more designed, more visually appealing — but never cringe, never AI-slop. Think "premium product", not "template".

## Hard constraints

- Presentation only. Do NOT change business logic, validation, message wording (success/error strings must stay byte-identical), data handling, widget keys, or `logic.py`/`main.py`/`tkinter_app.py`.
- All 27 tests in `tests/test_streamlit_app.py` must pass. Run them. Only update a test if it asserts on a class name you legitimately renamed, and explain it.
- Keep: 7 sidebar pages, mobile sidebar behaviour, `prefers-reduced-motion`, HTML escaping, demo data, subtle credit "Crafted by Manav Kumar · 26UCES0302".
- Screenshot every page at 1440px and 390px with demo data, actually LOOK at them, critique typography/spacing/alignment, and iterate at least twice. Zoom into buttons/inputs — details are the whole point of this pass.

## Typography system (the headline fix)

Load real webfonts (Google Fonts via CSS `@import` or `<link>` in the injected CSS) with system fallbacks. No more relying on whatever the OS gives us.

- **UI / body font:** Inter (variable if possible) — body text, labels, buttons, inputs, tables, sidebar. Weights 400/500/600 only.
- **Display font for headings + KPI numbers:** Manrope or Sora (pick ONE, justify briefly) — page titles, section titles, big numbers. Semibold/bold, tight letter-spacing (-0.02em on large sizes).
- **Mono font:** JetBrains Mono or IBM Plex Mono — student IDs, room numbers in tables, money amounts in dense lists, code-ish data. Small sizes, tabular by nature.
- Define a real type scale and use it everywhere, no one-off sizes:
  - Page title 30px display / 700 / -0.02em
  - Section title 16px display / 600
  - Card title 14px / 600
  - Body 14px / 400, line-height 1.55
  - Secondary 13px grey
  - Label/caption 11–12px / 600 / uppercase / +0.06em tracking
  - KPI value 32px display / 700 / tabular
  - Table header 11px uppercase; table cell 13.5–14px; numbers right-aligned, tabular figures (`font-variant-numeric: tabular-nums`) everywhere numbers appear.
- Font smoothing (`-webkit-font-smoothing: antialiased`), proper `font-feature-settings` for Inter (cv11, ss01 if they look better — check visually).
- Every text element must specify font family + size + weight + colour from the system. If any element inherits a Streamlit default font, that's a bug.

## Richer element styling (more style, zero cringe)

Keep the light base and semantic colour discipline (indigo primary; green/amber/red only where they mean something), but add depth and craft:

- **Buttons — perfection pass.** Design a real button system:
  - Primary: indigo gradient (subtle, 2 stops, same hue family), white text, 10px radius, 40–44px height, medium weight, inner top highlight + soft coloured shadow, hover = lift 1px + shadow grows, active = press down, focus = visible 3px indigo ring. Transition 160ms.
  - Secondary: white surface, hairline border, ink text, hover = border darkens + bg tints.
  - Ghost/nav: transparent, hover tint; active nav item gets indigo tint bg + indigo text + a small left indicator or filled icon chip.
  - Danger (if any): red tint bg, red text, never a screaming red block.
  - Disabled: clearly muted, no shadow, not-allowed cursor.
  - Icon + label alignment: 8px gap, icon optically centred, consistent 16px icons.
- **Inputs/selects:** white bg, 1px border, 10px radius, 42px height, label above in caption style, focus = indigo border + 3px soft ring, placeholder grey, helper/error text 12px under field. Dropdown menu styled to match (radius, shadow, hover tint, selected check/tint). Number input steppers must not look default-ugly.
- **KPI cards:** keep the 4, make them richer — tinted gradient icon chips with proper SVG icons, coloured progress bars with rounded caps and subtle track, delta/context line with a small coloured dot or pill, hover lift + border tint. Equal heights, aligned baselines.
- **Charts:** donut with rounded caps, centre label in display font, legend with dots + values; occupancy bars with gradient fills per status, value labels, pill status chips. Add subtle gridline/label polish. No chart may look like a default library chart.
- **Cards/panels:** white, 16px radius, layered shadow (1px border + soft 8–24px shadow at low opacity), section header row with title + subtitle + optional action, generous 24px padding, hover state where clickable.
- **Tables/lists:** sticky-feeling header, zebra or divider rows, row hover tint, avatar initial chips in deterministic colours, status pills with dot + tinted bg, fee progress mini-bars, right-aligned tabular money.
- **Sidebar:** brand block with logo mark (simple geometric SVG, indigo), nav items with icon chips, active state unmistakable, a small stats/footer card, credit line quiet at the bottom. Sidebar bg slightly different from page bg (white vs off-white) with hairline divider.
- **Pills/badges:** tinted bg + darker same-hue text + 6px dot where status; consistent height/padding; never saturated solid blocks.
- **Flash messages:** success/error banners with icon chip, tinted bg, left accent bar, slide/fade-in once.
- **Empty states:** dashed-border panel, small icon in tinted circle, one helpful line + hint. Designed, not blank.
- **Scrollbar + selection colour + focus rings** styled to match. Details like these are what separate product from template.
- **Background:** keep it light and calm, but add ONE subtle designed touch — e.g. a very faint top gradient wash in indigo tint fading to the page bg, or a faint dotted grid in the header area. Barely-there. No ambient animation, no blobs, no glassmorphism.

## Motion
Micro-interactions only: 150–250ms ease-out hovers/presses, cards lift 1–2px, bars/donut animate width/stroke once on load, numbers count up once if it can be done without rerun weirdness (skip if risky), flash slides in. Respect `prefers-reduced-motion`. Nothing bounces, pulses, glows, or loops.

## Anti-cringe checklist (fail = redo)
No purple-blue rainbow gradients. No glassmorphism. No emoji icons (SVG only, one stroke style, consistent 1.75px stroke). No neon. No drop shadow on everything. No more than ~6 hues. No centred-everything. No default Streamlit widget look anywhere — if a button/input/select/table looks stock, restyle it. Every colour must mean something or be the primary. If it looks like an AI Dribbble shot, simplify; if it looks plain, add craft to the elements, not decoration to the page.

## Process
Tokenmaxx and swarm agents if you can: (1) typography agent — font pairing, loading, type scale, audit every text element; (2) component agent — button/input/pill/table/sidebar perfection pass; (3) dashboard agent — enrich KPI/charts/tiles without removing them; (4) QA — 27 tests + screenshots desktop/mobile, zoomed critique of buttons, inputs, fonts; (5) taste reviewer — anti-cringe checklist, "would Linear ship this?" If no sub-agents, do the roles sequentially and show your work.

## Deliver
1. Complete updated `streamlit_app.py` (plus `.streamlit/config.toml` if fonts/theme need it).
2. Screenshots of every page, desktop + mobile, demo data.
3. Test report: 27/27, any test changes explained.
4. Design note: fonts chosen and why, type scale, button system, what you enriched, what you deliberately kept minimal.
5. Confirm logic/messages/data behaviour unchanged.
