"""
Hostel Management System - Streamlit web app.

Business rules (students, rooms, allotment, fees, complaints) live in logic.py.
This file only does: the web UI, input validation with friendly messages,
and saving to hostel_data.json after every successful change.

Run locally:   streamlit run streamlit_app.py
"""

import html
import os
import sys
from datetime import datetime

import streamlit as st

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from logic import Hostel, Student  # noqa: E402  (single source of truth)

DATA_FILE = os.path.join(BASE_DIR, "hostel_data.json")
DATA_FILE_NAME = os.path.basename(DATA_FILE)
CURRENCY = "\u20b9"

PAGE_NAMES = ["Dashboard", "Students", "Rooms", "Add student", "Allot room", "Record fee", "Complaints"]
STUDENT_FILTERS = ["All students", "Has a room", "No room yet", "Fees pending", "Fees cleared"]

# Widget keys. Keeping them in one place makes callbacks easy to read.
K_NAV = "nav"
K_SEARCH = "student_search"
K_FILTER = "student_filter"
K_AS = {"id": "as_id", "name": "as_name", "phone": "as_phone", "course": "as_course", "fee": "as_fee"}
K_AR = {"number": "ar_number", "capacity": "ar_capacity"}
K_AL = {"student": "al_student", "room": "al_room"}
K_FE = {"student": "fe_student", "amount": "fe_amount"}
K_CP = {"student": "cp_student", "text": "cp_text"}

TONES = {
    "blue": "#0A84FF",
    "violet": "#5E5CE6",
    "green": "#30D158",
    "teal": "#64D2FF",
    "amber": "#FFD60A",
    "red": "#FF453A",
}

ICONS = {
    "users": '<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/>'
             '<path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    "door": '<rect x="5" y="2" width="14" height="20" rx="2"/><path d="M12 2v20"/><path d="M9 12h.01"/>',
    "bed": '<path d="M2 4v16"/><path d="M2 8h18a2 2 0 0 1 2 2v10"/><path d="M2 17h20"/><path d="M6 8v9"/>',
    "check": '<path d="M20 6L9 17l-5-5"/>',
    "chart": '<path d="M3 3v18h18"/><path d="M7 14l4-4 3 3 5-6"/>',
    "wallet": '<path d="M19 7V5a2 2 0 0 0-2-2H5a2 2 0 0 0 0 4h15a1 1 0 0 1 1 1v4"/>'
              '<path d="M3 5v14a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1v-4"/><path d="M17 14h.01"/>',
    "alert": '<circle cx="12" cy="12" r="10"/><path d="M12 8v4"/><path d="M12 16h.01"/>',
    "message": '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
    "search": '<circle cx="11" cy="11" r="8"/><path d="M21 21l-4.35-4.35"/>',
    "home": '<path d="M3 10.5L12 3l9 7.5"/><path d="M5 9.5V21h14V9.5"/>',
    "link": '<path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/>'
            '<path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/>',
    "user-plus": '<path d="M16 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="8.5" cy="7" r="4"/>'
                 '<path d="M20 8v6M23 11h-6"/>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
}


# ---------------------------------------------------------------------------
# Small pure helpers (no Streamlit calls, easy to test)
# ---------------------------------------------------------------------------

class FormError(Exception):
    """Invalid user input. The message is shown to the user, never a traceback."""


def esc(value):
    """Escape user-provided text before putting it into HTML."""
    return html.escape(str(value), quote=True).replace("\n", " ")


def compact(markup):
    """Join lines without blank lines so Streamlit's markdown keeps the HTML as one block."""
    return " ".join(line.strip() for line in markup.splitlines() if line.strip())


def show_html(markup):
    st.markdown(compact(markup), unsafe_allow_html=True)


def svg(name, size=18):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24" '
            f'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
            f'stroke-linejoin="round" aria-hidden="true">{ICONS[name]}</svg>')


def money(amount):
    return f"{CURRENCY}{int(amount):,}"


def initials(name):
    parts = [p for p in name.split() if p]
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def require_text(value, label):
    text = (value or "").strip()
    if not text:
        raise FormError(f"{label} is required.")
    return text


def as_positive_int(value, label):
    """Accepts ints, floats or text like '45,000'. Returns a positive int or raises FormError."""
    if value is None or (isinstance(value, str) and not value.strip()):
        raise FormError(f"{label} is required.")
    try:
        number = float(str(value).strip().replace(",", "").replace(CURRENCY, ""))
    except ValueError:
        raise FormError(f"{label} must be a number.") from None
    if not number.is_integer():
        raise FormError(f"{label} must be a number.")
    if number <= 0:
        raise FormError(f"{label} must be greater than zero.")
    return int(number)


def room_state(room):
    """Returns (label, tone) describing how full a room is."""
    occupied = len(room.student_ids)
    if occupied >= room.capacity:
        return "Full", "bad"
    if occupied == 0:
        return "Empty", "muted"
    return f"{room.available_beds()} free", "ok"


def hostel_metrics(hostel):
    students = list(hostel.students.values())
    rooms = list(hostel.rooms.values())
    total_beds = sum(r.capacity for r in rooms)
    occupied = sum(len(r.student_ids) for r in rooms)
    billed = sum(s.total_fee for s in students)
    collected = sum(s.fee_paid for s in students)
    return {
        "students": len(students),
        "allotted": sum(1 for s in students if s.room_number is not None),
        "owing": sum(1 for s in students if s.fee_balance() > 0),
        "rooms": len(rooms),
        "total_beds": total_beds,
        "occupied": occupied,
        "available": total_beds - occupied,
        "occupancy": (occupied * 100 / total_beds) if total_beds else 0.0,
        "billed": billed,
        "collected": collected,
        "collected_pct": (collected * 100 / billed) if billed else 0.0,
        "balance": sum(s.fee_balance() for s in students),
        "complaints": sum(len(s.complaints) for s in students),
    }


def filter_students(students, query, flt):
    q = query.strip().lower()
    result = []
    for s in students:
        if flt == "Has a room" and s.room_number is None:
            continue
        if flt == "No room yet" and s.room_number is not None:
            continue
        if flt == "Fees pending" and s.fee_balance() <= 0:
            continue
        if flt == "Fees cleared" and s.fee_balance() > 0:
            continue
        if q:
            haystack = " ".join([s.student_id, s.name, s.phone, s.course,
                                 str(s.room_number or "")]).lower()
            if q not in haystack:
                continue
        result.append(s)
    return result


# ---------------------------------------------------------------------------
# Persistence (same JSON format as main.py and tkinter_app.py)
# ---------------------------------------------------------------------------

def create_default_rooms(hostel):
    hostel.add_room(101, 2)
    hostel.add_room(102, 2)
    hostel.add_room(103, 2)
    hostel.add_room(104, 3)
    hostel.add_room(105, 3)


def file_mtime():
    try:
        return os.path.getmtime(DATA_FILE)
    except OSError:
        return None


def save_hostel(hostel):
    """Write to a temp file, then swap it in, so a crash cannot leave half-written JSON."""
    tmp_path = DATA_FILE + ".tmp"
    hostel.save_to_file(tmp_path)
    os.replace(tmp_path, DATA_FILE)
    st.session_state.data_mtime = file_mtime()


def load_hostel():
    """Load hostel_data.json. Returns (hostel, warning_or_None). Never raises for bad content."""
    hostel = Hostel()
    if not os.path.exists(DATA_FILE):
        create_default_rooms(hostel)
        save_hostel(hostel)
        return hostel, None

    try:
        if hostel.load_from_file(DATA_FILE):
            return hostel, None
    except Exception:  # structurally invalid JSON (missing keys, wrong types)
        pass

    # Unreadable file: keep a copy instead of silently overwriting the user's data.
    backup = DATA_FILE + datetime.now().strftime(".corrupt-%Y%m%d-%H%M%S")
    try:
        os.replace(DATA_FILE, backup)
        note = f" The old file was kept as {os.path.basename(backup)}."
    except OSError:
        note = ""
    hostel = Hostel()
    create_default_rooms(hostel)
    save_hostel(hostel)
    return hostel, "The saved data could not be read, so a fresh file was created." + note


def sync_from_disk():
    """If another browser tab (or the desktop app) changed the JSON file, reload it."""
    mtime = file_mtime()
    if mtime is None or st.session_state.get("data_mtime") == mtime:
        return
    fresh = Hostel()
    try:
        loaded = fresh.load_from_file(DATA_FILE)
    except Exception:
        loaded = False
    if loaded:
        st.session_state.hostel = fresh
    st.session_state.data_mtime = mtime


def init_state():
    ss = st.session_state
    if "hostel" in ss:
        sync_from_disk()
        return
    ss.flash = []
    try:
        hostel, warning = load_hostel()
    except OSError as exc:
        hostel = Hostel()
        create_default_rooms(hostel)
        warning = f"{DATA_FILE_NAME} could not be opened ({exc}). Changes will not be saved."
    ss.hostel = hostel
    ss.data_mtime = file_mtime()
    if warning:
        flash("error", warning)


# ---------------------------------------------------------------------------
# Messages and actions (callbacks run before the page re-renders)
# ---------------------------------------------------------------------------

def flash(kind, message):
    st.session_state.setdefault("flash", []).append((kind, message))


def commit(message):
    """Save after a successful change and show a success message."""
    try:
        save_hostel(st.session_state.hostel)
    except OSError as exc:
        flash("error", f"Change made, but saving failed: {exc}")
        return False
    flash("success", message)
    return True


def on_add_student():
    sync_from_disk()
    ss = st.session_state
    hostel = ss.hostel
    if not all((ss.get(K_AS[key]) or "").strip() for key in ("id", "name", "phone", "course")):
        flash("error", "Please fill in all student fields.")
        return
    student_id = require_text(ss.get(K_AS["id"]), "Student ID")
    name = require_text(ss.get(K_AS["name"]), "Full name")
    phone = require_text(ss.get(K_AS["phone"]), "Phone")
    course = require_text(ss.get(K_AS["course"]), "Course")
    try:
        fee = as_positive_int(ss.get(K_AS["fee"]), "Total fee")
    except FormError as exc:
        flash("error", str(exc))
        return
    if not any(ch.isdigit() for ch in phone):
        flash("error", "Phone number must contain digits.")
        return
    if student_id in hostel.students:
        flash("error", "A student with this ID already exists.")
        return

    hostel.add_student(Student(student_id, name, phone, course, fee))
    ss[K_AS["id"]] = ""
    ss[K_AS["name"]] = ""
    ss[K_AS["phone"]] = ""
    ss[K_AS["course"]] = ""
    ss[K_AS["fee"]] = None
    commit("Student added successfully.")


def on_add_room():
    sync_from_disk()
    ss = st.session_state
    hostel = ss.hostel
    try:
        number = as_positive_int(ss.get(K_AR["number"]), "Room number")
        capacity = as_positive_int(ss.get(K_AR["capacity"]), "Capacity")
    except FormError as exc:
        flash("error", str(exc))
        return
    if number in hostel.rooms:
        flash("error", "A room with this number already exists.")
        return

    hostel.add_room(number, capacity)
    ss[K_AR["number"]] = None
    ss[K_AR["capacity"]] = None
    commit("Room added successfully.")


def on_allot():
    sync_from_disk()
    ss = st.session_state
    hostel = ss.hostel
    student_id = ss.get(K_AL["student"])
    room_number = ss.get(K_AL["room"])
    if student_id is None:
        flash("error", "Please choose a student.")
        return
    if room_number is None:
        flash("error", "Please choose a room with free beds.")
        return

    student = hostel.students.get(student_id)
    room = hostel.rooms.get(room_number)
    if student is None:
        flash("error", "Student not found.")
        return
    if room is None:
        flash("error", "Could not allot room. Check the student ID, room number, "
              "whether the student already has a room, and whether the room is full.")
        return
    if student.room_number is not None:
        flash("error", "Could not allot room. Check the student ID, room number, "
              "whether the student already has a room, and whether the room is full.")
        return
    if not room.has_space():
        flash("error", "Could not allot room. Check the student ID, room number, "
              "whether the student already has a room, and whether the room is full.")
        return
    if not hostel.allot_room(student_id, room_number):
        flash("error", "Could not allot room. Check the student ID, room number, "
              "whether the student already has a room, and whether the room is full.")
        return

    ss[K_AL["student"]] = None
    ss[K_AL["room"]] = None
    commit("Room allotted successfully.")


def on_record_fee():
    sync_from_disk()
    ss = st.session_state
    hostel = ss.hostel
    student = hostel.students.get(ss.get(K_FE["student"]))
    if student is None:
        flash("error", "Please choose a student.")
        return
    try:
        amount = as_positive_int(ss.get(K_FE["amount"]), "Amount")
    except FormError as exc:
        flash("error", str(exc))
        return

    before = student.fee_balance()
    if before <= 0:
        flash("error", "Invalid amount. It must be positive and not more than the fee balance.")
        return
    if amount > before:
        flash("error", "Invalid amount. It must be positive and not more than the fee balance.")
        return
    if not hostel.record_fee(student.student_id, amount):
        flash("error", "Invalid amount. It must be positive and not more than the fee balance.")
        return

    ss[K_FE["amount"]] = None
    commit(f"Fee recorded. New fee balance: {student.fee_balance()}")


def on_add_complaint():
    sync_from_disk()
    ss = st.session_state
    hostel = ss.hostel
    student = hostel.students.get(ss.get(K_CP["student"]))
    if student is None:
        flash("error", "Please choose a student.")
        return
    text = (ss.get(K_CP["text"]) or "").strip()
    if not text:
        flash("error", "Please enter a complaint.")
        return

    hostel.add_complaint(student.student_id, text)
    ss[K_CP["text"]] = ""
    commit("Complaint added successfully.")


# ---------------------------------------------------------------------------
# Visual design (Apple-inspired dark graphite, glass cards, motion)
# ---------------------------------------------------------------------------

CSS = """
<style>
:root {
  --ink: #F5F5F7; --ink-2: #A1A1A6; --ink-3: #6E6E73;
  --line: rgba(255,255,255,0.085); --blue: #0A84FF; --blue-2: #64B5FF;
  --green: #30D158; --amber: #FFD60A; --red: #FF453A;
  --font: -apple-system, BlinkMacSystemFont, "SF Pro Display", "SF Pro Text", "Helvetica Neue", Arial, sans-serif;
  --ease: cubic-bezier(0.2, 0.8, 0.2, 1);
}
html, body, .stApp, .stApp button, .stApp input, .stApp textarea, .stApp label, .stApp p { font-family: var(--font) !important; }
html, body { background: #07080B !important; color-scheme: dark; min-height: 100%; }
[data-testid="stApp"], [data-testid="stAppViewContainer"], [data-testid="stMain"] { min-height: 100vh !important; }
.stApp { position: relative; isolation: isolate; min-height: 100vh; background: #07080B !important; color: var(--ink); }
.stApp::before { content: ""; position: fixed; inset: -30%; z-index: -1; pointer-events: none;
  background: radial-gradient(40% 35% at 18% 14%, rgba(10,132,255,0.22), transparent 70%),
              radial-gradient(34% 30% at 86% 8%, rgba(100,181,255,0.13), transparent 70%),
              radial-gradient(46% 40% at 62% 96%, rgba(48,209,88,0.07), transparent 70%);
  animation: hmsDrift 26s ease-in-out infinite alternate; }
@keyframes hmsDrift { 0% { transform: translate3d(-2%, -1%, 0) scale(1); } 100% { transform: translate3d(3%, 2%, 0) scale(1.08); } }
[data-testid="stAppViewContainer"], [data-testid="stMain"], [data-testid="stHeader"], .main, .block-container { background: transparent !important; }
.block-container { padding-top: 2.2rem !important; padding-bottom: 3rem !important; max-width: 1280px; }
[data-testid="stHeader"] { height: 0 !important; }

[data-testid="stSidebar"] { background: rgba(12,14,18,0.78) !important; backdrop-filter: blur(22px) saturate(140%); border-right: 1px solid var(--line) !important; }
[data-testid="stSidebar"] .block-container { padding-top: 1.6rem !important; }
.hms-brand { display: flex; align-items: center; gap: 12px; padding: 4px 8px 22px; }
.hms-logo { width: 40px; height: 40px; border-radius: 13px; display: flex; align-items: center; justify-content: center; color: #fff; background: linear-gradient(135deg, #2D8CFF, #5E5CE6); box-shadow: 0 10px 24px rgba(10,132,255,0.35), inset 0 1px 0 rgba(255,255,255,0.3); }
.hms-brand-name { font-size: 19px; font-weight: 650; letter-spacing: -0.02em; color: var(--ink); line-height: 1.1; }
.hms-brand-sub { font-size: 12px; color: var(--ink-3); letter-spacing: 0.01em; }
label[data-testid="stRadioOption"] { padding: 10px 14px; margin: 3px 0; border-radius: 14px; border: 1px solid transparent; transition: background 0.2s var(--ease), box-shadow 0.25s var(--ease), transform 0.2s var(--ease); cursor: pointer; }
label[data-testid="stRadioOption"]:hover { background: rgba(255,255,255,0.06); transform: translateX(2px); }
label[data-testid="stRadioOption"]:has(input:checked) { background: linear-gradient(180deg, #2D8CFF, #0A7CF0); box-shadow: 0 10px 24px rgba(10,132,255,0.35), inset 0 1px 0 rgba(255,255,255,0.25); }
label[data-testid="stRadioOption"] > div > div:first-child { display: none !important; }
[data-testid="stAppDeployButton"], .stAppDeployButton { display: none !important; }
[data-testid="stSidebar"] label[data-testid="stRadioOption"] p { font-size: 15px !important; font-weight: 500 !important; color: var(--ink) !important; }
.hms-side-stat { margin: 18px 6px 6px; padding: 12px 14px; border-radius: 16px; background: rgba(255,255,255,0.04); border: 1px solid var(--line); font-size: 13px; color: var(--ink-2); }
.hms-side-stat b { color: var(--ink); font-weight: 650; }
.hms-credit { margin: 26px 6px 0; font-size: 12px; color: var(--ink-3); letter-spacing: 0.01em; line-height: 1.5; }
.hms-credit b { color: var(--ink-2); font-weight: 600; }
.hms-credit span { display: inline-block; margin-left: 6px; padding: 1px 7px; border-radius: 999px; border: 1px solid var(--line); font-size: 11px; color: var(--ink-3); }

.hms-hero { padding: 6px 2px 22px; }
.hms-eyebrow { font-size: 12px; font-weight: 600; letter-spacing: 0.14em; text-transform: uppercase; color: var(--blue-2); margin-bottom: 6px; }
.hms-hero h1 { font-size: 46px; font-weight: 700; letter-spacing: -0.035em; line-height: 1.05; margin: 0 0 8px; background: linear-gradient(180deg, #FFFFFF 30%, #8E8E93 100%); -webkit-background-clip: text; background-clip: text; color: transparent; }
.hms-hero p { font-size: 16px; color: var(--ink-2); margin: 0; letter-spacing: -0.005em; }

.hms-card { position: relative; background: linear-gradient(180deg, rgba(255,255,255,0.075), rgba(255,255,255,0.03)); border: 1px solid var(--line); border-radius: 22px; padding: 20px 22px; backdrop-filter: blur(18px) saturate(140%); box-shadow: 0 14px 36px rgba(0,0,0,0.38), inset 0 1px 0 rgba(255,255,255,0.05); transition: transform 0.35s var(--ease), box-shadow 0.35s var(--ease), border-color 0.35s var(--ease); }
.hms-card:hover { transform: translateY(-3px); border-color: rgba(255,255,255,0.16); box-shadow: 0 24px 54px rgba(0,0,0,0.5), inset 0 1px 0 rgba(255,255,255,0.08); }
.hms-rise { animation: hmsRise 0.7s var(--ease) backwards; animation-delay: var(--d, 0s); }
@keyframes hmsRise { from { opacity: 0; transform: translateY(14px) scale(0.985); } to { opacity: 1; transform: none; } }

.hms-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap: 16px; margin-bottom: 16px; }
.hms-grid.tight { grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); }
.hms-split { display: grid; grid-template-columns: 1.25fr 1fr; gap: 16px; margin-top: 4px; }
@media (max-width: 900px) { .hms-split { grid-template-columns: 1fr; } .hms-hero h1 { font-size: 34px !important; } }

.hms-section { font-size: 17px; font-weight: 650; letter-spacing: -0.015em; margin: 6px 0 4px; color: var(--ink); }
.hms-sub-note { font-size: 13px; color: var(--ink-3); margin-bottom: 14px; }
.hms-metric-top { display: flex; align-items: center; gap: 10px; margin-bottom: 14px; }
.hms-ico { width: 34px; height: 34px; border-radius: 11px; display: inline-flex; align-items: center; justify-content: center; color: var(--c); background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.08); }
.hms-cap { font-size: 12px; font-weight: 600; letter-spacing: 0.08em; text-transform: uppercase; color: var(--ink-3); }
.hms-metric-val { font-size: 36px; font-weight: 700; letter-spacing: -0.03em; line-height: 1.05; color: var(--ink); font-variant-numeric: tabular-nums; animation: hmsRise 0.8s var(--ease) backwards; animation-delay: var(--d, 0s); }
.hms-metric-sub { margin-top: 6px; font-size: 13px; color: var(--ink-2); }
.hms-ring-wrap { display: flex; align-items: center; gap: 16px; }
.hms-ring { width: 92px; height: 92px; flex: 0 0 auto; animation: hmsRise 0.9s var(--ease) backwards; animation-delay: var(--d, 0s); }
.hms-ring .trk { fill: none; stroke: rgba(255,255,255,0.08); stroke-width: 10; }
.hms-ring .arc { fill: none; stroke: url(#hmsGrad); stroke-width: 10; stroke-linecap: round; }
.hms-ring text { fill: var(--ink); font-size: 22px; font-weight: 700; }

.hms-bar { height: 8px; border-radius: 999px; background: rgba(255,255,255,0.08); overflow: hidden; margin: 8px 0 2px; }
.hms-bar > span { display: block; height: 100%; border-radius: 999px; background: linear-gradient(90deg, var(--blue), var(--blue-2)); transform-origin: left center; animation: hmsGrow 1.1s var(--ease) backwards; animation-delay: var(--d, 0s); box-shadow: 0 0 12px rgba(10,132,255,0.45); }
.hms-bar.ok > span { background: linear-gradient(90deg, #30D158, #7CF29A); box-shadow: 0 0 12px rgba(48,209,88,0.4); }
.hms-bar.warn > span { background: linear-gradient(90deg, #FF9F0A, #FFD60A); box-shadow: 0 0 12px rgba(255,214,10,0.35); }
.hms-bar.bad > span { background: linear-gradient(90deg, #FF453A, #FF7A70); box-shadow: 0 0 12px rgba(255,69,58,0.4); }
@keyframes hmsGrow { from { transform: scaleX(0); } to { transform: scaleX(1); } }

.hms-pill { display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 600; letter-spacing: 0.01em; white-space: nowrap; color: var(--ink-2); background: rgba(255,255,255,0.07); border: 1px solid rgba(255,255,255,0.09); }
.hms-pill.ok { color: var(--green); background: rgba(48,209,88,0.12); border-color: rgba(48,209,88,0.28); }
.hms-pill.bad { color: #FF8A82; background: rgba(255,69,58,0.13); border-color: rgba(255,69,58,0.3); }
.hms-pill.warn { color: var(--amber); background: rgba(255,214,10,0.12); border-color: rgba(255,214,10,0.28); }
.hms-pill.info { color: var(--blue-2); background: rgba(10,132,255,0.14); border-color: rgba(10,132,255,0.3); }
.hms-pill.muted { color: var(--ink-3); }

.hms-avatar { width: 44px; height: 44px; min-width: 44px; border-radius: 15px; display: inline-flex; align-items: center; justify-content: center; font-weight: 700; font-size: 15px; letter-spacing: 0.02em; color: #fff; background: linear-gradient(135deg, #2D8CFF, #5E5CE6); box-shadow: inset 0 1px 0 rgba(255,255,255,0.3), 0 8px 18px rgba(10,132,255,0.25); }
.hms-avatar.sm { width: 34px; height: 34px; min-width: 34px; border-radius: 11px; font-size: 12px; }
.hms-avatar.muted { background: linear-gradient(135deg, #3A3A3C, #2C2C2E); box-shadow: none; }
.hms-top { display: flex; align-items: center; gap: 14px; }
.hms-grow { flex: 1; min-width: 0; }
.hms-name { font-size: 17px; font-weight: 650; letter-spacing: -0.015em; color: var(--ink); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.hms-meta { font-size: 13px; color: var(--ink-3); margin-top: 2px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.hms-chips { display: flex; flex-wrap: wrap; gap: 6px; margin: 14px 0 4px; }
.hms-fee-line { display: flex; justify-content: space-between; font-size: 13px; color: var(--ink-2); margin-top: 14px; font-variant-numeric: tabular-nums; }
.hms-note { margin-top: 12px; font-size: 13px; color: var(--ink-2); line-height: 1.5; }
.hms-complaint { margin-top: 10px; padding: 10px 12px; border-radius: 14px; background: rgba(255,69,58,0.08); border: 1px solid rgba(255,69,58,0.18); font-size: 13px; color: #FFD2CE; line-height: 1.45; }
.hms-complaint.feed { background: rgba(255,255,255,0.04); border-color: var(--line); color: var(--ink); }
.hms-occ { display: flex; align-items: center; gap: 10px; padding: 8px 0; border-top: 1px solid var(--line); }
.hms-occ:first-child { border-top: 0; }
.hms-room-title { font-size: 22px; font-weight: 700; letter-spacing: -0.025em; color: var(--ink); }
.hms-room-meta { font-size: 13px; color: var(--ink-3); margin-top: 3px; }
.hms-beds { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 16px; }
.hms-bed { width: 22px; height: 22px; border-radius: 7px; border: 1.5px dashed rgba(255,255,255,0.22); transition: transform 0.25s var(--ease); }
.hms-bed.on { border: 0; background: linear-gradient(135deg, #2D8CFF, #5E5CE6); box-shadow: 0 4px 12px rgba(10,132,255,0.35); animation: hmsPop 0.5s var(--ease) backwards; }
@keyframes hmsPop { from { transform: scale(0.4); opacity: 0; } 70% { transform: scale(1.12); } to { transform: scale(1); opacity: 1; } }
.hms-row { display: flex; align-items: center; gap: 14px; padding: 12px 0; border-top: 1px solid var(--line); }
.hms-row:first-child { border-top: 0; padding-top: 2px; }
.hms-row-label { width: 96px; font-size: 14px; font-weight: 600; color: var(--ink); white-space: nowrap; }
.hms-row-count { width: 62px; text-align: right; font-size: 13px; color: var(--ink-2); font-variant-numeric: tabular-nums; }
.hms-row-main { flex: 1; min-width: 0; }

.hms-empty { text-align: center; padding: 42px 24px; border-radius: 24px; border: 1px dashed rgba(255,255,255,0.16); background: rgba(255,255,255,0.025); animation: hmsRise 0.7s var(--ease) backwards; }
.hms-empty .hms-ico { width: 56px; height: 56px; border-radius: 18px; margin-bottom: 14px; }
.hms-empty h3 { font-size: 20px; font-weight: 650; letter-spacing: -0.02em; margin: 0 0 6px; color: var(--ink); }
.hms-empty p { font-size: 14px; color: var(--ink-2); margin: 0 auto; max-width: 440px; line-height: 1.55; }

.hms-flash { display: flex; align-items: center; gap: 12px; padding: 14px 18px; margin: 0 0 18px; border-radius: 18px; border: 1px solid; font-size: 14.5px; font-weight: 500; backdrop-filter: blur(14px); animation: hmsRise 0.45s var(--ease) backwards; }
.hms-flash .hms-ico { width: 30px; height: 30px; min-width: 30px; border-radius: 10px; animation: hmsPop 0.6s 0.1s var(--ease) backwards; }
.hms-flash.success { background: rgba(48,209,88,0.12); border-color: rgba(48,209,88,0.35); color: #C9F7D6; box-shadow: 0 0 30px rgba(48,209,88,0.12); }
.hms-flash.success .hms-ico { color: var(--green); background: rgba(48,209,88,0.16); }
.hms-flash.error { background: rgba(255,69,58,0.11); border-color: rgba(255,69,58,0.35); color: #FFD9D6; }
.hms-flash.error .hms-ico { color: #FF8A82; background: rgba(255,69,58,0.16); }

.stButton > button, [data-testid="stFormSubmitButton"] > button { border-radius: 14px !important; border: 0 !important; background: linear-gradient(180deg, #2D8CFF 0%, #0A7CF0 100%) !important; color: #FFFFFF !important; font-weight: 600 !important; letter-spacing: -0.005em !important; padding: 0.55rem 1.25rem !important; min-height: 2.75rem; box-shadow: 0 8px 22px rgba(10,132,255,0.32), inset 0 1px 0 rgba(255,255,255,0.25) !important; transition: transform 0.18s var(--ease), box-shadow 0.25s var(--ease), filter 0.2s !important; }
.stButton > button:hover, [data-testid="stFormSubmitButton"] > button:hover { transform: translateY(-1px); filter: brightness(1.08); box-shadow: 0 12px 30px rgba(10,132,255,0.45), inset 0 1px 0 rgba(255,255,255,0.25) !important; color: #FFFFFF !important; }
.stButton > button:active, [data-testid="stFormSubmitButton"] > button:active { transform: scale(0.975); }
.stButton > button:focus-visible, [data-testid="stFormSubmitButton"] > button:focus-visible { outline: 3px solid rgba(10,132,255,0.55); outline-offset: 3px; }
.stButton > button:disabled, [data-testid="stFormSubmitButton"] > button:disabled { opacity: 0.4; box-shadow: none !important; transform: none !important; }

[data-baseweb="input"] > div, [data-baseweb="base-input"], [data-baseweb="select"] > div, [data-baseweb="textarea"] { border-radius: 14px !important; }
[data-baseweb="input"] > div, [data-baseweb="select"] > div, [data-baseweb="textarea"] { background: rgba(255,255,255,0.05) !important; border: 1px solid rgba(255,255,255,0.11) !important; transition: border-color 0.2s, box-shadow 0.2s !important; }
[data-baseweb="input"]:focus-within > div, [data-baseweb="select"]:focus-within > div, [data-baseweb="textarea"]:focus-within { border-color: var(--blue) !important; box-shadow: 0 0 0 4px rgba(10,132,255,0.22) !important; }
[data-baseweb="input"] input, [data-baseweb="select"] div, textarea { color: var(--ink) !important; }
[data-baseweb="input"] input, [data-baseweb="base-input"] input, [data-baseweb="select"] input, textarea { background: transparent !important; }
[data-baseweb="input"] input::placeholder, textarea::placeholder { color: var(--ink-3) !important; }
[data-baseweb="select"] > div { background: rgba(255,255,255,0.05) !important; }
[data-testid="stWidgetLabel"] p { color: var(--ink-2) !important; font-size: 12.5px !important; font-weight: 600 !important; letter-spacing: 0.02em !important; }
[data-testid="stForm"] { background: linear-gradient(180deg, rgba(255,255,255,0.07), rgba(255,255,255,0.03)); border: 1px solid var(--line); border-radius: 24px; padding: 24px 24px 20px; backdrop-filter: blur(18px) saturate(140%); box-shadow: 0 14px 36px rgba(0,0,0,0.38), inset 0 1px 0 rgba(255,255,255,0.05); animation: hmsRise 0.7s var(--ease) backwards; }
[data-testid="stExpander"] { border-radius: 18px !important; border: 1px solid var(--line) !important; background: rgba(255,255,255,0.03); overflow: hidden; }
[data-testid="stDataFrame"] { border-radius: 18px; overflow: hidden; border: 1px solid var(--line); }
[data-testid="stCaptionContainer"] p { color: var(--ink-3) !important; }
div[data-testid="stAlert"] { border-radius: 18px; }

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation: none !important; transition: none !important; }
}
</style>
"""

RING_DEFS = ('<svg width="0" height="0" style="position:absolute"><defs>'
             '<linearGradient id="hmsGrad" x1="0%" y1="0%" x2="100%" y2="100%">'
             '<stop offset="0%" stop-color="#64B5FF"/><stop offset="100%" stop-color="#0A84FF"/>'
             '</linearGradient></defs></svg>')


def ring_html(percent, delay):
    pct = max(0.0, min(percent, 100.0))
    return (f'<svg class="hms-ring" viewBox="0 0 120 120" '
            f'style="--d:{delay:.2f}s"><circle class="trk" cx="60" cy="60" r="50"/>'
            f'<circle class="arc" cx="60" cy="60" r="50" pathLength="100" '
            f'stroke-dasharray="{pct:.1f} 100" transform="rotate(-90 60 60)"/>'
            f'<text x="60" y="66" text-anchor="middle">{pct:.0f}%</text></svg>')


def bar_html(percent, tone="", delay=0.0):
    pct = max(0.0, min(percent, 100.0))
    return (f'<div class="hms-bar {tone}"><span style="width:{pct:.1f}%;'
            f'--d:{delay:.2f}s"></span></div>')


def empty_state(icon, title, text):
    return (f'<div class="hms-empty"><div class="hms-ico" style="--c:#8E8E93;'
            f'margin-left:auto;margin-right:auto;background:rgba(255,255,255,0.06)">{svg(icon, 26)}</div>'
            f'<h3>{esc(title)}</h3><p>{esc(text)}</p></div>')


def page_header(title, subtitle, eyebrow="Hostel management"):
    show_html(f'<div class="hms-hero hms-rise"><div class="hms-eyebrow">{esc(eyebrow)}</div>'
              f'<h1>{esc(title)}</h1><p>{esc(subtitle)}</p></div>')


def metric_html(label, value, sub, tone, icon, delay):
    return (f'<div class="hms-card hms-rise" style="--d:{delay:.2f}s">'
            f'<div class="hms-metric-top"><span class="hms-ico" style="--c:{TONES[tone]}">{svg(icon)}</span>'
            f'<span class="hms-cap">{esc(label)}</span></div>'
            f'<div class="hms-metric-val" style="--d:{delay + 0.1:.2f}s">{esc(value)}</div>'
            f'<div class="hms-metric-sub">{esc(sub)}</div></div>')


def flash_html(kind, message):
    icon = "check" if kind == "success" else "alert"
    return (f'<div class="hms-flash {kind}"><span class="hms-ico">{svg(icon, 16)}</span>'
            f'<span>{esc(message)}</span></div>')


def render_flash():
    messages = st.session_state.get("flash", [])
    st.session_state["flash"] = []
    for kind, message in messages:
        show_html(flash_html(kind, message))


def student_card_html(student, hostel, delay):
    balance = student.fee_balance()
    paid_pct = (student.fee_paid * 100 / student.total_fee) if student.total_fee else 0
    if student.room_number is not None:
        room_chip = f'<span class="hms-pill info">Room {student.room_number}</span>'
    else:
        room_chip = '<span class="hms-pill muted">No room yet</span>'
    if balance <= 0:
        balance_chip = '<span class="hms-pill ok">Fees cleared</span>'
        tone = "ok"
    else:
        balance_chip = f'<span class="hms-pill bad">{money(balance)} due</span>'
        tone = ""
    complaint_html = ""
    if student.complaints:
        complaint_html = (f'<span class="hms-pill warn">{len(student.complaints)} complaint'
                          f'{"s" if len(student.complaints) != 1 else ""}</span>')
        for text in student.complaints[:2]:
            complaint_html += f'<div class="hms-complaint">{esc(text)}</div>'
        if len(student.complaints) > 2:
            complaint_html += f'<div class="hms-note">+ {len(student.complaints) - 2} more</div>'
    return (f'<div class="hms-card hms-rise" style="--d:{delay:.2f}s">'
            f'<div class="hms-top"><span class="hms-avatar">{esc(initials(student.name))}</span>'
            f'<div class="hms-grow"><div class="hms-name">{esc(student.name)}</div>'
            f'<div class="hms-meta">{esc(student.student_id)} \u00b7 {esc(student.course)}</div></div></div>'
            f'<div class="hms-chips">{room_chip}{balance_chip}<span class="hms-pill muted">{esc(student.phone)}</span></div>'
            f'<div class="hms-fee-line"><span>Paid {money(student.fee_paid)} of {money(student.total_fee)}</span>'
            f'<span>{paid_pct:.0f}%</span></div>'
            f'{bar_html(paid_pct, tone, delay + 0.1)}'
            f'{complaint_html}</div>')


def room_card_html(room, hostel, delay):
    occupied = len(room.student_ids)
    state_label, state_tone = room_state(room)
    pill_class = {"bad": "bad", "muted": "muted", "ok": "ok"}[state_tone]
    beds = "".join(f'<span class="hms-bed{" on" if i < occupied else ""}"></span>'
                   for i in range(room.capacity))
    if room.student_ids:
        occupants = ""
        for sid in room.student_ids:
            student = hostel.students.get(sid)
            name = student.name if student else "Unknown student"
            course = student.course if student else ""
            occupants += (f'<div class="hms-occ"><span class="hms-avatar sm">{esc(initials(name))}</span>'
                          f'<div class="hms-grow"><div class="hms-name" style="font-size:14px">{esc(name)}</div>'
                          f'<div class="hms-meta">{esc(sid)}{" \u00b7 " + esc(course) if course else ""}</div></div></div>')
    else:
        occupants = '<div class="hms-note">Ready for allotment. No one assigned yet.</div>'
    pct = (occupied * 100 / room.capacity) if room.capacity else 0
    tone = {"bad": "bad", "muted": "", "ok": "ok"}[state_tone]
    return (f'<div class="hms-card hms-rise" style="--d:{delay:.2f}s">'
            f'<div class="hms-top" style="justify-content:space-between"><div>'
            f'<div class="hms-room-title">Room {room.room_number}</div>'
            f'<div class="hms-room-meta">Capacity {room.capacity} \u00b7 {occupied} occupied</div></div>'
            f'<span class="hms-pill {pill_class}">{esc(state_label)}</span></div>'
            f'<div class="hms-beds">{beds}</div>'
            f'{bar_html(pct, tone, delay + 0.1)}'
            f'<div style="margin-top:12px">{occupants}</div></div>')


def room_row_html(room, delay):
    occupied = len(room.student_ids)
    pct = (occupied * 100 / room.capacity) if room.capacity else 0
    label, tone = room_state(room)
    bar_tone = {"bad": "bad", "muted": "", "ok": "ok"}[tone]
    pill_class = {"bad": "bad", "muted": "muted", "ok": "ok"}[tone]
    return (f'<div class="hms-row"><span class="hms-row-label">Room {room.room_number}</span>'
            f'<div class="hms-row-main">{bar_html(pct, bar_tone, delay)}</div>'
            f'<span class="hms-row-count">{occupied}/{room.capacity}</span>'
            f'<span class="hms-pill {pill_class}" style="min-width:74px;justify-content:center">{esc(label)}</span></div>')


def option_labels(students):
    return {s.student_id: f"{s.student_id} \u00b7 {s.name}" for s in students}


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------

def page_dashboard(hostel):
    m = hostel_metrics(hostel)
    page_header("Overview", datetime.now().strftime("%A, %d %B %Y") + " \u00b7 live occupancy, fees and allotments")

    show_html(
        '<div class="hms-grid">'
        + metric_html("Students", m["students"],
                      f'{m["allotted"]} with a room \u00b7 {m["students"] - m["allotted"]} waiting', "blue", "users", 0.05)
        + metric_html("Rooms", m["rooms"], f'{m["total_beds"]} beds in total', "violet", "door", 0.10)
        + metric_html("Occupied beds", m["occupied"], f'of {m["total_beds"]} beds', "green", "bed", 0.15)
        + metric_html("Available beds", m["available"], "ready to allot", "teal", "check", 0.20)
        + '</div>'
    )

    occupancy_card = (f'<div class="hms-card hms-rise" style="--d:0.25s"><div class="hms-cap">Occupancy</div>'
                      f'<div class="hms-ring-wrap" style="margin-top:12px">{ring_html(m["occupancy"], 0.3)}'
                      f'<div><div class="hms-metric-val" style="font-size:26px">{m["occupied"]} of {m["total_beds"]}</div>'
                      f'<div class="hms-metric-sub">beds currently filled</div></div></div></div>')
    collected_card = (f'<div class="hms-card hms-rise" style="--d:0.3s">'
                      f'<div class="hms-metric-top"><span class="hms-ico" style="--c:{TONES["blue"]}">{svg("wallet")}</span>'
                      f'<span class="hms-cap">Fees collected</span></div>'
                      f'<div class="hms-metric-val">{money(m["collected"])}</div>'
                      f'<div class="hms-metric-sub">{m["collected_pct"]:.0f}% of {money(m["billed"])} billed</div>'
                      f'{bar_html(m["collected_pct"], "ok", 0.4)}</div>')
    balance_card = (f'<div class="hms-card hms-rise" style="--d:0.35s">'
                    f'<div class="hms-metric-top"><span class="hms-ico" style="--c:{TONES["red"]}">{svg("alert")}</span>'
                    f'<span class="hms-cap">Fee balance</span></div>'
                    f'<div class="hms-metric-val">{money(m["balance"])}</div>'
                    f'<div class="hms-metric-sub">outstanding across {m["owing"]} student(s)</div></div>')
    show_html('<div class="hms-grid tight">' + occupancy_card + collected_card + balance_card + '</div>')

    rooms = sorted(hostel.rooms.values(), key=lambda r: r.room_number)
    if rooms:
        room_rows = "".join(room_row_html(r, 0.2 + i * 0.05) for i, r in enumerate(rooms[:10]))
        more = f'<div class="hms-note">+ {len(rooms) - 10} more on the Rooms page</div>' if len(rooms) > 10 else ""
        rooms_panel = (f'<div class="hms-section">Rooms at a glance</div>'
                       f'<div class="hms-sub-note">Occupancy for every room</div>{room_rows}{more}')
    else:
        rooms_panel = empty_state("door", "No rooms yet", "Add a room on the Rooms page to start allotting beds.")

    owing = sorted((s for s in hostel.students.values() if s.fee_balance() > 0),
                   key=lambda s: s.fee_balance(), reverse=True)
    if owing:
        owing_rows = ""
        for i, s in enumerate(owing[:6]):
            paid_pct = (s.fee_paid * 100 / s.total_fee) if s.total_fee else 0
            owing_rows += (f'<div class="hms-row"><span class="hms-avatar sm">{esc(initials(s.name))}</span>'
                           f'<div class="hms-row-main"><div class="hms-name" style="font-size:14px">{esc(s.name)}</div>'
                           f'{bar_html(paid_pct, "", 0.2 + i * 0.05)}</div>'
                           f'<span class="hms-pill bad">{money(s.fee_balance())}</span></div>')
        fees_panel = (f'<div class="hms-section">Fees outstanding</div>'
                      f'<div class="hms-sub-note">Largest balances first</div>{owing_rows}')
    else:
        fees_panel = empty_state("check", "All accounts settled", "No student has a pending fee balance.")

    show_html(f'<div class="hms-split"><div class="hms-card hms-rise" style="--d:0.4s">{rooms_panel}</div>'
              f'<div class="hms-card hms-rise" style="--d:0.45s">{fees_panel}</div></div>')


def page_students(hostel):
    students = sorted(hostel.students.values(), key=lambda s: s.student_id)
    page_header("Students", f"{len(students)} registered \u00b7 search, filter and review fee status")
    if not students:
        show_html(empty_state("users", "No students yet",
                              "Add your first student from the Add student page. Their room, fees and complaints "
                              "will appear here."))
        return

    c1, c2 = st.columns([3, 2], vertical_alignment="bottom")
    with c1:
        st.text_input("Search students", key=K_SEARCH, label_visibility="collapsed",
                      placeholder="Search by name, ID, phone, course or room")
    with c2:
        st.selectbox("Filter students", STUDENT_FILTERS, key=K_FILTER, label_visibility="collapsed")

    shown = filter_students(students, st.session_state.get(K_SEARCH, ""),
                            st.session_state.get(K_FILTER, STUDENT_FILTERS[0]))
    st.caption(f"Showing {len(shown)} of {len(students)} students")
    if shown:
        show_html('<div class="hms-grid tight">'
                  + "".join(student_card_html(s, hostel, 0.04 * min(i, 12)) for i, s in enumerate(shown))
                  + "</div>")
    else:
        show_html(empty_state("search", "No matches", "Try a different name, ID, room or filter."))

    with st.expander("Table view"):
        rows = []
        for s in students:
            rows.append({
                "ID": s.student_id,
                "Name": s.name,
                "Phone": s.phone,
                "Course": s.course,
                "Room": s.room_number if s.room_number is not None else None,
                "Total fee": s.total_fee,
                "Paid": s.fee_paid,
                "Balance": s.fee_balance(),
                "Complaints": len(s.complaints),
            })
        st.dataframe(
            rows,
            hide_index=True,
            column_config={
                "Room": st.column_config.NumberColumn("Room", format="%d"),
                "Total fee": st.column_config.NumberColumn("Total fee", format="\u20b9%d"),
                "Paid": st.column_config.NumberColumn("Paid", format="\u20b9%d"),
                "Balance": st.column_config.NumberColumn("Balance", format="\u20b9%d"),
            },
        )


def page_rooms(hostel):
    rooms = sorted(hostel.rooms.values(), key=lambda r: r.room_number)
    free = sum(r.available_beds() for r in rooms)
    page_header("Rooms", f"{len(rooms)} rooms \u00b7 {free} beds available across the hostel")

    show_html('<div class="hms-section">Add a room</div>'
              '<div class="hms-sub-note">Room numbers must be unique. Capacity is the number of beds.</div>')
    with st.form("add_room_form", border=False):
        c1, c2, c3 = st.columns([2, 2, 1], vertical_alignment="bottom")
        with c1:
            st.number_input("Room number", step=1, value=None, placeholder="e.g. 106",
                            key=K_AR["number"])
        with c2:
            st.number_input("Capacity (beds)", step=1, value=None, placeholder="e.g. 2",
                            key=K_AR["capacity"])
        with c3:
            st.form_submit_button("Add room", on_click=on_add_room, type="primary", width="stretch")

    if not rooms:
        show_html(empty_state("door", "No rooms yet", "Add your first room above. Students can be allotted once "
                                                    "a room exists."))
        return
    show_html('<div class="hms-section" style="margin-top:14px">All rooms</div>'
              '<div class="hms-grid tight">'
              + "".join(room_card_html(r, hostel, 0.04 * min(i, 12)) for i, r in enumerate(rooms))
              + "</div>")


def page_add_student(hostel):
    page_header("Add student", "Register a resident with a unique ID and the total course fee.")
    left, right = st.columns([3, 2], gap="large")
    with left:
        with st.form("add_student_form", border=False):
            c1, c2 = st.columns(2)
            with c1:
                st.text_input("Student ID", key=K_AS["id"], placeholder="e.g. S004")
            with c2:
                st.text_input("Full name", key=K_AS["name"], placeholder="e.g. Rohan Mehta")
            c3, c4 = st.columns(2)
            with c3:
                st.text_input("Phone", key=K_AS["phone"], placeholder="e.g. 9876543210")
            with c4:
                st.text_input("Course", key=K_AS["course"], placeholder="e.g. B.Tech CSE")
            st.number_input(f"Total fee ({CURRENCY})", step=500, value=None,
                            placeholder="e.g. 45000", key=K_AS["fee"])
            st.form_submit_button("Save student", on_click=on_add_student, type="primary")

    students = list(hostel.students.values())
    rooms = list(hostel.rooms.values())
    free_rooms = sum(1 for r in rooms if r.has_space())
    with right:
        show_html(
            '<div class="hms-card hms-rise" style="--d:0.1s">'
            '<div class="hms-section">Before you save</div>'
            '<div class="hms-sub-note">These checks run automatically.</div>'
            '<div class="hms-note">\u2022 Student ID must be unique.<br>\u2022 All fields are required.<br>'
            '\u2022 Phone number must contain digits.<br>\u2022 Total fee must be greater than zero.</div>'
            '<div class="hms-grid" style="grid-template-columns:1fr 1fr;margin:18px 0 0">'
            f'<div><div class="hms-cap">Students</div><div class="hms-metric-val" style="font-size:28px">{len(students)}</div></div>'
            f'<div><div class="hms-cap">Free rooms</div><div class="hms-metric-val" style="font-size:28px">{free_rooms}</div></div>'
            '</div></div>'
        )


def page_allot(hostel):
    students = sorted(hostel.students.values(), key=lambda s: s.student_id)
    unallotted = [s for s in students if s.room_number is None]
    rooms = sorted(hostel.rooms.values(), key=lambda r: r.room_number)
    open_rooms = [r for r in rooms if r.has_space()]
    page_header("Allot room", "Assign a student to a room that has free beds.")

    left, right = st.columns([3, 2], gap="large")
    with left:
        if not students:
            show_html(empty_state("link", "No students to allot", "Add students first, then come back here."))
        elif not unallotted:
            show_html(empty_state("check", "Everyone has a room", "Every registered student is already allotted."))
        elif not open_rooms:
            show_html(empty_state("door", "No free beds", "All rooms are full. Add a room on the Rooms page."))
        else:
            labels = option_labels(unallotted)
            room_labels = {r.room_number: f"Room {r.room_number} \u00b7 {r.available_beds()} bed(s) free"
                           for r in open_rooms}
            with st.form("allot_form", border=False):
                st.selectbox("Student", [None] + [s.student_id for s in unallotted], key=K_AL["student"],
                             format_func=lambda v: "Choose a student" if v is None else labels.get(v, str(v)))
                st.selectbox("Room", [None] + [r.room_number for r in open_rooms], key=K_AL["room"],
                             format_func=lambda v: "Choose a room" if v is None else room_labels.get(v, f"Room {v}"))
                st.form_submit_button("Allot room", on_click=on_allot, type="primary")

    with right:
        allotted = sorted((s for s in students if s.room_number is not None),
                          key=lambda s: (s.room_number, s.student_id))
        if allotted:
            rows = "".join(
                f'<div class="hms-row"><span class="hms-avatar sm">{esc(initials(s.name))}</span>'
                f'<div class="hms-row-main"><div class="hms-name" style="font-size:14px">{esc(s.name)}</div>'
                f'<div class="hms-meta">{esc(s.student_id)} \u00b7 {esc(s.course)}</div></div>'
                f'<span class="hms-pill info">Room {s.room_number}</span></div>'
                for s in allotted[:12])
            more = f'<div class="hms-note">+ {len(allotted) - 12} more on the Students page</div>' if len(allotted) > 12 else ""
            body = rows + more
        else:
            body = '<div class="hms-note">No one has been allotted a room yet.</div>'
        show_html(f'<div class="hms-card hms-rise" style="--d:0.1s"><div class="hms-section">Current allotments</div>'
                  f'<div class="hms-sub-note">{len(allotted)} allotted \u00b7 {len(unallotted)} waiting</div>{body}</div>')


def page_fee(hostel):
    students = sorted(hostel.students.values(), key=lambda s: s.student_id)
    page_header("Record fee", "Pick a student to see their balance before and after a payment.")
    if not students:
        show_html(empty_state("wallet", "No students yet", "Add a student first, then record their fee payments here."))
        return

    labels = option_labels(students)
    left, right = st.columns([3, 2], gap="large")
    with left:
        st.selectbox("Student", [None] + [s.student_id for s in students], key=K_FE["student"],
                     format_func=lambda v: "Choose a student" if v is None else labels.get(v, str(v)))
        student = hostel.students.get(st.session_state.get(K_FE["student"]))
        st.number_input(f"Payment amount ({CURRENCY})", step=500, value=None,
                        placeholder="e.g. 5000", key=K_FE["amount"])

        if student is None:
            show_html('<div class="hms-card hms-rise"><div class="hms-note">Select a student to see the balance '
                      'before and after this payment.</div></div>')
            st.button("Record payment", type="primary", disabled=True)
        else:
            before = student.fee_balance()
            amount = st.session_state.get(K_FE["amount"])
            if before <= 0:
                after_html = '<span class="hms-pill ok">Fully paid, no balance left</span>'
            elif isinstance(amount, (int, float)) and amount > 0 and amount <= before:
                after_html = f'<span class="hms-pill info">{money(before - amount)} after this payment</span>'
            elif isinstance(amount, (int, float)) and amount > before:
                after_html = f'<span class="hms-pill bad">Above the balance of {money(before)}</span>'
            else:
                after_html = '<span class="hms-pill muted">Enter an amount to preview the new balance</span>'
            show_html(
                '<div class="hms-card hms-rise"><div class="hms-top">'
                f'<span class="hms-avatar">{esc(initials(student.name))}</span>'
                f'<div class="hms-grow"><div class="hms-name">{esc(student.name)}</div>'
                f'<div class="hms-meta">{esc(student.student_id)} \u00b7 Total {money(student.total_fee)} '
                f'\u00b7 Paid {money(student.fee_paid)}</div></div></div>'
                '<div class="hms-grid tight" style="margin:18px 0 0">'
                f'<div><div class="hms-cap">Balance now</div><div class="hms-metric-val" style="font-size:28px">{money(before)}</div></div>'
                f'<div><div class="hms-cap">Balance after payment</div><div class="hms-metric-val" style="font-size:28px">'
                f'{money(max(before - (amount or 0), 0)) if isinstance(amount, (int, float)) and amount > 0 else "\u2014"}</div></div>'
                '</div>'
                f'<div style="margin-top:14px">{after_html}</div></div>'
            )
            st.button("Record payment", type="primary", on_click=on_record_fee, disabled=before <= 0)

    with right:
        owing = sorted((s for s in students if s.fee_balance() > 0), key=lambda s: s.fee_balance(), reverse=True)
        if owing:
            rows = "".join(
                f'<div class="hms-row"><span class="hms-avatar sm">{esc(initials(s.name))}</span>'
                f'<div class="hms-row-main"><div class="hms-name" style="font-size:14px">{esc(s.name)}</div>'
                f'<div class="hms-meta">{esc(s.student_id)}</div></div>'
                f'<span class="hms-pill bad">{money(s.fee_balance())}</span></div>'
                for s in owing[:10])
            body = rows
        else:
            body = '<div class="hms-note">Every account is settled. No pending balances.</div>'
        show_html(f'<div class="hms-card hms-rise" style="--d:0.1s"><div class="hms-section">Outstanding balances</div>'
                  f'<div class="hms-sub-note">{len(owing)} student(s) still owe fees</div>{body}</div>')


def page_complaints(hostel):
    students = sorted(hostel.students.values(), key=lambda s: s.student_id)
    total = sum(len(s.complaints) for s in students)
    page_header("Complaints", f"{total} logged \u00b7 every complaint is saved against the student's record")
    if not students:
        show_html(empty_state("message", "No students yet", "Complaints can be logged once a student is registered."))
        return

    labels = option_labels(students)
    left, right = st.columns([3, 2], gap="large")
    with left:
        with st.form("complaint_form", border=False):
            st.selectbox("Student", [None] + [s.student_id for s in students], key=K_CP["student"],
                         format_func=lambda v: "Choose a student" if v is None else labels.get(v, str(v)))
            st.text_area("Complaint", key=K_CP["text"], height=150,
                         placeholder="Describe the issue, e.g. water leakage in bathroom of Room 102")
            st.form_submit_button("Log complaint", on_click=on_add_complaint, type="primary")

    with right:
        items = []
        for s in students:
            for text in s.complaints:
                items.append((s, text))
        if not items:
            show_html(empty_state("message", "No complaints logged", "When residents report an issue, it will show "
                                                                  "up here."))
            return
        cards = "".join(
            f'<div class="hms-card hms-rise" style="--d:{0.04 * min(i, 12):.2f}s;margin-bottom:12px;padding:16px 18px">'
            f'<div class="hms-top"><span class="hms-avatar sm">{esc(initials(s.name))}</span>'
            f'<div class="hms-grow"><div class="hms-name" style="font-size:15px">{esc(s.name)}</div>'
            f'<div class="hms-meta">{esc(s.student_id)} \u00b7 '
            f'{"Room " + str(s.room_number) if s.room_number is not None else "No room yet"}</div></div></div>'
            f'<div class="hms-complaint feed">{esc(text)}</div></div>'
            for i, (s, text) in enumerate(reversed(items)))
        show_html(f'<div class="hms-section">Complaint log</div>'
                  f'<div class="hms-sub-note">Newest entries are shown first.</div>{cards}')


PAGE_RENDERERS = {
    "Dashboard": page_dashboard,
    "Students": page_students,
    "Rooms": page_rooms,
    "Add student": page_add_student,
    "Allot room": page_allot,
    "Record fee": page_fee,
    "Complaints": page_complaints,
}


def render_sidebar(hostel):
    with st.sidebar:
        show_html(f'<div class="hms-brand"><div class="hms-logo">{svg("home", 22)}</div>'
                  f'<div><div class="hms-brand-name">Hostel</div>'
                  f'<div class="hms-brand-sub">Management System</div></div></div>')
        choice = st.radio("Navigate", PAGE_NAMES, key=K_NAV, label_visibility="collapsed")
        show_html(f'<div class="hms-side-stat"><b>{len(hostel.students)}</b> students \u00b7 '
                  f'<b>{len(hostel.rooms)}</b> rooms<br>Saved to {esc(DATA_FILE_NAME)}</div>')
        show_html('<div class="hms-credit">Crafted by <b>Manav Kumar</b><span>26UCES0302</span></div>')
    return choice


def main():
    st.set_page_config(page_title="Hostel Management", page_icon="\U0001F3E8",
                       layout="wide", initial_sidebar_state="collapsed")
    st.markdown(compact(RING_DEFS + CSS), unsafe_allow_html=True)
    init_state()
    hostel = st.session_state.hostel
    choice = render_sidebar(hostel)
    render_flash()
    PAGE_RENDERERS[choice](hostel)


if __name__ == "__main__":
    main()
