"""
Hostel Management System - Streamlit web app.

Business rules (students, rooms, allotment, fees, complaints) live in logic.py.
This file only does: the web UI, input validation with friendly messages,
and saving to hostel_data.json after every successful change.

Run locally:   streamlit run streamlit_app.py
"""

import html
import os
from urllib.parse import quote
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
    student_id = (ss.get(K_AS["id"]) or "").strip()
    name = (ss.get(K_AS["name"]) or "").strip()
    phone = (ss.get(K_AS["phone"]) or "").strip()
    course = (ss.get(K_AS["course"]) or "").strip()
    if not student_id or not name or not phone or not course:
        flash("error", "Please fill in all student fields.")
        return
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
        flash("error", "Could not allot room. Check the student ID, room number, whether the student already has a room, and whether the room is full.")
        return
    if room is None:
        flash("error", "Could not allot room. Check the student ID, room number, whether the student already has a room, and whether the room is full.")
        return
    if student.room_number is not None:
        flash("error", "Could not allot room. Check the student ID, room number, whether the student already has a room, and whether the room is full.")
        return
    if not room.has_space():
        flash("error", "Could not allot room. Check the student ID, room number, whether the student already has a room, and whether the room is full.")
        return
    if not hostel.allot_room(student_id, room_number):
        flash("error", "Could not allot room. Check the student ID, room number, whether the student already has a room, and whether the room is full.")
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

    after = student.fee_balance()
    ss[K_FE["amount"]] = None
    commit(f"Fee recorded. New fee balance: {after}")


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
# Visual design: light neutral surfaces, one primary colour, status colours only where they carry meaning
# ---------------------------------------------------------------------------

CSS = """
@import url("https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Manrope:wght@600;700&family=JetBrains+Mono:wght@400;500&display=swap");
:root {
  --bg: #F7F8FA; --surface: #FFFFFF; --surface-2: #FAFBFC; --line: #E5E7EB; --line-soft: #EEF0F3; --line-strong: #D1D5DB;
  --track: #EEF0F3; --gray-tint: #F3F4F6; --row-hover: #F8FAFC;
  --ink: #111827; --ink-2: #4B5563; --ink-3: #6B7280; --ink-4: #9CA3AF;
  --primary: #4F46E5; --primary-600: #4338CA; --primary-400: #818CF8; --primary-tint: #EEF2FF; --primary-line: #C7D2FE;
  --green: #059669; --green-400: #34D399; --green-ink: #047857; --green-tint: #ECFDF5; --green-line: #A7F3D0;
  --amber: #D97706; --amber-ink: #B45309; --amber-tint: #FFFBEB; --amber-line: #FDE68A;
  --red: #DC2626; --red-400: #F87171; --red-ink: #B91C1C; --red-tint: #FEF2F2; --red-line: #FECACA;
  --r-card: 16px; --r-control: 10px; --r-pill: 999px;
  --shadow: 0 1px 2px rgba(17, 24, 39, 0.04), 0 6px 20px -14px rgba(17, 24, 39, 0.14);
  --shadow-hover: 0 2px 4px rgba(17, 24, 39, 0.04), 0 18px 32px -20px rgba(17, 24, 39, 0.24);
  --font-ui: "Inter", -apple-system, BlinkMacSystemFont, "SF Pro Text", "Helvetica Neue", Arial, sans-serif;
  --font-display: "Manrope", "Inter", -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
  --font-mono: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  --ease: cubic-bezier(0.2, 0.7, 0.2, 1);
}
.tone-indigo { --c: var(--primary-600); --t: var(--primary-tint); --b: var(--primary-line); }
.tone-green { --c: var(--green-ink); --t: var(--green-tint); --b: var(--green-line); }
.tone-amber { --c: var(--amber-ink); --t: var(--amber-tint); --b: var(--amber-line); }
.tone-red { --c: var(--red-ink); --t: var(--red-tint); --b: var(--red-line); }

/* Base: Inter for UI, Manrope for display, JetBrains Mono for IDs and money */
html, body, .stApp { background: var(--bg) !important; color: var(--ink); color-scheme: light;
  font-family: var(--font-ui); -webkit-font-smoothing: antialiased; -moz-osx-font-smoothing: grayscale;
  font-feature-settings: "cv11", "ss01"; text-rendering: optimizeLegibility; }
.stApp { background: linear-gradient(180deg, #F1F3FF 0, rgba(241, 243, 255, 0) 280px), var(--bg) !important; }
html, body, .stApp button, .stApp input, .stApp textarea, .stApp label, .stApp p,
.stApp h1, .stApp h2, .stApp h3, [data-baseweb], [role="option"] { font-family: var(--font-ui) !important; }
/* Streamlit icons are Material Symbols ligatures: never override their font */
[data-testid="stIconMaterial"], .material-symbols-rounded, .material-icons { font-family: "Material Symbols Rounded", "Material Icons" !important; }
::selection { background: var(--primary-line); color: var(--ink); }
*:focus-visible { outline: 3px solid rgba(79, 70, 229, 0.35); outline-offset: 2px; }
*::-webkit-scrollbar { width: 10px; height: 10px; }
*::-webkit-scrollbar-track { background: transparent; }
*::-webkit-scrollbar-thumb { background: #D5D9E0; border-radius: 999px; border: 3px solid var(--bg); }
[data-testid="stHeader"] { background: transparent !important; }
[data-testid="stDecoration"], [data-testid="stAppDeployButton"], .stAppDeployButton { display: none !important; }
.block-container { max-width: 1200px; padding: 32px 32px 48px !important; }

/* Sidebar: white surface, hairline divider, icon nav with an indicator for the active page */
[data-testid="stSidebar"] { background: var(--surface) !important; border-right: 1px solid var(--line) !important;
  width: 248px !important; min-width: 248px !important; }
[data-testid="stSidebar"] > div:first-child { width: 248px !important; }
[data-testid="stSidebarUserContent"] { padding: 24px 16px !important; display: flex; flex-direction: column;
  min-height: calc(100vh - 48px); }
[data-testid="stSidebarUserContent"] .stElementContainer:has(.hms-credit) { margin-top: auto; }
.hms-brand { display: flex; align-items: center; gap: 12px; padding: 0 8px 24px; }
.hms-logo { width: 32px; height: 32px; border-radius: 10px; color: #FFFFFF;
  background: linear-gradient(135deg, #6366F1 0%, #4338CA 100%);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.22), 0 2px 6px rgba(67, 56, 202, 0.28);
  display: flex; align-items: center; justify-content: center; flex: 0 0 32px; }
.hms-brand-name { font-family: var(--font-display); font-size: 16px; font-weight: 700; letter-spacing: -0.01em;
  color: var(--ink); line-height: 1.2; }
.hms-brand-sub { font-size: 12px; color: var(--ink-3); line-height: 1.3; margin-top: 2px; white-space: nowrap; }
.hms-nav-label { font-size: 11px; font-weight: 600; letter-spacing: 0.06em; text-transform: uppercase;
  color: var(--ink-4); padding: 0 12px 8px; }
label[data-testid="stRadioOption"] { position: relative; display: flex !important; align-items: center; gap: 12px;
  height: 40px; padding: 0 12px; margin: 0 0 4px; border-radius: var(--r-control); cursor: pointer; color: var(--ink-2);
  transition: background 0.16s var(--ease), color 0.16s var(--ease); }
label[data-testid="stRadioOption"]:hover { background: var(--gray-tint); color: var(--ink); }
label[data-testid="stRadioOption"]:has(input:checked) { background: var(--primary-tint); color: var(--primary-600); }
label[data-testid="stRadioOption"]:has(input:checked)::after { content: ""; position: absolute; left: -16px; top: 10px; bottom: 10px;
  width: 3px; border-radius: 0 3px 3px 0; background: var(--primary); }
label[data-testid="stRadioOption"]::before { content: ""; width: 18px; height: 18px; flex: 0 0 18px;
  background-color: currentColor; -webkit-mask-repeat: no-repeat; mask-repeat: no-repeat;
  -webkit-mask-position: center; mask-position: center; -webkit-mask-size: contain; mask-size: contain; }
label[data-testid="stRadioOption"] > div > div:first-child { display: none !important; }
label[data-testid="stRadioOption"] p { font-size: 14px !important; font-weight: 500 !important; margin: 0 !important; }
.hms-side-stat { margin: 16px 8px 0; padding: 12px; border-radius: 12px; background: var(--surface-2);
  border: 1px solid var(--line); font-size: 12px; color: var(--ink-3); line-height: 1.55; }
.hms-side-stat b { color: var(--ink); font-weight: 600; font-variant-numeric: tabular-nums; }
.hms-credit { font-size: 12px; color: var(--ink-4); padding: 0 8px; line-height: 1.5; }
.hms-credit b { color: var(--ink-3); font-weight: 500; }

/* Page header and section heads: Manrope display, Inter body */
.hms-hero { padding: 0 0 24px; }
.hms-hero h1 { font-family: var(--font-display); font-size: 30px; line-height: 1.15; font-weight: 700;
  letter-spacing: -0.02em; color: var(--ink); margin: 0; }
.hms-hero p { font-size: 14px; line-height: 1.55; color: var(--ink-3); margin: 4px 0 0; }
.hms-sec-head { margin-bottom: 16px; }
.hms-section { font-family: var(--font-display); font-size: 16px; line-height: 1.4; font-weight: 600;
  letter-spacing: -0.01em; color: var(--ink); margin: 0; }
.hms-sub-note { font-size: 13px; line-height: 1.5; color: var(--ink-3); margin-top: 4px; }
.hms-note { font-size: 13px; line-height: 1.5; color: var(--ink-3); }
.hms-meta { font-size: 12px; line-height: 1.5; color: var(--ink-3); margin-top: 2px;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.hms-cap { font-size: 11px; font-weight: 600; letter-spacing: 0.06em; text-transform: uppercase; color: var(--ink-3); }
.hms-id { font-family: var(--font-mono); font-size: 12px; font-weight: 400; color: var(--ink-3); letter-spacing: 0; }

/* Cards: 16px radius, 24px padding, 1px border, layered soft shadow, 1px lift on hover */
.hms-card { position: relative; background: var(--surface); border: 1px solid var(--line);
  border-radius: var(--r-card); padding: 24px; box-shadow: var(--shadow); min-width: 0;
  display: flex; flex-direction: column;
  transition: transform 0.2s var(--ease), box-shadow 0.2s var(--ease), border-color 0.2s var(--ease); }
.hms-card:hover { transform: translateY(-1px); box-shadow: var(--shadow-hover); border-color: #DCDFE6; }
.hms-card.compact { padding: 16px; }
.hms-card.flat:hover { transform: none; box-shadow: var(--shadow); border-color: var(--line); }
.hms-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 16px; margin-bottom: 24px; }
.hms-kpis { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 16px; margin-bottom: 32px; }
.hms-2col { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.5fr); gap: 16px; margin-bottom: 32px; }
.hms-2col > .hms-card { height: 100%; }
.hms-tiles-card { margin-bottom: 32px; }
.hms-tiles { display: grid; grid-template-columns: repeat(auto-fill, minmax(160px, 1fr)); gap: 16px; margin-top: 16px; }
.hms-tile { border: 1px solid var(--line); border-radius: 12px; padding: 16px; display: grid; gap: 8px; background: var(--surface-2); }
.hms-tile-top { display: flex; flex-direction: column; align-items: flex-start; gap: 8px; }
.hms-tile-name { font-family: var(--font-display); font-size: 14px; font-weight: 600; color: var(--ink); }
.hms-tile-val { font-size: 12px; color: var(--ink-3); font-variant-numeric: tabular-nums; }

/* KPI cards: gradient icon chips, Manrope numbers, dot-led context line */
.hms-kpi-top { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 16px; }
.hms-ico { width: 32px; height: 32px; border-radius: 10px; display: inline-flex; align-items: center;
  justify-content: center; flex: 0 0 32px; color: var(--c);
  background: linear-gradient(145deg, var(--t) 0%, #FFFFFF 130%);
  box-shadow: inset 0 0 0 1px var(--b), inset 0 1px 0 rgba(255, 255, 255, 0.8); }
.hms-metric-val { font-family: var(--font-display); font-size: 32px; line-height: 1.1; font-weight: 700;
  letter-spacing: -0.02em; color: var(--ink); font-variant-numeric: tabular-nums; }
.hms-metric-sub { font-size: 13px; line-height: 1.5; color: var(--ink-3); margin-top: 8px; }
.hms-metric-sub::before { content: ""; display: inline-block; width: 6px; height: 6px; border-radius: 50%;
  background: var(--c, var(--primary)); margin-right: 8px; vertical-align: middle; position: relative; top: -1px; }
.hms-stats { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 16px; padding-top: 16px;
  border-top: 1px solid var(--line-soft); }
.hms-stat-val { font-family: var(--font-mono); font-size: 14px; font-weight: 500; color: var(--ink);
  font-variant-numeric: tabular-nums; }
.hms-stat-big { font-family: var(--font-display); font-size: 24px; line-height: 1.2; font-weight: 700;
  letter-spacing: -0.02em; color: var(--ink); font-variant-numeric: tabular-nums; margin-top: 4px; }
.hms-bar-wrap { margin-top: 16px; }

/* Progress bars: rounded caps, gradient fills, once-only grow on load */
.hms-bar { height: 8px; border-radius: var(--r-pill); background: var(--track); overflow: hidden;
  box-shadow: inset 0 1px 1px rgba(17, 24, 39, 0.05); }
.hms-bar > span { display: block; height: 100%; border-radius: inherit;
  background: linear-gradient(90deg, var(--primary-400) 0%, var(--primary) 100%);
  transform-origin: left center; animation: hmsGrow 0.6s var(--ease) backwards; animation-delay: var(--d, 0s); }
.hms-bar.ok > span { background: linear-gradient(90deg, var(--green-400) 0%, var(--green) 100%); }
.hms-bar.warn > span { background: linear-gradient(90deg, #FBBF24 0%, var(--amber) 100%); }
.hms-bar.bad > span { background: linear-gradient(90deg, var(--red-400) 0%, var(--red) 100%); }
.hms-grow .hms-bar { margin-top: 8px; }
@keyframes hmsGrow { from { transform: scaleX(0); } to { transform: scaleX(1); } }

/* Donut: gradient stroke, Manrope centre label */
.hms-ring { width: 120px; height: 120px; flex: 0 0 120px; }
.hms-ring .trk { fill: none; stroke: var(--track); stroke-width: 10; }
.hms-ring .arc { fill: none; stroke-width: 10; stroke-linecap: round; }
.hms-ring text { fill: var(--ink); font-family: var(--font-display); font-size: 20px; font-weight: 700;
  letter-spacing: -0.02em; font-variant-numeric: tabular-nums; }
.hms-donut { display: flex; align-items: center; gap: 24px; }
.hms-foot { margin-top: auto; padding-top: 16px; border-top: 1px solid var(--line-soft); display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; }
.hms-foot .hms-stat-val { font-size: 14px; margin-top: 4px; white-space: nowrap; }
.hms-legend { display: grid; gap: 12px; font-size: 14px; color: var(--ink-2); }
.hms-leg { display: flex; align-items: center; gap: 8px; }
.hms-leg b { color: var(--ink); font-weight: 600; font-variant-numeric: tabular-nums; }
.hms-sw { display: inline-block; width: 10px; height: 10px; border-radius: 3px; flex: 0 0 10px; }
.sw-green { background: linear-gradient(135deg, var(--green-400), var(--green)); }
.sw-primary { background: linear-gradient(135deg, var(--primary-400), var(--primary)); }
.sw-red { background: linear-gradient(135deg, var(--red-400), var(--red)); }
.sw-track { background: var(--track); box-shadow: inset 0 0 0 1px var(--line); }
.hms-bars { display: grid; gap: 16px; margin-top: 16px; }
.hms-bar-row { display: grid; grid-template-columns: 72px minmax(0, 1fr) 40px 88px; align-items: center; gap: 16px; }
.hms-bar-lbl { font-size: 14px; font-weight: 500; color: var(--ink); white-space: nowrap; }
.hms-bar-row .hms-bar { height: 8px; }
.hms-bar-val { font-family: var(--font-mono); font-size: 12px; color: var(--ink-2); text-align: right; font-variant-numeric: tabular-nums; }
.hms-bar-row .hms-pill { justify-self: start; }
.hms-legend-row { display: flex; flex-wrap: wrap; gap: 16px; font-size: 12px; color: var(--ink-3); align-items: center; }
.hms-legend-row span.item { display: inline-flex; align-items: center; gap: 8px; }

/* Pills: tinted fill, same-hue text, 6px status dot, never a solid block */
.hms-pill { display: inline-flex; align-items: center; gap: 6px; height: 24px; padding: 0 10px; border-radius: var(--r-pill);
  font-size: 12px; font-weight: 500; line-height: 1; white-space: nowrap; background: var(--gray-tint); color: var(--ink-2);
  box-shadow: inset 0 0 0 1px rgba(17, 24, 39, 0.04); }
.hms-pill.ok, .hms-pill.bad, .hms-pill.warn, .hms-pill.info { font-weight: 600; }
.hms-pill.ok::before, .hms-pill.bad::before, .hms-pill.warn::before, .hms-pill.info::before { content: "";
  width: 6px; height: 6px; border-radius: 50%; background: currentColor; flex: 0 0 6px; }
.hms-pill.ok { background: var(--green-tint); color: var(--green-ink); box-shadow: inset 0 0 0 1px var(--green-line); }
.hms-pill.bad { background: var(--red-tint); color: var(--red-ink); box-shadow: inset 0 0 0 1px var(--red-line); }
.hms-pill.warn { background: var(--amber-tint); color: var(--amber-ink); box-shadow: inset 0 0 0 1px var(--amber-line); }
.hms-pill.info { background: var(--primary-tint); color: var(--primary-600); box-shadow: inset 0 0 0 1px var(--primary-line); }
.hms-pill.muted { background: var(--gray-tint); color: var(--ink-3); }

/* Avatars: deterministic tone, inset hairline */
.hms-avatar { width: 32px; height: 32px; min-width: 32px; border-radius: 10px; display: inline-flex; align-items: center;
  justify-content: center; font-family: var(--font-display); font-size: 12px; font-weight: 700; letter-spacing: 0.02em;
  color: var(--c); background: var(--t); box-shadow: inset 0 0 0 1px var(--b); }
.hms-avatar.lg { width: 40px; height: 40px; min-width: 40px; border-radius: 12px; font-size: 14px; }
.hms-row { display: flex; align-items: center; gap: 16px; padding: 12px 0; border-top: 1px solid var(--line-soft); }
.hms-row:first-child { border-top: 0; padding-top: 0; }
.hms-grow { flex: 1; min-width: 0; }
.hms-name { font-size: 14px; font-weight: 600; color: var(--ink); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.hms-amt { font-family: var(--font-mono); font-size: 13px; font-weight: 500; color: var(--red-ink); white-space: nowrap;
  font-variant-numeric: tabular-nums; }
.hms-list { margin-top: 8px; }
.hms-quote { font-size: 13px; line-height: 1.55; color: var(--ink-2); margin-top: 8px; }

/* Empty states: dashed panel, tinted circle icon, one line of guidance */
.hms-empty { display: flex; flex-direction: column; align-items: flex-start; gap: 4px; padding: 24px;
  border: 1px dashed var(--line-strong); border-radius: var(--r-card); background: var(--surface-2); }
.hms-empty .hms-ico { width: 40px; height: 40px; flex: 0 0 40px; border-radius: 999px; margin-bottom: 8px; }
.hms-empty h3 { font-family: var(--font-display); font-size: 15px; font-weight: 600; color: var(--ink); margin: 0; }
.hms-empty p { font-size: 13px; line-height: 1.55; color: var(--ink-3); margin: 0; }

/* Tables: small-caps header, row dividers, right-aligned tabular numbers, hover tint */
.hms-table { padding: 0; overflow: hidden; }
.hms-table:hover { transform: none; box-shadow: var(--shadow); border-color: var(--line); }
.hms-tr { display: grid; grid-template-columns: minmax(0, 2.4fr) minmax(0, 1.2fr) minmax(0, 1fr) minmax(0, 1.8fr) minmax(0, 1fr) minmax(0, 0.8fr);
  gap: 16px; align-items: center; min-height: 44px; padding: 12px 24px; border-top: 1px solid var(--line-soft);
  transition: background 0.16s var(--ease); }
.hms-tr:first-child { border-top: 0; }
.hms-tr.head { min-height: 40px; background: var(--surface-2); padding: 8px 24px; border-top: 0; border-bottom: 1px solid var(--line); }
.hms-tr.head > div { font-size: 11px; font-weight: 600; letter-spacing: 0.06em; text-transform: uppercase; color: var(--ink-3); }
.hms-tr:not(.head):hover { background: var(--row-hover); }
.hms-tr .r { text-align: right; justify-self: end; }
.hms-person { display: flex; align-items: center; gap: 12px; min-width: 0; }
.hms-cell { font-size: 14px; color: var(--ink-2); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.hms-num { font-family: var(--font-mono); font-size: 13px; font-weight: 500; font-variant-numeric: tabular-nums; color: var(--ink); }
.txt-bad { color: var(--red-ink) !important; }
.txt-ok { color: var(--green-ink) !important; }
.hms-feecell { min-width: 0; }
.hms-feecell .hms-meta { margin-top: 0; }
.hms-feecell .hms-bar { margin-top: 8px; }

/* Rooms */
.hms-room-title { font-family: var(--font-display); font-size: 16px; font-weight: 600; color: var(--ink); }
.hms-room-meta { font-size: 13px; color: var(--ink-3); margin-top: 2px; }
.hms-segs { display: flex; gap: 4px; margin: 16px 0 0; }
.hms-seg { flex: 1; height: 8px; border-radius: 4px; background: var(--track); box-shadow: inset 0 1px 1px rgba(17, 24, 39, 0.05); }
.hms-seg.on { background: linear-gradient(90deg, var(--primary-400), var(--primary)); }
.is-full .hms-seg.on { background: linear-gradient(90deg, var(--red-400), var(--red)); }
.hms-occ-list { margin-top: 16px; }

/* Forms: card, caption-style labels, 42px controls, indigo ring on focus */
[data-testid="stForm"] { background: var(--surface); border: 1px solid var(--line) !important; border-radius: var(--r-card);
  padding: 24px; box-shadow: var(--shadow); }
[data-testid="stWidgetLabel"] p, [data-testid="stWidgetLabel"] label { font-size: 11px !important; font-weight: 600 !important;
  letter-spacing: 0.06em !important; text-transform: uppercase; color: var(--ink-2) !important; line-height: 1.4 !important; }
[data-baseweb="input"] > div, [data-baseweb="select"] > div, [data-baseweb="textarea"] {
  background: var(--surface) !important; border: 1px solid var(--line-strong) !important;
  border-radius: var(--r-control) !important; min-height: 42px; box-shadow: inset 0 1px 1px rgba(17, 24, 39, 0.03);
  transition: border-color 0.16s, box-shadow 0.16s !important; }
[data-baseweb="input"]:hover > div, [data-baseweb="select"]:hover > div, [data-baseweb="textarea"]:hover { border-color: #B4BAC6 !important; }
[data-baseweb="input"]:focus-within > div, [data-baseweb="select"]:focus-within > div,
[data-baseweb="textarea"]:focus-within { border-color: var(--primary) !important; box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.16) !important; }
[data-baseweb="input"] input, [data-baseweb="select"] div, textarea { color: var(--ink) !important; font-size: 14px !important;
  background: transparent !important; }
[data-baseweb="input"] input::placeholder, textarea::placeholder { color: var(--ink-4) !important; }
[data-baseweb="textarea"] textarea { padding: 12px 14px !important; line-height: 1.55 !important; }
[data-testid="stNumberInputStepDown"], [data-testid="stNumberInputStepUp"] { color: var(--ink-3) !important; border-radius: 6px; }
[data-testid="stNumberInputStepDown"]:hover, [data-testid="stNumberInputStepUp"]:hover { background: var(--gray-tint) !important; color: var(--ink) !important; }
[data-baseweb="popover"] [data-baseweb="menu"] { background: var(--surface) !important; border: 1px solid var(--line) !important;
  border-radius: 12px !important; box-shadow: 0 16px 40px -16px rgba(17, 24, 39, 0.28) !important; padding: 4px !important; }
[role="option"] { border-radius: 8px !important; margin: 1px 0; font-size: 14px !important; color: var(--ink-2) !important; }
[role="option"]:hover { background: var(--gray-tint) !important; color: var(--ink) !important; }
[role="option"][aria-selected="true"] { background: var(--primary-tint) !important; color: var(--primary-600) !important; font-weight: 600; }
[data-testid="stCaptionContainer"] p { color: var(--ink-3) !important; font-size: 13px !important; }

/* Streamlit gives markdown blocks a -16px bottom margin. Cancel it only where a card sits above a widget. */
[data-testid="stMarkdownContainer"]:has(.hms-gap-below) { margin-bottom: 0 !important; }

/* Buttons: one primary system. Indigo gradient, inner highlight, soft tinted shadow. */
.stButton > button, [data-testid="stFormSubmitButton"] > button {
  height: 42px; min-height: 42px; padding: 0 18px; border-radius: var(--r-control) !important; border: 0 !important;
  background: linear-gradient(180deg, #5B55F0 0%, #4338CA 100%) !important; color: #FFFFFF !important;
  font-family: var(--font-ui) !important; font-size: 14px !important; font-weight: 600 !important; letter-spacing: -0.005em;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.2), 0 1px 2px rgba(67, 56, 202, 0.30), 0 4px 12px -4px rgba(79, 70, 229, 0.45) !important;
  transition: transform 0.16s var(--ease), box-shadow 0.16s var(--ease), background 0.16s var(--ease) !important; }
.stButton > button:hover, [data-testid="stFormSubmitButton"] > button:hover {
  transform: translateY(-1px); color: #FFFFFF !important;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.2), 0 2px 4px rgba(67, 56, 202, 0.30), 0 10px 20px -8px rgba(79, 70, 229, 0.55) !important; }
.stButton > button:active, [data-testid="stFormSubmitButton"] > button:active {
  transform: translateY(0) scale(0.985); box-shadow: inset 0 1px 2px rgba(30, 27, 75, 0.25) !important; }
.stButton > button:focus-visible, [data-testid="stFormSubmitButton"] > button:focus-visible {
  outline: 3px solid rgba(79, 70, 229, 0.35) !important; outline-offset: 2px; }
.stButton > button:disabled, [data-testid="stFormSubmitButton"] > button:disabled {
  background: #E9EBF0 !important; color: #9CA3AF !important; box-shadow: none !important; transform: none !important;
  cursor: not-allowed; }
[data-testid="stBaseButton-secondary"] { background: var(--surface) !important; color: var(--ink) !important;
  border: 1px solid var(--line-strong) !important; box-shadow: var(--shadow) !important; }
[data-testid="stBaseButton-secondary"]:hover { background: var(--surface-2) !important; border-color: #B4BAC6 !important;
  color: var(--ink) !important; transform: none !important; }

/* Flash messages: tinted, left accent bar, one slide in */
.hms-flash { position: relative; display: flex; align-items: center; gap: 12px; padding: 12px 16px 12px 20px; margin: 0 0 24px;
  border-radius: 12px; border: 1px solid; font-size: 14px; font-weight: 500; line-height: 1.5; overflow: hidden;
  animation: hmsSlide 0.25s var(--ease) backwards; }
.hms-flash::before { content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 3px; }
.hms-flash.success { background: var(--green-tint); border-color: var(--green-line); color: #065F46; }
.hms-flash.success::before { background: var(--green); }
.hms-flash.error { background: var(--red-tint); border-color: var(--red-line); color: #991B1B; }
.hms-flash.error::before { background: var(--red); }

/* Checklist (Add student) */
.hms-checks { margin: 16px 0 0; padding: 0; list-style: none; display: grid; gap: 8px; }
.hms-checks li { position: relative; padding-left: 16px; font-size: 14px; line-height: 1.55; color: var(--ink-2); }
.hms-checks li::before { content: ""; position: absolute; left: 0; top: 8px; width: 6px; height: 6px; border-radius: 50%; background: var(--primary); }

/* Motion: one fade on entry, a 1px lift, nothing ambient */
@keyframes hmsFade { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }
@keyframes hmsSlide { from { opacity: 0; transform: translateY(-4px); } to { opacity: 1; transform: none; } }
.hms-rise { animation: hmsFade 0.25s var(--ease) backwards; animation-delay: var(--d, 0s); }

/* Responsive */
@media (max-width: 1100px) {
  .hms-kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 900px) {
  .hms-2col { grid-template-columns: minmax(0, 1fr); }
}
@media (max-width: 760px) {
  .block-container { padding: 24px 16px 48px !important; }
  .hms-hero h1 { font-size: 26px; }
  .hms-kpis { grid-template-columns: minmax(0, 1fr); }
  .hms-col-opt { display: none !important; }
  .hms-tr { grid-template-columns: minmax(0, 1fr) auto auto; padding: 12px 16px; }
  .hms-tr.head { display: none; }
  .hms-bar-row { grid-template-columns: 64px minmax(0, 1fr) 36px; }
  .hms-bar-row .hms-pill { display: none; }
  .hms-donut { flex-direction: column; align-items: flex-start; }
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation: none !important; transition: none !important; }
}

"""

# Inline SVG icons for the sidebar, applied as CSS masks so the colour follows the nav state.
NAV_ICONS = {
    "Dashboard": "home", "Students": "users", "Rooms": "door", "Add student": "user-plus",
    "Allot room": "link", "Record fee": "wallet", "Complaints": "message",
}


def svg_data_uri(name):
    markup = (f'<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" '
              f'stroke="#000" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>')
    return "data:image/svg+xml," + quote(markup, safe="")


NAV_ICON_CSS = "".join(
    f'[data-testid="stSidebar"] div:nth-child({i + 1}) > label[data-testid="stRadioOption"]::before {{ '
    f'-webkit-mask-image: url("{svg_data_uri(NAV_ICONS[page])}"); mask-image: url("{svg_data_uri(NAV_ICONS[page])}"); }}'
    for i, page in enumerate(PAGE_NAMES))

STYLE_BLOCK = "<style>" + CSS + NAV_ICON_CSS + "</style>"


# ---------------------------------------------------------------------------
# Presentation helpers (pure HTML builders; every user value goes through esc())
# ---------------------------------------------------------------------------

TONE_CLASSES = ["tone-indigo", "tone-green", "tone-amber", "tone-red"]


def tone_for(name):
    """Deterministic avatar tone: the same name always gets the same colour across reruns and processes."""
    return TONE_CLASSES[sum(ord(ch) for ch in name) % len(TONE_CLASSES)]


def avatar(name, large=False):
    size = " lg" if large else ""
    return f'<span class="hms-avatar {tone_for(name)}{size}">{esc(initials(name))}</span>'


def pill(text, kind="muted"):
    return f'<span class="hms-pill {kind}">{esc(text)}</span>'


def bar_html(percent, tone="", delay=0.0):
    pct = max(0.0, min(percent, 100.0))
    return f'<div class="hms-bar {tone}"><span style="width:{pct:.1f}%;--d:{delay:.2f}s"></span></div>'


def ring_html(percent, delay):
    pct = max(0.0, min(percent, 100.0))
    return (f'<svg class="hms-ring" viewBox="0 0 120 120" role="img" aria-label="{pct:.0f} percent collected" '
            f'style="--d:{delay:.2f}s"><defs><linearGradient id="hmsRingGrad" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#34D399"/><stop offset="1" stop-color="#059669"/></linearGradient></defs><circle class="trk" cx="60" cy="60" r="50"/>'
            f'<circle class="arc" cx="60" cy="60" r="50" pathLength="100" stroke="url(#hmsRingGrad)" '
            f'stroke-dasharray="{pct:.1f} 100" transform="rotate(-90 60 60)"/>'
            f'<text x="60" y="66" text-anchor="middle">{pct:.0f}%</text></svg>')


def empty_state(icon, title, text):
    return (f'<div class="hms-empty"><span class="hms-ico tone-indigo">{svg(icon, 16)}</span>'
            f'<h3>{esc(title)}</h3><p>{esc(text)}</p></div>')


def section_head(title, subtitle=""):
    note = f'<div class="hms-sub-note">{esc(subtitle)}</div>' if subtitle else ""
    return f'<div class="hms-sec-head"><div class="hms-section">{esc(title)}</div>{note}</div>'


def page_header(title, subtitle):
    show_html(f'<div class="hms-hero hms-rise"><h1>{esc(title)}</h1><p>{esc(subtitle)}</p></div>')


def kpi_html(label, value, sub, tone, icon, delay, bar=None, bar_tone=""):
    bar_block = f'<div class="hms-bar-wrap">{bar_html(bar, bar_tone, delay + 0.1)}</div>' if bar is not None else ""
    return (f'<div class="hms-card hms-rise" style="--d:{delay:.2f}s">'
            f'<div class="hms-kpi-top"><span class="hms-cap">{esc(label)}</span>'
            f'<span class="hms-ico {tone}">{svg(icon, 16)}</span></div>'
            f'<div class="hms-metric-val">{esc(value)}</div>'
            f'<div class="hms-metric-sub">{esc(sub)}</div>{bar_block}</div>')


def occupancy_html(m, delay):
    return (f'<div class="hms-card hms-rise" style="--d:{delay:.2f}s">'
            f'<div class="hms-kpi-top"><span class="hms-cap">Occupancy</span>'
            f'<span class="hms-ico tone-indigo">{svg("bed", 16)}</span></div>'
            f'<div class="hms-metric-val">{m["occupancy"]:.0f}%</div>'
            f'<div class="hms-metric-sub">{m["occupied"]} of {m["total_beds"]} beds occupied</div>'
            f'<div class="hms-bar-wrap">{bar_html(m["occupancy"], "", delay + 0.1)}</div>'
            f'<div class="hms-stats"><div><div class="hms-stat-val">{m["occupied"]}</div>'
            f'<div class="hms-cap">Occupied</div></div>'
            f'<div><div class="hms-stat-val">{m["available"]}</div>'
            f'<div class="hms-cap">Available</div></div></div></div>')


def flash_html(kind, message):
    icon = "check" if kind == "success" else "alert"
    tone = "tone-green" if kind == "success" else "tone-red"
    return (f'<div class="hms-flash {kind}"><span class="hms-ico {tone}">{svg(icon, 14)}</span>'
            f'<span>{esc(message)}</span></div>')


def render_flash():
    messages = st.session_state.get("flash", [])
    st.session_state["flash"] = []
    for kind, message in messages:
        show_html(flash_html(kind, message))


def room_bar_row(room, delay):
    occupied = len(room.student_ids)
    pct = (occupied * 100 / room.capacity) if room.capacity else 0
    label, state_tone = room_state(room)
    bar_tone = "bad" if state_tone == "bad" else ""
    pill_kind = {"bad": "bad", "muted": "muted", "ok": "info"}[state_tone]
    return (f'<div class="hms-bar-row"><span class="hms-bar-lbl">Room {room.room_number}</span>'
            f'{bar_html(pct, bar_tone, delay)}'
            f'<span class="hms-bar-val">{occupied}/{room.capacity}</span>'
            f'{pill(label, pill_kind)}</div>')


def room_tile(room, delay):
    occupied = len(room.student_ids)
    pct = (occupied * 100 / room.capacity) if room.capacity else 0
    label, state_tone = room_state(room)
    bar_tone = "bad" if state_tone == "bad" else ""
    pill_kind = {"bad": "bad", "muted": "muted", "ok": "info"}[state_tone]
    return (f'<div class="hms-tile"><div class="hms-tile-top"><span class="hms-tile-name">Room {room.room_number}</span>'
            f'{pill(label, pill_kind)}</div>{bar_html(pct, bar_tone, delay)}'
            f'<div class="hms-tile-val">{occupied} of {room.capacity} beds filled</div></div>')


def fee_row(student, delay):
    paid_pct = (student.fee_paid * 100 / student.total_fee) if student.total_fee else 0
    return (f'<div class="hms-row">{avatar(student.name)}'
            f'<div class="hms-grow"><div class="hms-name">{esc(student.name)}</div>'
            f'<div class="hms-meta"><span class="hms-id">{esc(student.student_id)}</span> \u00b7 {money(student.fee_paid)} of '
            f'{money(student.total_fee)} paid</div>{bar_html(paid_pct, "", delay)}</div>'
            f'<span class="hms-amt">{money(student.fee_balance())}</span></div>')


def complaint_items(hostel):
    """Every logged complaint, grouped by student ID, in the order it was logged."""
    return [(s, text) for s in sorted(hostel.students.values(), key=lambda s: s.student_id)
            for text in s.complaints]


def complaint_row(student, text):
    room = f"Room {student.room_number}" if student.room_number is not None else "No room yet"
    return (f'<div class="hms-row">{avatar(student.name)}<div class="hms-grow">'
            f'<div class="hms-name">{esc(student.name)}</div>'
            f'<div class="hms-meta"><span class="hms-id">{esc(student.student_id)}</span> \u00b7 {esc(room)}</div>'
            f'<div class="hms-quote">{esc(text)}</div></div></div>')


def student_row_html(student):
    balance = student.fee_balance()
    paid_pct = (student.fee_paid * 100 / student.total_fee) if student.total_fee else 0
    if student.room_number is not None:
        room = pill(f"Room {student.room_number}", "info")
    else:
        room = pill("No room yet", "muted")
    if balance <= 0:
        balance_cell = '<span class="hms-num txt-ok">Cleared</span>'
    else:
        balance_cell = f'<span class="hms-num txt-bad">{money(balance)}</span>'
    if student.complaints:
        complaints_cell = pill(str(len(student.complaints)), "warn")
    else:
        complaints_cell = '<span class="hms-meta">0</span>'
    fee_cell = (f'<div class="hms-feecell"><div class="hms-cell">{money(student.fee_paid)} of '
                f'{money(student.total_fee)}</div>{bar_html(paid_pct, "ok" if balance <= 0 else "")}</div>')
    person = (f'<div class="hms-person">{avatar(student.name)}<div class="hms-grow">'
              f'<div class="hms-name">{esc(student.name)}</div>'
              f'<div class="hms-meta"><span class="hms-id">{esc(student.student_id)}</span> \u00b7 {esc(student.phone)}</div></div></div>')
    return (f'<div class="hms-tr">{person}'
            f'<div class="hms-cell hms-col-opt">{esc(student.course)}</div>'
            f'<div>{room}</div>'
            f'<div class="hms-col-opt">{fee_cell}</div>'
            f'<div class="r">{balance_cell}</div>'
            f'<div class="r hms-col-opt">{complaints_cell}</div></div>')


def students_table_html(students):
    head = ('<div class="hms-tr head"><div>Student</div><div class="hms-col-opt">Course</div><div>Room</div>'
            '<div class="hms-col-opt">Fees paid</div><div class="r">Balance</div>'
            '<div class="r hms-col-opt">Complaints</div></div>')
    rows = "".join(student_row_html(s) for s in students)
    return f'<div class="hms-card flat hms-table hms-rise">{head}{rows}</div>'


def room_card_html(room, hostel, delay):
    occupied = len(room.student_ids)
    state_label, state_tone = room_state(room)
    pill_kind = {"bad": "bad", "muted": "muted", "ok": "info"}[state_tone]
    segments = "".join(f'<span class="hms-seg{" on" if i < occupied else ""}"></span>'
                       for i in range(room.capacity))
    if room.student_ids:
        occupants = "".join(occupant_row(sid, hostel) for sid in room.student_ids)
    else:
        occupants = '<div class="hms-meta">Ready for allotment. No one assigned yet.</div>'
    full_class = " is-full" if state_tone == "bad" else ""
    return (f'<div class="hms-card hms-rise{full_class}" style="--d:{delay:.2f}s">'
            f'<div class="hms-kpi-top"><div><div class="hms-room-title">Room {room.room_number}</div>'
            f'<div class="hms-room-meta">Capacity {room.capacity} \u00b7 {occupied} occupied</div></div>'
            f'{pill(state_label, pill_kind)}</div>'
            f'<div class="hms-segs">{segments}</div>'
            f'<div class="hms-occ-list">{occupants}</div></div>')


def occupant_row(student_id, hostel):
    student = hostel.students.get(student_id)
    name = student.name if student else "Unknown student"
    course = student.course if student else ""
    meta = student_id + (" \u00b7 " + course if course else "")
    return (f'<div class="hms-row">{avatar(name)}<div class="hms-grow">'
            f'<div class="hms-name">{esc(name)}</div><div class="hms-meta">{esc(meta)}</div></div></div>')


def option_labels(students):
    return {s.student_id: f"{s.student_id} \u00b7 {s.name}" for s in students}


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------

def page_dashboard(hostel):
    m = hostel_metrics(hostel)
    page_header("Overview", datetime.now().strftime("%A, %d %B %Y") + " \u00b7 live occupancy, fees and allotments")

    waiting = m["students"] - m["allotted"]
    show_html(
        '<div class="hms-kpis">'
        + kpi_html("Students", m["students"], f'{m["allotted"]} with a room \u00b7 {waiting} waiting',
                   "tone-indigo", "users", 0.00,
                   bar=(m["allotted"] * 100 / m["students"]) if m["students"] else 0)
        + occupancy_html(m, 0.05)
        + kpi_html("Fees collected", money(m["collected"]),
                   f'{m["collected_pct"]:.0f}% of {money(m["billed"])} billed', "tone-green", "wallet", 0.10,
                   bar=m["collected_pct"], bar_tone="ok")
        + kpi_html("Fee balance", money(m["balance"]),
                   f'Outstanding across {m["owing"]} student(s)', "tone-red", "alert", 0.15)
        + "</div>")

    rooms = sorted(hostel.rooms.values(), key=lambda r: r.room_number)
    if m["billed"]:
        collected = m["collected_pct"]
        fee_body = (f'<div class="hms-donut">{ring_html(collected, 0.2)}<div class="hms-legend">'
                    f'<div class="hms-leg"><span class="hms-sw sw-green"></span>Collected '
                    f'<b>{collected:.0f}%</b></div>'
                    f'<div class="hms-leg"><span class="hms-sw sw-track"></span>Outstanding '
                    f'<b>{100 - collected:.0f}%</b></div></div></div>')
    else:
        fee_body = empty_state("wallet", "No fees billed yet", "Fee totals appear here once a student is added.")

    if rooms:
        legend = ('<div class="hms-legend-row"><span class="item"><span class="hms-sw sw-red"></span>Full</span>'
                  '<span class="item"><span class="hms-sw sw-primary"></span>Partly filled</span>'
                  '<span class="item"><span class="hms-sw sw-track"></span>Empty</span></div>')
        room_body = legend + '<div class="hms-bars">' + "".join(
            room_bar_row(r, 0.2 + 0.03 * i) for i, r in enumerate(rooms)) + "</div>"
    else:
        room_body = empty_state("door", "No rooms yet", "Add a room on the Rooms page to start allotting beds.")

    foot = ""
    if m["billed"]:
        foot = ('<div class="hms-foot">'
                f'<div><div class="hms-cap">Billed</div><div class="hms-stat-val">{money(m["billed"])}</div></div>'
                f'<div><div class="hms-cap">Collected</div><div class="hms-stat-val">{money(m["collected"])}</div></div>'
                f'<div><div class="hms-cap">Outstanding</div><div class="hms-stat-val">{money(m["balance"])}</div></div>'
                '</div>')
    show_html(
        '<div class="hms-2col">'
        f'<div class="hms-card hms-rise" style="--d:0.2s">{section_head("Fee collection", "Share of billed fees collected so far")}{fee_body}{foot}</div>'
        f'<div class="hms-card hms-rise" style="--d:0.25s">{section_head("Room occupancy", "Filled beds in each room")}{room_body}</div>'
        '</div>')

    if rooms:
        tiles = "".join(room_tile(r, 0.3 + 0.02 * i) for i, r in enumerate(rooms))
        show_html(f'<div class="hms-card hms-rise hms-tiles-card" style="--d:0.3s">'
                  f'{section_head("Rooms at a glance", "Occupancy and status for every room")}'
                  f'<div class="hms-tiles">{tiles}</div></div>')

    owing = sorted((s for s in hostel.students.values() if s.fee_balance() > 0),
                   key=lambda s: s.fee_balance(), reverse=True)
    if owing:
        rows = "".join(fee_row(s, 0.2 + 0.04 * i) for i, s in enumerate(owing[:6]))
        more = f'<div class="hms-note">+ {len(owing) - 6} more on the Record fee page</div>' if len(owing) > 6 else ""
        fees_body = f'<div class="hms-list">{rows}{more}</div>'
    else:
        fees_body = empty_state("check", "All accounts settled", "No student has a pending fee balance.")

    items = complaint_items(hostel)
    if items:
        feed = "".join(complaint_row(s, text) for s, text in items[:4])
        more = f'<div class="hms-note">+ {len(items) - 4} more on the Complaints page</div>' if len(items) > 4 else ""
        complaints_body = f'<div class="hms-list">{feed}{more}</div>'
    else:
        complaints_body = empty_state("message", "No complaints logged", "When residents report an issue, it will show up here.")

    show_html(
        '<div class="hms-2col">'
        f'<div class="hms-card hms-rise" style="--d:0.3s">{section_head("Fees outstanding", "Largest balances first")}{fees_body}</div>'
        f'<div class="hms-card hms-rise" style="--d:0.35s">{section_head("Recent complaints", f"{len(items)} logged in total")}{complaints_body}</div>'
        '</div>')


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
        show_html(students_table_html(shown))
    else:
        show_html(empty_state("search", "No matches", "Try a different name, ID, room or filter."))


def page_rooms(hostel):
    rooms = sorted(hostel.rooms.values(), key=lambda r: r.room_number)
    free = sum(r.available_beds() for r in rooms)
    page_header("Rooms", f"{len(rooms)} rooms \u00b7 {free} beds available across the hostel")

    show_html(section_head("Add a room", "Room numbers must be unique. Capacity is the number of beds."))
    with st.form("add_room_form", border=False):
        c1, c2, c3 = st.columns([2, 2, 1], vertical_alignment="bottom")
        with c1:
            st.number_input("Room number", step=1, value=None, placeholder="e.g. 106", key=K_AR["number"])
        with c2:
            st.number_input("Capacity (beds)", step=1, value=None, placeholder="e.g. 2", key=K_AR["capacity"])
        with c3:
            st.form_submit_button("Add room", on_click=on_add_room, type="primary", width="stretch")

    if not rooms:
        show_html(empty_state("door", "No rooms yet", "Add your first room above. Students can be allotted once "
                                                    "a room exists."))
        return
    show_html(f'<div style="margin-top:24px">{section_head("All rooms")}</div>'
              '<div class="hms-grid">'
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
            + section_head("Before you save", "These checks run automatically.")
            + '<ul class="hms-checks"><li>Student ID must be unique.</li><li>All fields are required.</li>'
              '<li>Phone must contain digits.</li><li>Total fee must be greater than zero.</li></ul>'
            + '<div class="hms-stats">'
            + f'<div><div class="hms-stat-val">{len(students)}</div><div class="hms-cap">Students</div></div>'
            + f'<div><div class="hms-stat-val">{free_rooms}</div><div class="hms-cap">Free rooms</div></div>'
            + '</div></div>')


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
                f'<div class="hms-row">{avatar(s.name)}<div class="hms-grow">'
                f'<div class="hms-name">{esc(s.name)}</div>'
                f'<div class="hms-meta"><span class="hms-id">{esc(s.student_id)}</span> \u00b7 {esc(s.course)}</div></div>'
                f'{pill(f"Room {s.room_number}", "info")}</div>'
                for s in allotted[:12])
            more = f'<div class="hms-note">+ {len(allotted) - 12} more on the Students page</div>' if len(allotted) > 12 else ""
            body = f'<div class="hms-list">{rows}{more}</div>'
        else:
            body = '<div class="hms-note">No one has been allotted a room yet.</div>'
        allot_sub = f"{len(allotted)} allotted \u00b7 {len(unallotted)} waiting"
        show_html(f'<div class="hms-card hms-rise" style="--d:0.1s">'
                  f'{section_head("Current allotments", allot_sub)}{body}</div>')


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
            show_html('<div class="hms-card hms-rise hms-gap-below"><div class="hms-note">Select a student to see the balance '
                      'before and after this payment.</div></div>')
            st.button("Record payment", type="primary", disabled=True)
        else:
            before = student.fee_balance()
            amount = st.session_state.get(K_FE["amount"])
            if before <= 0:
                after_html = pill("Fully paid, no balance left", "ok")
            elif isinstance(amount, (int, float)) and 0 < amount <= before:
                after_html = pill(f"{money(before - amount)} after this payment", "info")
            elif isinstance(amount, (int, float)) and amount > before:
                after_html = pill(f"Above the balance of {money(before)}", "bad")
            else:
                after_html = pill("Enter an amount to preview the new balance", "muted")
            if isinstance(amount, (int, float)) and amount > 0:
                after_value = money(max(before - amount, 0))
            else:
                after_value = "\u2014"
            show_html(
                '<div class="hms-card hms-rise">'
                f'<div class="hms-person">{avatar(student.name, large=True)}<div class="hms-grow">'
                f'<div class="hms-name">{esc(student.name)}</div>'
                f'<div class="hms-meta"><span class="hms-id">{esc(student.student_id)}</span> \u00b7 Total {money(student.total_fee)} '
                f'\u00b7 Paid {money(student.fee_paid)}</div></div></div>'
                '<div class="hms-stats">'
                f'<div><div class="hms-cap">Balance now</div><div class="hms-stat-big">{money(before)}</div></div>'
                f'<div><div class="hms-cap">Balance after payment</div><div class="hms-stat-big">{after_value}</div></div>'
                '</div>'
                f'<div style="margin-top:16px">{after_html}</div></div>')
            st.button("Record payment", type="primary", on_click=on_record_fee, disabled=before <= 0)

    with right:
        owing = sorted((s for s in students if s.fee_balance() > 0), key=lambda s: s.fee_balance(), reverse=True)
        if owing:
            rows = "".join(
                f'<div class="hms-row">{avatar(s.name)}<div class="hms-grow">'
                f'<div class="hms-name">{esc(s.name)}</div><div class="hms-meta"><span class="hms-id">{esc(s.student_id)}</span></div></div>'
                f'<span class="hms-amt">{money(s.fee_balance())}</span></div>'
                for s in owing[:10])
            body = f'<div class="hms-list">{rows}</div>'
        else:
            body = '<div class="hms-note">Every account is settled. No pending balances.</div>'
        show_html(f'<div class="hms-card hms-rise" style="--d:0.1s">'
                  f'{section_head("Outstanding balances", f"{len(owing)} student(s) still owe fees")}{body}</div>')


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
        items = complaint_items(hostel)
        if not items:
            show_html(empty_state("message", "No complaints logged",
                                  "When residents report an issue, it will show up here."))
            return
        cards = "".join(
            f'<div class="hms-card compact hms-rise" style="--d:{0.04 * min(i, 12):.2f}s;margin-bottom:12px">'
            f'{complaint_row(s, text)}</div>'
            for i, (s, text) in enumerate(items))
        show_html(f'<div class="hms-sec-head"><div class="hms-section">Complaint log</div>'
                  f'<div class="hms-sub-note">Sorted by student ID.</div></div>{cards}')


PAGE_RENDERERS = {
    "Dashboard": page_dashboard,
    "Students": page_students,
    "Rooms": page_rooms,
    "Add student": page_add_student,
    "Allot room": page_allot,
    "Record fee": page_fee,
    "Complaints": page_complaints,
}


LOGO_MARK = ('<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true">'
             '<rect x="3" y="3" width="8" height="8" rx="2.5" fill="#FFFFFF"/>'
             '<rect x="13" y="3" width="8" height="8" rx="2.5" fill="#FFFFFF" fill-opacity=".55"/>'
             '<rect x="3" y="13" width="8" height="8" rx="2.5" fill="#FFFFFF" fill-opacity=".55"/>'
             '<rect x="13" y="13" width="8" height="8" rx="2.5" fill="#FFFFFF"/></svg>')


def render_sidebar(hostel):
    with st.sidebar:
        show_html('<div class="hms-brand"><div class="hms-logo">' + LOGO_MARK + '</div>'
                  '<div><div class="hms-brand-name">Hostel</div>'
                  '<div class="hms-brand-sub">Management System</div></div></div>')
        show_html('<div class="hms-nav-label">Menu</div>')
        choice = st.radio("Navigate", PAGE_NAMES, key=K_NAV, label_visibility="collapsed")
        show_html(f'<div class="hms-side-stat"><b>{len(hostel.students)}</b> students \u00b7 '
                  f'<b>{len(hostel.rooms)}</b> rooms<br>Saved to {esc(DATA_FILE_NAME)}</div>')
        show_html('<div class="hms-credit">Crafted by <b>Manav Kumar</b> \u00b7 26UCES0302</div>')
    return choice


def main():
    st.set_page_config(page_title="Hostel Management", page_icon=":material/apartment:",
                       layout="wide", initial_sidebar_state="auto")
    st.markdown(compact(STYLE_BLOCK), unsafe_allow_html=True)
    init_state()
    hostel = st.session_state.hostel
    choice = render_sidebar(hostel)
    render_flash()
    PAGE_RENDERERS[choice](hostel)


if __name__ == "__main__":
    main()
