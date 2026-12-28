# Hostel Management System — Project Report

**Name:** Manav Kumar
**Student ID:** 26UCES0302
**Project:** Hostel Management System (OOP Project, due 10 January 2027)
**GitHub repository:** https://github.com/manavkodes18/hostel-management-system
**Live web app:** https://hostel-os.streamlit.app/

## 1. Objective

Build one small object-oriented application and put it online: a hostel
management system that can add students, allot rooms, record fee payments,
and log complaints, with all data saved in a SQLite database. The same core logic
is presented through three interfaces — a console menu (`main.py`), a Tkinter
desktop app (`tkinter_app.py`), and a Streamlit web app
(`streamlit_app.py`) deployed on Streamlit Community Cloud.

## 2. Design

The system is modelled with four classes:

- **`Person`** — base class holding the shared attributes `name` and `phone`.
- **`Student(Person)`** — inherits from `Person` (calling
  `super().__init__(name, phone)`) and adds `student_id`, `course`,
  `room_number`, `total_fee`, `fee_paid`, and `complaints`, with
  `fee_balance()` and `add_complaint()` methods.
- **`Room`** — `room_number`, `capacity`, and the list of resident student
  IDs, with `has_space()`, `add_student()`, `remove_student()`, and
  `available_beds()`.
- **`Hostel`** — owns dictionaries of all students (keyed by student ID) and
  rooms (keyed by room number) and provides the operations `add_student`,
  `add_room`, `allot_room`, `record_fee`, and `add_complaint`, plus SQLite
  persistence through `save_to_file` and `load_from_file`. Each of `Student`
  and `Room` converts to and from a dictionary with `to_dict`/`from_dict`
  class methods.

**Class diagram:** see [`docs/class_diagram.svg`](docs/class_diagram.svg)
(one-page printable version) and [`docs/class_diagram.md`](docs/class_diagram.md)
(Mermaid source). In short: `Student` **is-a** `Person` (inheritance);
`Hostel` **has-many** `Student` and `Room` objects (composition);
`Student.room_number` and `Room.student_ids` refer to each other and are kept
consistent by `Hostel.allot_room`.

## 3. Architecture

The project follows a simple layered design: **one logic layer, three front
ends**.

- **Logic layer (`logic.py`)** — every business rule lives here exactly once:
  duplicate IDs are rejected, a full room cannot accept another student, a
  student who already has a room cannot be allotted a second one, and fee
  payments must be positive and no more than the outstanding balance. Each
  operation returns `True`/`False` so callers can report success or failure.
- **Storage (`hostel.db`)** — SQLite database with `students`, `rooms`, `room_students` and `complaints` tables
  lists. Students and rooms are stored as lists of dictionaries (not keyed
  objects) so room numbers stay integers after reloading. The desktop and web
  apps save atomically and back up a corrupt file instead of overwriting it.
- **Front ends** — `main.py` (console menu), `tkinter_app.py` (desktop GUI
  with dashboard, tables, and action pages), and `streamlit_app.py` (web app
  with the same pages, dropdowns, metric cards, and occupancy bars). None of
  them reimplements a rule; they collect input, call `Hostel` methods, and
  show the result using identical success/error message wording in all three
  interfaces. Changing a rule therefore means editing one file.

The web app additionally reloads the database if it changed on disk, so two
open browser tabs (or the desktop app) cannot double-book the same bed.

## 4. Features

1. **Add student** with ID, name, phone, course, and total fee; duplicate IDs
   and invalid fees are rejected.
2. **Allot room** from dropdowns of unallotted students and rooms with free
   beds; full rooms and already-allotted students are refused.
3. **Record fee** with the current balance shown before payment and the new
   balance after; overpayments are refused.
4. **Add complaint**, saved against the student's record.
5. **Dashboard and views** — total students, rooms, occupancy, fees billed,
   collected, and outstanding; student table with search/filter; room cards
   with occupancy bars.
6. **Persistence** — every successful change is saved to `hostel.db`
   immediately and reloaded on startup. Default rooms 101–105 are created on
   first run.

## 5. Screenshots

Web app (Streamlit):

- Dashboard: ![Dashboard](screenshots/01_dashboard.png)
- Students: ![Students](screenshots/02_students.png)
- Rooms: ![Rooms](screenshots/03_rooms.png)
- Add student: ![Add student](screenshots/04_add_student.png)
- Allot room: ![Allot room](screenshots/05_allot.png)
- Record fee: ![Record fee](screenshots/06_fee.png)
- Complaints: ![Complaints](screenshots/07_complaints.png)
- Dashboard on mobile: ![Dashboard on mobile](screenshots/08_dashboard_mobile.png)

## 6. Test cases

The automated suite (`tests/test_streamlit_app.py`, 27 tests) covers the logic
layer, validation helpers, and the real Streamlit UI. All 27 tests pass; the
console app was also exercised end-to-end (add → allot → fee → complaint →
view → restart → data reloaded). Five headline cases:

| # | Scenario | Steps | Expected | Actual | Result |
|---|---|---|---|---|---|
| 1 | Zero or negative fee rejected | Add student with total fee = -500 | Error "Total fee must be greater than zero." and no student saved | Same message; database unchanged | PASS |
| 2 | Room full refused across two tabs | Tab A fills Room 101 with S001 and S002; Tab B, opened earlier, tries to allot S003 to Room 101 | Error "Could not allot room. Check the student ID, room number, whether the student already has a room, and whether the room is full." and S003 stays unallotted | Same message; S003 unallotted; Room 101 holds S001 and S002 | PASS |
| 3 | Overpayment refused | Record a payment greater than the student's balance | Error "Invalid amount. It must be positive and not more than the fee balance." and no change | Same message; balance unchanged | PASS |
| 4 | Data survives reload | Add students, allot a room, record a fee, add a complaint, then start a new session | Fees, complaints, room numbers (as integers), and occupants persist | Persisted exactly; room numbers are integers after reload | PASS |
| 5 | Stale tab does not double-book | Tab B still offers S001 after Tab A allots S001 to Room 101; submit in Tab B | Tab B re-reads the file and refuses with "Could not allot room. Check the student ID, room number, whether the student already has a room, and whether the room is full." | Same message; database still shows S001 in Room 101 only | PASS |

Full details, sample data, and bugs found during testing are in
[`TEST_REPORT.md`](TEST_REPORT.md).

## 7. Prompts used

The project was built module by module with an AI assistant (Muse), in a
plan → build → test → fix loop:

1. **Logic modules (boilerplate-first):** for each class (`Person`/`Student`,
   `Room`, `Hostel` core), the assistant provided boilerplate with TODOs and a
   test harness; I filled in the code, the assistant reviewed and corrected it
   with me, and only the corrected code was saved into `logic.py`.
2. **SQLite persistence and the console/Tkinter apps:** built the same way,
   moving to direct code with explanation for the save/load module, the
   console menu in `main.py`, and the first Tkinter app.
3. **Streamlit web app (vibe coding, as the brief requires):** I gave a
   detailed prompt (saved as `streamlit_prompt.md` during development)
   asking the AI to inspect the existing project files, reuse `logic.py`
   without duplicating rules, swarm specialist roles (codebase auditor,
   UI/UX designer, Streamlit engineer, QA tester, reviewer), build an
   Apple-inspired, motion-rich, screenshot-worthy interface with a subtle
   personal credit, test every flow against sample database data including edge
   cases, and return the app, `requirements.txt`, demo data, and a test
   report. I then read and tested the generated code myself.
4. **Finishing pass:** align success/error message wording across all three
   front ends, fix the mobile sidebar behaviour, re-run the full test suite,
   and prepare the class diagram, README, and this report.

## 8. Deployment and storage caveat

The web app is deployed on Streamlit Community Cloud from the public GitHub
repository (links at the top of this report), with `streamlit_app.py` as the
main file and `streamlit==1.69.0` in `requirements.txt`.

**Storage caveat:** Community Cloud's filesystem is not permanent. Edits made
in the live app are written to `hostel.db` on that server, but the file
may reset when the app restarts, sleeps, or is redeployed, and changes are not
written back to GitHub. This is acceptable for the demo; a production version
would move storage to a hosted database, which would only require changing
the save/load methods in `logic.py` — the three front ends would not change.

---

Crafted by Manav Kumar · 26UCES0302
