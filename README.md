# Hostel Management System

**Manav Kumar · 26UCES0302 · OOP Project (due 10 January 2027)**

A small object-oriented hostel management application with one shared business
layer and three front ends: a console menu, a Tkinter desktop app, and a
Streamlit web app. All three read and write the same `hostel_data.json`, so
data entered in one app appears in the others.

- **GitHub repository:** https://github.com/manavkodes18/hostel-management-system
- **Live web app:** https://hostel-os.streamlit.app/

## Features

1. **Add student** — ID, name, phone, course, and total fee.
2. **Allot room** — assign a student to a room with free beds.
3. **Record fee** — log a payment against a student's balance.
4. **Add complaint** — save a complaint against a student's record.
5. **View students and rooms** — occupancy, fee balances, and complaints.
6. **JSON persistence** — data is saved to `hostel_data.json` after every
   successful change and reloaded on startup.

Rooms 101, 102, and 103 (capacity 2) and rooms 104 and 105 (capacity 3) are
created automatically the first time any front end runs without a data file.
More rooms can be added from the desktop and web apps.

## Architecture

All business rules live in `logic.py`. The three front ends only collect
input, call `Hostel` methods, and display the result — including identical
success and error message wording across the console, desktop, and web apps.

| Class | Role |
|---|---|
| `Person` | Base class: `name`, `phone`. |
| `Student(Person)` | Student ID, course, room number, total fee, fee paid, complaints; `fee_balance()` and `add_complaint()`. |
| `Room` | Room number, capacity, resident student IDs; space checks and occupancy. |
| `Hostel` | Owns the student and room dictionaries; add/allot/fee/complaint operations and JSON save/load. |

See [`docs/class_diagram.md`](docs/class_diagram.md) (Mermaid) and
[`docs/class_diagram.svg`](docs/class_diagram.svg) (printable one-page diagram).

## Project files

| File | Purpose |
|---|---|
| `logic.py` | Shared model and business rules (`Person`, `Student`, `Room`, `Hostel`), JSON persistence. |
| `main.py` | Console menu app. |
| `tkinter_app.py` | Tkinter desktop app (dashboard, students, rooms, actions). |
| `streamlit_app.py` | Streamlit web app (dashboard, students, rooms, actions). |
| `hostel_data.json` | Demo data: 10 students, 7 rooms. |
| `requirements.txt` | `streamlit==1.69.0` (only needed for the web app). |
| `tests/test_streamlit_app.py` | 27 automated tests: logic, helpers, and Streamlit UI flows. |
| `docs/` | One-page class diagram (Markdown/Mermaid and SVG). |
| `screenshots/` | Screenshots of the web app for the report. |
| `REPORT.md` | Short submission report. |
| `DESIGN_NOTES.md` | Web app palette, type scale, and spacing scale. |
| `.streamlit/config.toml` | Light theme for Streamlit's built-in widgets. |
| `TEST_REPORT.md`, `VIVA_NOTES.md` | Detailed test results and viva preparation notes. |

## Run the console app

No dependencies beyond Python 3:

```bash
cd hostel-management-system
python3 main.py
```

## Run the desktop app (Tkinter)

Tkinter ships with Python on macOS and Windows:

```bash
cd hostel-management-system
python3 tkinter_app.py
```

## Run the web app (Streamlit)

```bash
cd hostel-management-system
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run streamlit_app.py
```

Then open <http://localhost:8501>. The sidebar starts collapsed, which keeps
the dashboard visible first on phones; use the arrow in the top-left to open
navigation.

## Run the tests

```bash
pip install pytest
python3 -m pytest tests/test_streamlit_app.py -q
```

All 27 tests pass. They exercise the logic layer, validation helpers, and the
real Streamlit UI through Streamlit's `AppTest`, always against a temporary
copy of the data file. See [`TEST_REPORT.md`](TEST_REPORT.md).

## Deployment

The web app is deployed on Streamlit Community Cloud from the public GitHub
repository above, with `streamlit_app.py` as the main file.

**Storage caveat:** Community Cloud's filesystem is not permanent. Edits made
in the live app are written to `hostel_data.json` on that server, but the file
may reset when the app restarts, sleeps, or is redeployed, and changes are not
written back to GitHub. That is acceptable for this demo; a production version
would move storage to a hosted database, which would only require changing the
save/load methods in `logic.py`.

## Data behaviour

- On startup each front end loads `hostel_data.json`. If it is missing, the
  default rooms are created and saved.
- Every successful change is saved immediately. The desktop and web apps save
  atomically (write to a temporary file, then replace), so a crash cannot
  leave half-written JSON.
- If the data file is corrupt, the desktop and web apps keep a backup copy
  before creating a fresh file, so data is never silently overwritten.
- The web app reloads the file if it changed on disk (for example after an
  edit in the desktop app), which prevents stale-tab double bookings.

---

Crafted by Manav Kumar · 26UCES0302
