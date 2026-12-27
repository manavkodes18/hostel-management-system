# Test report: Streamlit app

Run: `python3 tests/test_streamlit_app.py` (or `pytest tests/test_streamlit_app.py -q`)
Result: **27 / 27 passed** (final run, exit 0). Re-run after the message-alignment and mobile-sidebar finishing pass: **27 / 27 passed** again.
Environment: Python 3.13, Streamlit 1.69.0, Linux sandbox with headless Chromium for screenshots.

Every UI test runs the real app through Streamlit's `AppTest` against a temporary copy of the app and `logic.py`, so the real `hostel_data.json` is never touched by tests.

## Sample data used for testing

Students and rooms are created through the UI during each test. The demo file (`hostel_data.json`) holds the following:

| ID | Name | Course | Fee (₹) | Paid (₹) | Balance (₹) | Room | Complaints |
|---|---|---|---|---|---|---|---|
| S001 | Asha Verma | B.Tech CSE | 45,000 | 45,000 | 0 | 101 | 0 |
| S002 | Ravi Kumar | MBA | 60,000 | 20,000 | 40,000 | 101 | 1 |
| S003 | Meena Joshi | B.Sc Physics | 30,000 | 10,000 | 20,000 | 104 | 1 |
| S004 | Arjun Singh | B.Tech ECE | 45,000 | 45,000 | 0 | 104 | 0 |
| S005 | Priya Sharma | BBA | 42,000 | 0 | 42,000 | 102 | 1 |
| S006 | Vikram Rao | M.Tech | 52,000 | 26,000 | 26,000 | 105 | 0 |
| S007 | Neha Gupta | B.Com | 28,000 | 0 | 28,000 | (none) | 0 |
| S008 | Karan Mehta | B.Tech Mech. | 45,000 | 15,000 | 30,000 | 201 | 0 |
| S009 | Sneha Iyer | MCA | 50,000 | 50,000 | 0 | 201 | 0 |
| S010 | Rohit Nair | B.Tech IT | 45,000 | 9,000 | 36,000 | 105 | 1 |

Rooms: 101 (2), 102 (2), 103 (2), 104 (3), 105 (3), 106 (3), 201 (4). Total 19 beds, 9 occupied, 10 free.

Totals on the dashboard: fees billed ₹4,42,000; collected ₹2,20,000 (50%); balance ₹2,22,000. Occupancy 47%.

## Five headline test cases: expected vs actual

| # | Scenario | Steps | Expected | Actual | Result |
|---|---|---|---|---|---|
| 1 | Zero or negative fee rejected | Add student, fee = -500 | Error "Total fee must be greater than zero." and no student saved | Same message, JSON unchanged | PASS |
| 2 | Room full refused across two tabs | Tab A fills Room 101 with S001 and S002. Tab B, opened earlier, tries S003 | Error "Could not allot room. Check the student ID, room number, whether the student already has a room, and whether the room is full." and S003 stays unallotted | Same message; S003 unallotted; Room 101 holds S001 and S002 | PASS |
| 3 | Overpayment refused | Record a payment greater than the balance | Error "Invalid amount. It must be positive and not more than the fee balance."; no change | Same; balance unchanged | PASS |
| 4 | Data survives reload | Add data, then start a new session | Fees, complaints, room numbers (as int) and occupants persist | Persisted; room numbers are int after reload | PASS |
| 5 | Stale tab does not double-book | Tab B shows S001 as available after Tab A allots S001 | Tab B's submit re-reads the file and refuses with "Could not allot room. Check the student ID, room number, whether the student already has a room, and whether the room is full." | Same message; JSON still shows S001 in 101 only | PASS |

## Full coverage list (all 27 tests)

Logic (`logic.py`)
- `test_logic_default_rooms_and_json_shape`: JSON keys and default rooms.
- `test_logic_persistence_keeps_fees_complaints_rooms_and_int_room_numbers`: round-trip save and load.
- `test_logic_rules_return_false_for_bad_operations`: bad operations return False and change nothing.

Helpers
- `test_helpers_validation_rules`, `test_helpers_escape_and_initials`, `test_helpers_metrics_and_filters`, `test_helpers_room_state`.
- `test_ring_html_is_self_contained`: regression test for the nested-card bug (see below).

App flows (AppTest)
- `test_fresh_start_creates_default_rooms_and_json`: missing file creates 101–103 (cap 2) and 104–105 (cap 3), and saves.
- `test_empty_states_render_without_errors`: every page with no data.
- `test_add_student_validation_then_success`: empty fields, duplicate ID, phone without digits, zero fee, success.
- `test_add_room_validation_and_success`: invalid numbers, duplicate room, success.
- `test_allot_room_flow_full_and_already_allotted`: unknown student or room, already allotted, success.
- `test_record_fee_partial_overpay_zero_and_new_balance`: balance before and after; overpay; zero amount.
- `test_record_fee_missing_student_is_handled`: payment button disabled until a student is chosen.
- `test_complaint_validation_and_saved`: empty complaint refused; saved complaint appears.
- `test_dashboard_metrics_match_data`: metrics equal values computed from the data.
- `test_student_name_is_html_escaped_on_screen`: names with HTML are escaped.
- `test_reload_from_json_on_new_session_keeps_data`.
- `test_external_change_is_picked_up_without_restart`: file edited on disk is picked up.
- `test_corrupt_file_is_backed_up_not_overwritten`.
- `test_structurally_invalid_json_is_handled`.
- `test_session_state_hostel_object_is_stable_across_reruns`.
- `test_every_page_renders_without_exception`.
- `test_html_blocks_are_balanced_on_every_page`: regression test for the nested-card bug.
- `test_two_tabs_full_room_is_refused` and `test_two_tabs_stale_allotment_is_blocked_by_disk_sync`: multi-session race handling.

## Bugs found and fixed

1. **Negative fee showed the wrong message.** Streamlit's `min_value=0` on the number input turned -500 into empty, so the user saw "Total fee is required." The widget minimums were removed, and the app's own validation now reports "Total fee must be greater than zero."
2. **Stale dropdown crashed the page.** If a room or student was taken in another tab, the dropdown label lookup raised a `KeyError`. Lookups now fall back to a readable label.
3. **Fee cards nested inside the Occupancy card.** `ring_html` opened a `<div>` and never closed it, which shifted every later closing tag. The ring now returns only its SVG. A regression test checks every HTML block on every page.
4. **Dark background covered only part of the screen.** The background was on the app container, which had zero height, so the page showed white behind the light text. The dark background and full-height layout now apply to the root, `html`, and `body`.
5. **Default Streamlit styling leaked through.** The sidebar radio showed default red dots, and the Deploy button was visible. Both are now styled or hidden, and the sidebar uses the blue accent.

Test-side bugs (not app bugs), fixed in the test file: the flash helper matched the word "hms-flash" inside the CSS block, Streamlit selectbox options are labels rather than values, and some tests set values that the UI cannot produce. These tests now use the two-tab scenarios that a real user can reach.

## Visual checks

Screenshots are in `screenshots/`: 01 dashboard, 02 students, 03 rooms, 04 add student, 05 allot, 06 fee, 07 complaints, 08 dashboard at 390 px width. Captured in headless Chromium on Linux, so the fonts are fallbacks. The Mac rendering will use SF Pro.

## Message wording decision (resolved)

Success and error messages in the Tkinter and Streamlit front ends have been
aligned back to the original console/Tkinter wording wherever an equivalent
message existed (for example "Student added successfully.", "A student with
this ID already exists.", "Room allotted successfully.", "Invalid amount. It
must be positive and not more than the fee balance.", and the original generic
allotment-failure message). New validation cases with no original equivalent
(for example "Total fee must be greater than zero." and "Phone number must
contain digits.") use one identical wording in both front ends. All three
interfaces now speak with one voice, and the test assertions were updated to
match.

## Mobile sidebar (fixed)

`st.set_page_config` now uses `initial_sidebar_state="collapsed"`, so on
phones the dashboard is visible first and the sidebar opens only when tapped.
Desktop behaviour is unchanged apart from the sidebar starting closed, and
the full test suite still passes.

## Known gaps and open items

- **Not deployed yet.** The public GitHub repository and Community Cloud
  deployment are handled as the final submission step.


## Restyle run (light colourful dashboard)

The Streamlit UI was restyled to a light, colourful modern dashboard (see
`DESIGN_NOTES.md`). Presentation only: logic, validation, message wording, and
data behaviour are unchanged. Two test assertions were updated for the new
markup: the KPI row class (`hms-kpis`) and its card count (4 KPI cards).
Re-run after the restyle and message re-alignment: **27 / 27 passed**.
New desktop (1440 px) and mobile (390 px) screenshots replace the previous
dark-theme captures in `screenshots/`.


## Typography revamp run

Professional webfonts (Inter for UI, Manrope for headings/KPI numbers,
JetBrains Mono for IDs and money) and a richer component styling pass
(button system, inputs, pills, sidebar, charts) were applied to
`streamlit_app.py`. Presentation only; message wording re-aligned to the
canonical console/Tkinter wording. Re-run: **27 / 27 passed**.
