You are a senior product designer + Streamlit engineer who has shipped dashboards at companies like Stripe, Linear, Ramp, and Mercury. I have uploaded all the project files. Your ONLY job: restyle `streamlit_app.py` into a colourful, modern, highly professional dashboard that looks like it was made by an actual big company — not by an AI.

## The problem with the current version

It screams "AI-generated": dark graphite everywhere, one blue accent, frosted-glass cards, ambient animated gradient, everything rounded and glowing, and honestly it is boring to look at. A teacher should NOT be able to tell an AI styled this. It should look like a real product a hostel chain would pay for.

## Hard constraints (do not break anything)

- ONLY change presentation: CSS, layout, spacing, colours, typography, component structure, charts. Do NOT change business logic, validation, messages, data handling, or `logic.py` / `main.py` / `tkinter_app.py`. The exact success/error message wording must stay identical.
- All 27 tests in `tests/test_streamlit_app.py` must still pass. Run them. If a test asserts on CSS/class names you changed, update the test minimally and explain why.
- Keep: sidebar navigation (Dashboard, Students, Rooms, Add student, Allot room, Record fee, Complaints), collapsed sidebar on mobile, `prefers-reduced-motion` support, HTML escaping, demo data rendering, credit line "Crafted by Manav Kumar · 26UCES0302" (subtle, in sidebar footer).
- Test with the real demo data (10 students, 7 rooms) and take screenshots of every page at desktop (1440px) and mobile (390px) width. Actually look at the screenshots and fix spacing/alignment problems you see. Iterate at least twice.

## Design direction: colourful modern dashboard, big-company polish

Think Stripe Dashboard / Linear / Ramp: light, airy, confident colour used with discipline.

### Colour system (define tokens, use them consistently)
- Light background: warm off-white (#F7F8FA range), white cards, hairline borders (#E5E7EB range) instead of heavy shadows.
- One strong primary (deep indigo or teal — pick one and commit), plus a small set of SEMANTIC colours used only where they mean something: green = paid/available, amber = partial/warning, red = overdue/full, blue = info/occupied. Colour must carry information, not decorate.
- KPI cards each get their own restrained colour treatment (tinted icon chip + coloured value or top border) — colourful, but like a finance product, not a toy. NO rainbow gradients, NO purple-blue gradient hero, NO neon glow, NO glassmorphism.
- Text: near-black headings (#111827), grey secondary (#6B7280), never pure black on pure white everywhere.

### Typography
- System font stack (-apple-system first, SF Pro on Mac). Clear hierarchy: page title 28–32px semibold, section titles 15–16px semibold, body 14px, captions/labels 12–13px uppercase-ish grey with letter-spacing where appropriate. Numbers in KPI cards: 28–36px, tabular figures, tight tracking. Line-height 1.4–1.6. No more than 3 font weights.

### Spacing & layout (this is where "professional" is won)
- Strict 8pt spacing scale: 4 / 8 / 12 / 16 / 24 / 32 / 48. Every margin, padding, and gap must come from this scale. No random 13px/27px values.
- Consistent page padding, a max content width, and a real grid: KPI cards equal height, aligned baselines, gutters consistent everywhere.
- Cards: 12–16px radius (not 28px blobs), 20–24px internal padding, 1px border + one soft shadow max. Section spacing 32px. Form fields grouped with labels above, 16px between fields, helper text under fields where useful.
- Tables: proper header row (small caps grey), row dividers, right-aligned numbers, status pills with tinted backgrounds, comfortable row height (~44px), hover state. No default Streamlit dataframe look if you can build a cleaner HTML table safely (keep escaping).
- Sidebar: clean nav with icons (inline SVG, one consistent stroke style — NO emoji icons), active item clearly highlighted with primary tint, section labels, user/credit footer pinned at bottom.

### Make it interesting (data, not decoration)
- Dashboard: 4 KPI cards (students, occupancy %, fees collected, balance outstanding) with small trend/context lines computed from REAL data (e.g. "9 of 19 beds", "50% of billed"). No fake percentages or invented trends.
- Add 2 real charts from the data: fee collection (collected vs outstanding donut or bar) and room occupancy by room (horizontal bars with capacity). Use clean custom SVG or Streamlit charts styled to match; label axes/values; colour-code full/partial/empty rooms.
- "Rooms at a glance" as a tidy grid of room tiles with occupancy bars and status pills. "Fees outstanding" as a ranked list with avatar initials, amount, and a subtle progress bar of paid vs total.
- Students page: search/filter bar, student cards or table with avatar initials in coloured chips (colour derived deterministically from name), course, room pill, fee progress.
- Empty states: simple, helpful, one line + action hint. No giant illustrations.

### Motion (tasteful, product-like)
- Subtle only: 150–250ms ease transitions on hover/focus, cards lift 1–2px max, page content fades in once. NO ambient drifting gradients, NO pulsing glows, NO bouncing. Respect `prefers-reduced-motion`. Motion must never restart annoyingly on Streamlit reruns or shift layout.

### Anti-AI-slop checklist (fail = redo)
- No purple/blue gradient backgrounds. No glassmorphism. No emoji as icons. No "✨" sparkle anything. No generic hero banner. No identical rounded blobs everywhere. No centred everything. No drop shadows on every element. No more than ~6 colours total. If it looks like a Dribbble AI concept, simplify until it looks like a shipped product.

## Process
Tokenmaxx and swarm agents if you can: (1) design auditor — screenshot current app, list what looks AI/boring; (2) design-system agent — tokens, spacing, type scale; (3) Streamlit engineer — implement; (4) QA — run all 27 tests + screenshot every page desktop/mobile and critique spacing/alignment against the 8pt scale; (5) final reviewer — anti-slop checklist. If no sub-agents, do these roles sequentially and show your work.

## Deliver
1. Complete updated `streamlit_app.py`.
2. Screenshots of every page (desktop + mobile) with the demo data.
3. Test report: 27/27 result, anything you changed in tests and why.
4. A short design note: palette, type scale, spacing scale, and what you removed to stop it looking AI-generated.
5. Confirm nothing in logic/messages/data behaviour changed.
