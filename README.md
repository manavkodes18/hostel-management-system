# Hostel Management System

**Manav Kumar · 26UCES0302 · OOP Project (due 10 January 2027)**

A small object-oriented hostel management application with one shared business
layer and three front ends: a console menu, a Tkinter desktop app, and a
Streamlit web app. All three read and write the same SQLite database (`hostel.db`), so
data entered in one app appears in the others.

- **GitHub repository:** https://github.com/manavkodes18/hostel-management-system
- **Live web app:** https://hostel-os.streamlit.app/

## Features

1. **Add student** — ID, name, phone, course, and total fee.
2. **Allot room** — assign a student to a room with free beds.
3. **Record fee** — log a payment against a student's balance.
4. **Add complaint** — save a complaint against a student's record.
5. **View students and rooms** — occupancy, fee balances, and complaints.
6. **SQLite persistence** — data is saved to `hostel.db` after every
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
| `Hostel` | Owns the student and room dictionaries; add/allot/fee/complaint operations and SQLite save/load. |

See [`docs/class_diagram.md`](docs/class_diagram.md) (Mermaid) and
[`docs/class_diagram.svg`](docs/class_diagram.svg) (printable one-page diagram).

## Project files

| File | Purpose |
|---|---|
| `logic.py` | Shared model and business rules (`Person`, `Student`, `Room`, `Hostel`), SQLite persistence. |
| `main.py` | Console menu app. |
| `tkinter_app.py` | Tkinter desktop app (dashboard, students, rooms, actions). |
| `streamlit_app.py` | Streamlit web app (dashboard, students, rooms, actions). |
| `hostel.db` | SQLite database with demo data: 10 students, 7 rooms. |
| `requirements.txt` | `streamlit==1.69.0` (only needed for the web app). |
| `docs/` | One-page class diagram (Markdown/Mermaid and SVG). |
| `screenshots/` | Screenshots of the web app for the report. |
| `.streamlit/config.toml` | Light theme for Streamlit's built-in widgets. |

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

Or use the deployed app: https://hostel-os.streamlit.app/

## Deployment

The web app is deployed on Streamlit Community Cloud from the public GitHub
repository above, with `streamlit_app.py` as the main file.

**Storage caveat:** Community Cloud's filesystem is not permanent. Edits made
in the live app are written to `hostel.db` on that server, but the file
may reset when the app restarts, sleeps, or is redeployed, and changes are not
written back to GitHub. That is acceptable for this demo; a production version
would move storage to a hosted database, which would only require changing the
save/load methods in `logic.py`.

## Data behaviour

- On startup each front end loads `hostel.db`. If it is missing, the
  default rooms are created and saved.
- Every successful change is saved immediately. The desktop and web apps save
  atomically (write to a temporary file, then replace), so a crash cannot
  leave a half-written database.
- If the data file is corrupt, the desktop and web apps keep a backup copy
  before creating a fresh file, so data is never silently overwritten.
- The web app reloads the file if it changed on disk (for example after an
  edit in the desktop app), which prevents stale-tab double bookings.

---

Crafted by Manav Kumar · 26UCES0302
