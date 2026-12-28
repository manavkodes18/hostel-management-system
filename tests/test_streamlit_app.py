"""
Tests for the Hostel Management project.

Run from the project folder:
    python -m pytest -q            (or)   python tests/test_streamlit_app.py

Each UI test copies streamlit_app.py and logic.py into a temporary folder,
so the real hostel.db is never touched by the tests.
"""

import json
import os
import shutil
import sys
import tempfile

PROJECT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, PROJECT_DIR)

from logic import Hostel, Room, Student  # noqa: E402
from streamlit.testing.v1 import AppTest  # noqa: E402


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def make_workspace():
    """Fresh temporary copy of the app. Returns (folder, script_path)."""
    folder = tempfile.mkdtemp(prefix="hms_test_")
    for name in ("streamlit_app.py", "logic.py"):
        shutil.copy(os.path.join(PROJECT_DIR, name), folder)
    return folder, os.path.join(folder, "streamlit_app.py")


def start_app(folder_script):
    at = AppTest.from_file(folder_script, default_timeout=30)
    at.run()
    return at


def json_path(folder):
    return os.path.join(folder, "hostel.db")


def read_json(folder):
    """Read the SQLite database back into the old dict shape for assertions."""
    hostel = Hostel()
    assert hostel.load_from_file(json_path(folder))
    return {
        "students": [student.to_dict() for student in hostel.students.values()],
        "rooms": [room.to_dict() for room in hostel.rooms.values()],
    }


def flashes(at):
    """Text of every flash banner currently on screen (HTML tags stripped)."""
    import re
    out = []
    for md in at.markdown:
        if 'class="hms-flash ' in md.value:
            out.append(re.sub(r"<[^>]+>", "", md.value).strip())
    return out


def last_flash(at):
    items = flashes(at)
    return items[-1] if items else ""


def click(at, label):
    matches = [b for b in at.button if b.label == label]
    assert matches, f"button '{label}' not found; buttons = {[b.label for b in at.button]}"
    matches[0].click().run()


def no_exceptions(at):
    assert not at.exception, f"app raised: {[e.value for e in at.exception]}"


def go(at, page):
    at.sidebar.radio(key="nav").set_value(page).run()
    no_exceptions(at)


def add_student_via_ui(at, sid, name="Test Name", phone="9000000001", course="B.Tech", fee=45000):
    go(at, "Add student")
    at.text_input(key="as_id").input(sid)
    at.text_input(key="as_name").input(name)
    at.text_input(key="as_phone").input(phone)
    at.text_input(key="as_course").input(course)
    at.number_input(key="as_fee").set_value(fee)
    click(at, "Save student")
    no_exceptions(at)


# ---------------------------------------------------------------------------
# 1. logic.py (the business layer the app relies on)
# ---------------------------------------------------------------------------

def test_logic_default_rooms_and_sqlite_shape():
    folder = tempfile.mkdtemp()
    h = Hostel()
    for number, cap in [(101, 2), (102, 2), (103, 2), (104, 3), (105, 3)]:
        h.add_room(number, cap)
    h.add_student(Student("S001", "Asha", "9876543210", "B.Tech", 45000))
    h.save_to_file(json_path(folder))

    data = read_json(folder)
    assert set(data) == {"students", "rooms"}
    assert data["students"][0] == {
        "student_id": "S001", "name": "Asha", "phone": "9876543210", "course": "B.Tech",
        "total_fee": 45000, "room_number": None, "fee_paid": 0, "complaints": [],
    }
    assert data["rooms"][0] == {"room_number": 101, "capacity": 2, "student_ids": []}


def test_logic_persistence_keeps_fees_complaints_rooms_and_int_room_numbers():
    folder = tempfile.mkdtemp()
    h = Hostel()
    h.add_room(101, 2)
    h.add_student(Student("S001", "Asha", "9876543210", "B.Tech", 45000))
    assert h.allot_room("S001", 101)
    assert h.record_fee("S001", 15000)
    h.add_complaint("S001", "Water leakage")
    h.save_to_file(json_path(folder))

    reloaded = Hostel()
    assert reloaded.load_from_file(json_path(folder))
    s = reloaded.students["S001"]
    assert s.room_number == 101 and s.fee_paid == 15000 and s.complaints == ["Water leakage"]
    assert isinstance(s.room_number, int)
    assert list(reloaded.rooms) == [101] and isinstance(list(reloaded.rooms)[0], int)
    assert reloaded.rooms[101].student_ids == ["S001"]


def test_logic_rules_return_false_for_bad_operations():
    h = Hostel()
    h.add_room(101, 1)
    h.add_room(102, 2)
    h.add_student(Student("S001", "A", "1", "C", 1000))
    h.add_student(Student("S002", "B", "1", "C", 1000))
    assert h.add_student(Student("S001", "dup", "1", "C", 1)) is False
    assert h.add_room(101, 5) is False
    assert h.allot_room("S001", 101) is True
    assert h.allot_room("S001", 102) is False        # already allotted
    assert h.allot_room("S002", 101) is False        # room full
    assert h.allot_room("S999", 102) is False        # missing student
    assert h.allot_room("S002", 999) is False        # missing room
    assert h.record_fee("S002", 1001) is False       # overpayment
    assert h.record_fee("S002", 0) is False          # zero payment
    assert h.add_complaint("S999", "x") is False     # missing student


# ---------------------------------------------------------------------------
# 2. pure helpers in streamlit_app.py
# ---------------------------------------------------------------------------

def import_app_module():
    folder, script = make_workspace()
    sys.path.insert(0, folder)
    import importlib
    import streamlit_app  # noqa: F401
    return importlib.reload(sys.modules["streamlit_app"])


def test_helpers_validation_rules():
    app = import_app_module()
    assert app.as_positive_int("45,000", "Fee") == 45000
    assert app.as_positive_int(12, "Fee") == 12
    for bad in [None, "", "   ", "abc", "1.5", "0", "-5"]:
        try:
            app.as_positive_int(bad, "Fee")
        except app.FormError:
            continue
        raise AssertionError(f"expected FormError for {bad!r}")
    try:
        app.require_text("   ", "Name")
    except app.FormError as exc:
        assert "Name is required" in str(exc)
    else:
        raise AssertionError("whitespace-only name must be rejected")


def test_helpers_escape_and_initials():
    app = import_app_module()
    assert app.esc("<img src=x onerror=alert(1)>") == "&lt;img src=x onerror=alert(1)&gt;"
    assert app.esc("a\nb") == "a b"
    assert app.initials("Asha Verma") == "AV"
    assert app.initials("Ravi") == "RA"
    assert app.initials("   ") == "?"


def test_helpers_metrics_and_filters():
    app = import_app_module()
    h = Hostel()
    h.add_room(101, 2)
    h.add_room(102, 3)
    h.add_student(Student("S001", "Asha Verma", "9876543210", "B.Tech", 45000))
    h.add_student(Student("S002", "Ravi Kumar", "9123456780", "MBA", 60000))
    h.allot_room("S001", 101)
    h.record_fee("S001", 20000)
    h.record_fee("S002", 60000)
    m = app.hostel_metrics(h)
    assert m["students"] == 2 and m["rooms"] == 2
    assert m["total_beds"] == 5 and m["occupied"] == 1 and m["available"] == 4
    assert round(m["occupancy"], 1) == 20.0
    assert m["billed"] == 105000 and m["collected"] == 80000 and m["balance"] == 25000
    assert m["owing"] == 1

    students = list(h.students.values())
    assert [s.student_id for s in app.filter_students(students, "ravi", "All students")] == ["S002"]
    assert [s.student_id for s in app.filter_students(students, "101", "All students")] == ["S001"]
    assert [s.student_id for s in app.filter_students(students, "", "No room yet")] == ["S002"]
    assert [s.student_id for s in app.filter_students(students, "", "Fees pending")] == ["S001"]
    assert [s.student_id for s in app.filter_students(students, "", "Fees cleared")] == ["S002"]


def test_helpers_room_state():
    app = import_app_module()
    r = Room(101, 2)
    assert app.room_state(r) == ("Empty", "muted")
    r.add_student("S1")
    assert app.room_state(r) == ("1 free", "ok")
    r.add_student("S2")
    assert app.room_state(r) == ("Full", "bad")


# ---------------------------------------------------------------------------
# 3. the Streamlit app end to end (AppTest drives the real UI)
# ---------------------------------------------------------------------------

def test_fresh_start_creates_default_rooms_and_db():
    folder, script = make_workspace()
    at = start_app(script)
    no_exceptions(at)
    data = read_json(folder)
    assert [(r["room_number"], r["capacity"]) for r in data["rooms"]] == [
        (101, 2), (102, 2), (103, 2), (104, 3), (105, 3)]
    assert data["students"] == []


def test_empty_states_render_without_errors():
    folder, script = make_workspace()
    at = start_app(script)
    for page in ["Dashboard", "Students", "Rooms", "Add student", "Allot room", "Record fee", "Complaints"]:
        go(at, page)
    go(at, "Students")
    assert any("No students yet" in m.value for m in at.markdown)
    go(at, "Record fee")
    assert any("No students yet" in m.value for m in at.markdown)
    go(at, "Allot room")
    assert any("No students to allot" in m.value for m in at.markdown)


def test_add_student_validation_then_success():
    folder, script = make_workspace()
    at = start_app(script)
    go(at, "Add student")

    # whitespace-only name
    at.text_input(key="as_id").input("S001")
    at.text_input(key="as_name").input("   ")
    at.text_input(key="as_phone").input("9000000001")
    at.text_input(key="as_course").input("B.Tech")
    at.number_input(key="as_fee").set_value(45000)
    click(at, "Save student")
    assert "Please fill in all student fields." in last_flash(at)

    # zero fee
    at.text_input(key="as_name").input("Asha")
    at.number_input(key="as_fee").set_value(0)
    click(at, "Save student")
    assert "greater than zero" in last_flash(at)

    # negative fee
    at.number_input(key="as_fee").set_value(-500)
    click(at, "Save student")
    assert "greater than zero" in last_flash(at)

    # phone without digits
    at.text_input(key="as_phone").input("call me")
    at.number_input(key="as_fee").set_value(45000)
    click(at, "Save student")
    assert "digits" in last_flash(at)
    assert read_json(folder)["students"] == []

    # valid
    at.text_input(key="as_phone").input("9876543210")
    click(at, "Save student")
    no_exceptions(at)
    assert "Student added successfully." in last_flash(at)
    students = read_json(folder)["students"]
    assert len(students) == 1 and students[0]["total_fee"] == 45000
    assert at.text_input(key="as_id").value == ""          # form cleared
    assert at.number_input(key="as_fee").value is None

    # duplicate ID
    add_student_via_ui(at, "S001", name="Someone Else")
    assert "already exists" in last_flash(at)
    assert len(read_json(folder)["students"]) == 1


def test_student_name_is_html_escaped_on_screen():
    folder, script = make_workspace()
    at = start_app(script)
    add_student_via_ui(at, "S010", name="<img src=x onerror=alert(1)>")
    no_exceptions(at)
    go(at, "Students")
    page_html = " ".join(m.value for m in at.markdown)
    assert "&lt;img" in page_html
    assert "<img src=x" not in page_html


def test_add_room_validation_and_success():
    folder, script = make_workspace()
    at = start_app(script)
    go(at, "Rooms")
    at.number_input(key="ar_number").set_value(101)
    at.number_input(key="ar_capacity").set_value(2)
    click(at, "Add room")
    assert "already exists" in last_flash(at)

    at.number_input(key="ar_number").set_value(-3)
    at.number_input(key="ar_capacity").set_value(2)
    click(at, "Add room")
    assert "greater than zero" in last_flash(at)

    at.number_input(key="ar_number").set_value(106)
    at.number_input(key="ar_capacity").set_value(0)
    click(at, "Add room")
    assert "greater than zero" in last_flash(at)

    at.number_input(key="ar_number").set_value(106)
    at.number_input(key="ar_capacity").set_value(4)
    click(at, "Add room")
    assert "Room added successfully." in last_flash(at)
    rooms = {r["room_number"]: r for r in read_json(folder)["rooms"]}
    assert rooms[106]["capacity"] == 4
    assert all(isinstance(n, int) for n in rooms)


def test_allot_room_flow_full_and_already_allotted():
    folder, script = make_workspace()
    at = start_app(script)
    add_student_via_ui(at, "S001", name="Asha Verma")
    add_student_via_ui(at, "S002", name="Ravi Kumar")
    add_student_via_ui(at, "S003", name="Meena Joshi")

    go(at, "Allot room")
    labels = list(at.selectbox(key="al_student").options)
    assert [x for x in labels if x.startswith("S")] == [
        "S001 \u00b7 Asha Verma", "S002 \u00b7 Ravi Kumar", "S003 \u00b7 Meena Joshi"]

    at.selectbox(key="al_student").set_value("S001")
    at.selectbox(key="al_room").set_value(101)
    click(at, "Allot room")
    assert "Room allotted successfully." in last_flash(at)
    data = read_json(folder)
    assert [s for s in data["students"] if s["student_id"] == "S001"][0]["room_number"] == 101
    assert {r["room_number"]: r["student_ids"] for r in data["rooms"]}[101] == ["S001"]

    # stale dropdown check: allotted student is no longer offered
    assert not any(x.startswith("S001") for x in at.selectbox(key="al_student").options)

    # fill room 101 (capacity 2) then try a third student
    at.selectbox(key="al_student").set_value("S002")
    at.selectbox(key="al_room").set_value(101)
    click(at, "Allot room")
    assert "Room allotted successfully." in last_flash(at)
    assert not any(x.startswith("Room 101") for x in at.selectbox(key="al_room").options)

    # a full room is never offered in the dropdown; the full-room guard is tested in the two-tab test below


def test_two_tabs_full_room_is_refused():
    """Tab B still shows room 101 with a free bed. Tab A fills it. Tab B's submit must be refused."""
    folder, script = make_workspace()
    tab_a = start_app(script)
    for sid, name in [("S001", "Asha Verma"), ("S002", "Ravi Kumar"), ("S003", "Meena Joshi")]:
        add_student_via_ui(tab_a, sid, name=name)
    tab_b = start_app(script)
    go(tab_b, "Allot room")

    go(tab_a, "Allot room")
    for sid in ["S001", "S002"]:
        tab_a.selectbox(key="al_student").set_value(sid)
        tab_a.selectbox(key="al_room").set_value(101)
        click(tab_a, "Allot room")
        assert "Room allotted successfully." in last_flash(tab_a)

    tab_b.selectbox(key="al_student").set_value("S003")
    tab_b.selectbox(key="al_room").set_value(101)
    click(tab_b, "Allot room")
    no_exceptions(tab_b)
    assert "Could not allot room." in last_flash(tab_b)
    students = {s["student_id"]: s for s in read_json(folder)["students"]}
    assert students["S003"]["room_number"] is None
    assert {r["room_number"]: r["student_ids"] for r in read_json(folder)["rooms"]}[101] == ["S001", "S002"]


def test_two_tabs_stale_allotment_is_blocked_by_disk_sync():
    """Tab B has an old dropdown that still offers S001. Tab A allots S001 first.
    Tab B's submit must re-read the file and refuse, not double-book the student."""
    folder, script = make_workspace()
    tab_a = start_app(script)
    add_student_via_ui(tab_a, "S001", name="Asha Verma")
    add_student_via_ui(tab_a, "S002", name="Ravi Kumar")
    tab_b = start_app(script)               # opened before the allotment
    go(tab_b, "Allot room")

    go(tab_a, "Allot room")
    tab_a.selectbox(key="al_student").set_value("S001")
    tab_a.selectbox(key="al_room").set_value(101)
    click(tab_a, "Allot room")
    assert "Room allotted successfully." in last_flash(tab_a)

    tab_b.selectbox(key="al_student").set_value("S001")
    tab_b.selectbox(key="al_room").set_value(102)
    click(tab_b, "Allot room")
    no_exceptions(tab_b)
    assert "Could not allot room." in last_flash(tab_b)
    data = read_json(folder)
    assert [s for s in data["students"] if s["student_id"] == "S001"][0]["room_number"] == 101
    assert {r["room_number"]: r["student_ids"] for r in data["rooms"]}[102] == []


def test_record_fee_partial_overpay_zero_and_new_balance():
    folder, script = make_workspace()
    at = start_app(script)
    add_student_via_ui(at, "S001", name="Asha Verma", fee=45000)

    go(at, "Record fee")
    at.selectbox(key="fe_student").set_value("S001").run()
    at.number_input(key="fe_amount").set_value(0)
    click(at, "Record payment")
    assert "greater than zero" in last_flash(at)

    at.number_input(key="fe_amount").set_value(50000)
    click(at, "Record payment")
    assert "Invalid amount. It must be positive and not more than the fee balance." in last_flash(at)
    assert read_json(folder)["students"][0]["fee_paid"] == 0

    at.number_input(key="fe_amount").set_value(15000)
    click(at, "Record payment")
    message = last_flash(at)
    assert "Fee recorded. New fee balance: 30000" in message
    assert read_json(folder)["students"][0]["fee_paid"] == 15000

    at.number_input(key="fe_amount").set_value(30000)
    click(at, "Record payment")
    assert "Fee recorded. New fee balance: 0" in last_flash(at)
    assert read_json(folder)["students"][0]["fee_paid"] == 45000


def test_record_fee_missing_student_is_handled():
    folder, script = make_workspace()
    at = start_app(script)
    add_student_via_ui(at, "S001")
    go(at, "Record fee")
    at.selectbox(key="fe_student").set_value(None).run()
    no_exceptions(at)
    pay = [b for b in at.button if b.label == "Record payment"]
    assert pay and pay[0].disabled, "payment button must be disabled until a student is chosen"


def test_complaint_validation_and_saved():
    folder, script = make_workspace()
    at = start_app(script)
    add_student_via_ui(at, "S001", name="Asha Verma")
    go(at, "Complaints")
    at.selectbox(key="cp_student").set_value("S001")
    at.text_area(key="cp_text").input("   ")
    click(at, "Log complaint")
    assert "Please enter a complaint." in last_flash(at)

    at.text_area(key="cp_text").input("Water leakage in bathroom")
    click(at, "Log complaint")
    assert "Complaint added successfully." in last_flash(at)
    assert read_json(folder)["students"][0]["complaints"] == ["Water leakage in bathroom"]
    assert at.text_area(key="cp_text").value == ""


def test_dashboard_metrics_match_data():
    folder, script = make_workspace()
    at = start_app(script)
    add_student_via_ui(at, "S001", fee=45000)
    add_student_via_ui(at, "S002", fee=60000)
    go(at, "Allot room")
    at.selectbox(key="al_student").set_value("S001")
    at.selectbox(key="al_room").set_value(101)
    click(at, "Allot room")
    go(at, "Record fee")
    at.selectbox(key="fe_student").set_value("S002").run()
    at.number_input(key="fe_amount").set_value(10000)
    click(at, "Record payment")
    go(at, "Dashboard")
    text = " ".join(m.value for m in at.markdown)
    # 2 students; 1 occupied of 12 beds (2+2+2+3+3); 11 available
    assert '>2</div>' in text                   # Students metric
    assert '>1</div>' in text                   # Occupied beds metric
    assert '>11</div>' in text                  # Available beds metric
    assert "1 of 12" in text                    # occupancy card
    assert "\u20b910,000" in text              # fees collected = 10000
    assert "\u20b995,000" in text              # fee balance = 45000 + 60000 - 10000


def test_reload_from_db_on_new_session_keeps_data():
    folder, script = make_workspace()
    at = start_app(script)
    add_student_via_ui(at, "S001", name="Asha Verma")
    at2 = start_app(script)
    go(at2, "Students")
    assert "Asha Verma" in " ".join(m.value for m in at2.markdown)


def test_external_change_is_picked_up_without_restart():
    folder, script = make_workspace()
    at = start_app(script)
    add_student_via_ui(at, "S001", name="Asha Verma")

    # simulate the Tkinter / CLI app saving a new student to the same file
    other = Hostel()
    other.load_from_file(json_path(folder))
    other.add_student(Student("S777", "External Student", "9000000000", "BCA", 30000))
    other.save_to_file(json_path(folder))

    at.run()
    no_exceptions(at)
    assert "S777" in at.session_state["hostel"].students


def test_corrupt_file_is_backed_up_not_overwritten():
    folder, script = make_workspace()
    with open(json_path(folder), "w", encoding="utf-8") as fh:
        fh.write("{ this is not json")
    at = start_app(script)
    no_exceptions(at)
    assert "could not be read" in last_flash(at)
    backups = [f for f in os.listdir(folder) if f.startswith("hostel.db.corrupt-")]
    assert len(backups) == 1
    with open(os.path.join(folder, backups[0]), encoding="utf-8") as fh:
        assert fh.read() == "{ this is not json"
    assert len(read_json(folder)["rooms"]) == 5


def test_structurally_invalid_db_is_handled():
    folder, script = make_workspace()
    with open(json_path(folder), "w", encoding="utf-8") as fh:
        json.dump({"unexpected": True}, fh)
    at = start_app(script)
    no_exceptions(at)
    assert "could not be read" in last_flash(at)


def test_session_state_hostel_object_is_stable_across_reruns():
    folder, script = make_workspace()
    at = start_app(script)
    first = id(at.session_state["hostel"])
    for page in ["Students", "Rooms", "Dashboard"]:
        go(at, page)
    assert id(at.session_state["hostel"]) == first


def test_every_page_renders_without_exception():
    folder, script = make_workspace()
    at = start_app(script)
    add_student_via_ui(at, "S001", name="Asha Verma")
    for page in ["Dashboard", "Students", "Rooms", "Add student", "Allot room", "Record fee", "Complaints"]:
        go(at, page)


def test_html_blocks_are_balanced_on_every_page():
    """Regression: an unclosed <div> in ring_html nested the fee cards inside the Occupancy card.
    Every hms- HTML block on every page must open and close the same number of divs."""
    folder, script = make_workspace()
    at = start_app(script)
    add_student_via_ui(at, "S001", name="Asha Verma")
    add_student_via_ui(at, "S002", name="Ravi Kumar")
    for page in ["Dashboard", "Students", "Rooms", "Add student", "Allot room", "Record fee", "Complaints"]:
        go(at, page)
        for md in at.markdown:
            v = md.value
            if "hms-" in v and 'class="hms-flash' not in v:
                opened, closed = v.count("<div"), v.count("</div>")
                assert opened == closed, f"{page}: {opened} <div> vs {closed} </div> in {v[:120]!r}"
    go(at, "Dashboard")
    grid = [md.value for md in at.markdown if 'class="hms-kpis"' in md.value]
    assert grid, "dashboard KPI grid not found"
    assert grid[0].count('class="hms-card') == 4, "KPI grid must hold exactly four top-level cards"


def test_ring_html_is_self_contained():
    app = import_app_module()
    frag = app.ring_html(47.4, 0.3)
    assert frag.count("<svg") == 1 and frag.count("</svg>") == 1
    assert "<div" not in frag and "</div>" not in frag


# ---------------------------------------------------------------------------
# runner (so the file also works without pytest)
# ---------------------------------------------------------------------------

def _run_all():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = []
    for test in tests:
        try:
            test()
            print(f"PASS  {test.__name__}")
        except Exception as exc:  # report every failure, keep going
            import traceback
            failed.append(test.__name__)
            tb = traceback.extract_tb(exc.__traceback__)
            where = f"line {tb[-1].lineno}: {tb[-1].line}" if tb else ""
            print(f"FAIL  {test.__name__}: {type(exc).__name__} {exc} | {where}")
    print(f"\n{len(tests) - len(failed)}/{len(tests)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(_run_all())
