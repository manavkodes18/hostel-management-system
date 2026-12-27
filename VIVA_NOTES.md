# Viva notes: Hostel Management System (Streamlit)

## 1. Architecture in one minute

Three layers, one rule: the business logic lives in one place.

- **Model (`logic.py`)**: `Person` (base class: name, phone), `Student(Person)` (ID, course, total fee, room, fee paid, complaints), `Room` (number, capacity, list of student IDs), `Hostel` (dictionaries of students and rooms, plus the operations and JSON save/load).
- **Storage (`hostel_data.json`)**: plain JSON with `students` and `rooms` lists. Shared by the console app, the Tkinter app, and the Streamlit app.
- **Views**: `main.py` (console), `tkinter_app.py` (desktop), and `streamlit_app.py` (web). Each calls `Hostel` methods. None of them reimplements a rule.

Why this matters for the viva: changing a rule (for example, the maximum fee) means editing one file, and all three front ends pick it up.

## 2. Class relationships (for the one-page diagram)

- `Student` **is-a** `Person` (inheritance; it calls `super().__init__(name, phone)`).
- `Hostel` **has-many** `Student` objects and `Room` objects (composition by dictionary, keyed by ID and room number).
- `Room` **refers to** students by ID, not by object. This keeps the JSON simple and avoids circular references.
- `Student.room_number` **refers to** a room number. The two sides are kept in sync by `Hostel.allot_room`.

## 3. How the Streamlit app works

- **Session state**: `st.session_state` holds the `Hostel` object, so it survives reruns and is not rebuilt on every click.
- **Forms**: each submission is a `st.form` with a callback. The callback runs before the page re-renders. It checks the input, applies the change through `logic.Hostel`, then saves.
- **Stale data**: before each action, the app compares the file's modification time with the last one it read. If another tab or the Tkinter app changed the file, the app reloads first. This prevents double bookings.
- **Double-submit protection**: the callback runs once per click, and form submission is a single action. Stable widget keys (for example `as_id`, `al_room`) stop Streamlit from losing or duplicating inputs.
- **Empty states**: every page explains what to do when there is no data. Dropdowns start with a "Choose ..." placeholder, so an empty list cannot submit a blank value.
- **Errors**: user mistakes produce a readable message (the flash banner). Tracebacks are never shown for expected cases.

## 4. Validation rules (where and why)

| Rule | Where |
|---|---|
| Empty or whitespace fields | App, before calling `logic` |
| Duplicate student ID or room number | `logic.add_student` and `logic.add_room` return False; app shows the message |
| Zero or negative fee, zero or negative capacity | App (the widget minimum was removed, see bug 1) |
| Overpayment and zero payments | `logic.record_fee` returns False; app shows the balance |
| Full room, already allotted student, missing student or room | `logic.allot_room` returns False; app checks the reason first to explain it |
| Corrupt JSON | `logic.load_from_file` returns False; app backs up the bad file and creates defaults |

## 5. Design decisions (talking points)

- **Light product dashboard**: off-white background, white cards, hairline borders, one indigo primary, and semantic status colours (green paid/available, amber partial, red due/full) so colour carries meaning. See `DESIGN_NOTES.md`.
- **Strict 8pt spacing scale** (4/8/12/16/24/32/48) and 12–16px card radii: consistent spacing and alignment are what make it look like a shipped product rather than a generated page.
- **SF font stack**: `-apple-system` first, so macOS uses SF Pro. Other systems fall back to Helvetica or Arial.
- **Motion with a rule**: animations run once, do not restart on every rerun, do not move the layout, and turn off under reduced motion.
- **No pastel or default look**: custom CSS, no Streamlit theme colours. The red default radio dot and the Deploy button were removed (bug 5).
- **One voice across front ends**: success/error messages in the Tkinter and Streamlit apps were aligned back to the original console/Tkinter wording (for example "Student added successfully." and "Invalid amount. It must be positive and not more than the fee balance."). New validation cases use identical wording in both GUIs, so all three interfaces say the same thing for the same outcome.
- **Mobile sidebar**: the Streamlit page config sets `initial_sidebar_state="collapsed"`, so phones show the dashboard first instead of the navigation covering the content.

## 6. Prompts and workflow (for the report)

The work followed a plan-build-test-fix loop, done in order:

1. **Audit**: read the original files (`logic.py`, `main.py`, `tkinter_app.py`) and listed bugs in the original Tkinter app. Confirmed these by running it: negative fees were accepted, zero-capacity rooms were accepted, and data was saved next to the working directory rather than the script.
2. **Tkinter redesign**: rebuilt the GUI on the same `logic.py`, with atomic saves and macOS shortcuts. Tested headlessly with scripted checks (about 58 checks).
3. **Streamlit first draft**: built the full app on `logic.py`, without duplicating rules.
4. **Test suite**: wrote 27 tests with `AppTest`. The first run had 16 passing and 7 failing.
5. **Fix and rerun**: fixed 5 app bugs (listed in `TEST_REPORT.md`) and several test-side bugs. Final run: 27 / 27.
6. **Visual check**: captured screenshots in headless Chromium. This found the blank-page problem, the nested-card layout bug, and default Streamlit styling. Each was fixed and re-captured.
7. **Demo data**: the demo JSON was written through `logic.py`, not by hand, so its format matches the other apps exactly.

Sub-agent roles (auditor, UI/UX, engineer, QA, reviewer) were carried out in sequence by the same process, since no separate agents were available.

Prompt-style summary for the report: "Audit the original code, list confirmed bugs, redesign the Tk GUI on the shared logic, then build a Streamlit app that imports `logic.py` only, test it with AppTest, fix failures, and capture screenshots."

## 7. Likely viva questions

- **Why does `Student` inherit from `Person`?** Name and phone are shared by any person in the hostel (students now, possibly wardens later). The subclass adds the student-specific fields.
- **Why store room occupants as IDs and not objects?** JSON cannot hold object references, and IDs keep the two sides easy to check and easy to save.
- **Why does the app reload from disk?** The data can be changed by another tab or by the Tkinter app. Reloading first stops two users from booking the same bed.
- **Why `st.session_state` and not a global?** Each browser session gets its own state, and reruns do not recreate the `Hostel` object.
- **What happens if the JSON is corrupt?** The bad file is copied to a timestamped backup, then defaults are created. No data is overwritten silently.
- **How would you add a database?** Replace the `save_to_file` and `load_from_file` methods in `logic.py`. The UI does not change.
- **How is double-submit prevented?** Each form submits once per click. Callbacks validate and apply the change in one step before the next rerun.

## 8. Deployment notes

- Public GitHub repository with `streamlit_app.py`, `logic.py`, `requirements.txt`, `hostel_data.json`, and the README.
- On share.streamlit.io, set the main file to `streamlit_app.py`.
- **Storage caveat**: the cloud filesystem can reset when the app restarts or redeploys. Edits made in the live app may disappear. Say this in the submission and the demo. The fix is a hosted database, which would only change `logic.py`.
