"""
Hostel Management System - graphical front end (Tkinter).

Run from the project folder:   python3 tkinter_app.py
Requires logic.py in the same folder. Works on macOS, Windows and Linux.
"""

import os
import shutil
import sys
import tkinter as tk
from datetime import datetime
from tkinter import font as tkfont
from tkinter import messagebox, ttk
from types import SimpleNamespace

from logic import Hostel, Student

# Always keep the data file next to this script, no matter where the app is launched from.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "hostel_data.json")

IS_MAC = sys.platform == "darwin"
MOD = "Command" if IS_MAC else "Control"       # keyboard modifier used for shortcuts
MOD_LABEL = "\u2318" if IS_MAC else "Ctrl"     # shown to the user in hints
CURRENCY = "\u20b9"                           # Indian rupee sign

# ---------- colour palette ----------
BG = "#F1F5F9"
CARD = "#FFFFFF"
BORDER = "#E2E8F0"
ROW_ALT = "#F8FAFC"
TEXT = "#0F172A"
MUTED = "#64748B"
SIDEBAR = "#0F172A"
SIDEBAR_HOVER = "#1E293B"
SIDEBAR_TEXT = "#CBD5E1"
SIDEBAR_MUTED = "#64748B"
ACCENT = "#4F46E5"
ACCENT_HOVER = "#4338CA"
ACCENT_SOFT = "#EEF2FF"
SUCCESS = "#059669"
SUCCESS_SOFT = "#D1FAE5"
DANGER = "#DC2626"
DANGER_SOFT = "#FEE2E2"
INFO_BLUE = "#0EA5E9"
NEUTRAL_SOFT = "#E2E8F0"

F = SimpleNamespace()  # fonts, filled in by build_fonts()


# ---------- fonts & formatting ----------

def build_fonts(root):
    """Pick the best installed font family (Helvetica Neue on macOS) and create named fonts."""
    available = set(tkfont.families(root))
    family = next((name for name in ("SF Pro Text", "Helvetica Neue", "Helvetica", "Arial")
                   if name in available), "Helvetica")

    def make(size, weight="normal"):
        return tkfont.Font(root=root, family=family, size=size, weight=weight)

    F.title = make(24, "bold")
    F.subtitle = make(13)
    F.h2 = make(16, "bold")
    F.body = make(13)
    F.body_bold = make(13, "bold")
    F.small = make(11)
    F.small_bold = make(11, "bold")
    F.caption = make(10, "bold")
    F.stat = make(26, "bold")
    F.nav = make(14)
    F.button = make(13, "bold")


def money(amount):
    return f"{CURRENCY}{amount:,}"


# ---------- validation ----------

class FormError(Exception):
    """Invalid user input. The message is shown to the user."""


def require_text(raw, label):
    text = raw.strip()
    if not text:
        raise FormError(f"{label} is required.")
    return text


def parse_positive_int(raw, label):
    text = raw.strip()
    if not text:
        raise FormError(f"{label} is required.")
    try:
        value = int(text)
    except ValueError:
        raise FormError(f"{label} must be a number.") from None
    if value <= 0:
        raise FormError(f"{label} must be greater than zero.")
    return value


# ---------- persistence ----------

def create_default_rooms(hostel):
    hostel.add_room(101, 2)
    hostel.add_room(102, 2)
    hostel.add_room(103, 2)
    hostel.add_room(104, 3)
    hostel.add_room(105, 3)


def save_hostel(hostel):
    """Write to a temporary file first, then swap it in, so a crash can't leave a half-written file."""
    tmp_path = DATA_FILE + ".tmp"
    hostel.save_to_file(tmp_path)
    os.replace(tmp_path, DATA_FILE)


def load_hostel():
    """Load saved data. Returns (hostel, warning_message_or_None)."""
    hostel = Hostel()
    if not os.path.exists(DATA_FILE):
        create_default_rooms(hostel)
        save_hostel(hostel)
        return hostel, None

    try:
        if hostel.load_from_file(DATA_FILE):
            return hostel, None
    except Exception:  # structurally invalid file (missing keys, wrong types, ...)
        pass

    # The file exists but can't be read. Keep a copy instead of silently overwriting it.
    backup = DATA_FILE + ".corrupt-backup"
    try:
        shutil.copy2(DATA_FILE, backup)
    except OSError:
        backup = None

    hostel = Hostel()
    create_default_rooms(hostel)
    save_hostel(hostel)
    if backup:
        warning = ("The saved data could not be read, so a fresh file was created. "
                   f"The old file was kept as {os.path.basename(backup)}.")
    else:
        warning = "The saved data could not be read, so a fresh file was created."
    return hostel, warning


# ---------- widget helpers ----------

def is_descendant(widget, ancestor):
    while widget is not None:
        if widget is ancestor:
            return True
        widget = widget.master
    return False


def text_label(parent, text, font=None, fg=TEXT, **options):
    return tk.Label(parent, text=text, font=font or F.body, fg=fg,
                    bg=parent["bg"], **options)


def make_card(parent, padding=(24, 22)):
    """A white rounded-looking panel with a thin border. Returns (outer, body)."""
    outer = tk.Frame(parent, bg=CARD, highlightbackground=BORDER, highlightcolor=BORDER,
                     highlightthickness=1)
    body = tk.Frame(outer, bg=CARD, padx=padding[0], pady=padding[1])
    body.pack(fill="both", expand=True)
    return outer, body


def make_table(parent, columns):
    """columns: list of (column_id, heading, width, anchor). Returns (outer, tree)."""
    outer = tk.Frame(parent, bg=CARD, highlightbackground=BORDER, highlightcolor=BORDER,
                     highlightthickness=1)
    inner = tk.Frame(outer, bg=CARD)
    inner.pack(fill="both", expand=True)

    tree = ttk.Treeview(inner, columns=[c[0] for c in columns], show="headings",
                        style="Modern.Treeview", selectmode="browse")
    for col_id, heading, width, anchor in columns:
        tree.heading(col_id, text=heading, anchor=anchor)
        tree.column(col_id, width=width, anchor=anchor, minwidth=60)

    scrollbar = ttk.Scrollbar(inner, orient="vertical", command=tree.yview,
                              style="Modern.Vertical.TScrollbar")
    tree.configure(yscrollcommand=scrollbar.set)
    tree.grid(row=0, column=0, sticky="nsew")
    scrollbar.grid(row=0, column=1, sticky="ns")
    inner.rowconfigure(0, weight=1)
    inner.columnconfigure(0, weight=1)

    tree.tag_configure("odd", background=ROW_ALT)
    return outer, tree


def form_field(parent, row, col, caption, widget_cls, colspan=1, **options):
    """Uppercase caption above an input widget. Returns the input widget."""
    tk.Label(parent, text=caption.upper(), font=F.caption, fg=MUTED, bg=CARD,
             anchor="w").grid(row=row, column=col, columnspan=colspan, sticky="ew",
                              padx=(0 if col == 0 else 12, 0), pady=(0, 6))
    widget = widget_cls(parent, **options)
    widget.grid(row=row + 1, column=col, columnspan=colspan, sticky="ew",
                padx=(0 if col == 0 else 12, 0), pady=(0, 16))
    return widget


def accent_button(parent, text, command):
    return ttk.Button(parent, text=text, command=command, style="Accent.TButton", cursor="hand2")


def ghost_button(parent, text, command):
    return ttk.Button(parent, text=text, command=command, style="Ghost.TButton", cursor="hand2")


def draw_bar(canvas, fraction, color=ACCENT):
    canvas.delete("all")
    width = max(canvas.winfo_width(), 1)
    height = max(canvas.winfo_height(), 1)
    canvas.create_rectangle(0, 0, width, height, fill=BORDER, outline="")
    filled = int(width * max(0.0, min(fraction, 1.0)))
    if filled > 0:
        canvas.create_rectangle(0, 0, filled, height, fill=color, outline="")


def occupancy_bar(parent, room):
    """Canvas progress bar for a room's occupancy, drawn to fit its width."""
    capacity = room.capacity or 0
    fraction = len(room.student_ids) / capacity if capacity else 0
    bar = tk.Canvas(parent, height=10, bg=parent["bg"], highlightthickness=0, bd=0)
    bar.bind("<Configure>", lambda e, c=bar, f=fraction: draw_bar(c, f))
    return bar


class ScrollableFrame(tk.Frame):
    """A vertically scrollable area. Mouse/trackpad wheel scrolls it while the pointer is over it."""

    def __init__(self, parent, bg):
        super().__init__(parent, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0)
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview,
                                  style="Modern.Vertical.TScrollbar")
        self.canvas.configure(yscrollcommand=scrollbar.set)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self._window = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.inner.bind("<Configure>", self._on_inner_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.bind_all("<MouseWheel>", self._on_wheel, add="+")
        self.bind_all("<Button-4>", self._on_wheel, add="+")
        self.bind_all("<Button-5>", self._on_wheel, add="+")

    def _on_inner_configure(self, _event):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, event):
        self.canvas.itemconfigure(self._window, width=event.width)

    def _on_wheel(self, event):
        target = self.winfo_containing(event.x_root, event.y_root)
        if target is None or not is_descendant(target, self):
            return
        if event.num == 4:
            step = -1
        elif event.num == 5:
            step = 1
        else:
            step = -1 if event.delta > 0 else 1
        self.canvas.yview_scroll(step, "units")


# ---------- pages ----------

class Page(tk.Frame):
    """Base class for each screen shown in the content area."""

    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.app = app
        self.build()

    @property
    def hostel(self):
        return self.app.hostel

    def build(self):
        pass

    def refresh(self):
        """Re-read data from the hostel and update the widgets."""

    def focus_first(self):
        pass


class DashboardPage(Page):
    def build(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        stats = tk.Frame(self, bg=BG)
        stats.grid(row=0, column=0, sticky="ew")
        self.stat_widgets = {}
        specs = [
            ("students", "STUDENTS", ACCENT),
            ("beds", "BEDS OCCUPIED", SUCCESS),
            ("collected", "FEES COLLECTED", INFO_BLUE),
            ("pending", "FEES PENDING", DANGER),
        ]
        for i, (key, caption, color) in enumerate(specs):
            stats.columnconfigure(i, weight=1, uniform="stat")
            outer, body = make_card(stats, padding=(22, 18))
            outer.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 12, 0))
            stripe = tk.Frame(outer, bg=color, height=4)
            stripe.pack(side="top", fill="x", before=body)
            text_label(body, caption, F.caption, MUTED).pack(anchor="w")
            value = text_label(body, "0", F.stat, TEXT)
            value.pack(anchor="w", pady=(10, 2))
            sub = text_label(body, "", F.small, MUTED, wraplength=190, justify="left")
            sub.pack(anchor="w")
            self.stat_widgets[key] = (value, sub)

        lower = tk.Frame(self, bg=BG)
        lower.grid(row=1, column=0, sticky="nsew", pady=(18, 0))
        lower.columnconfigure(0, weight=3, uniform="lower")
        lower.columnconfigure(1, weight=2, uniform="lower")
        lower.rowconfigure(0, weight=1)

        occ_outer, occ_body = make_card(lower, padding=(24, 22))
        occ_outer.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        text_label(occ_body, "Room occupancy", F.h2).pack(anchor="w")
        text_label(occ_body, "Beds filled in each room", F.small, MUTED).pack(anchor="w", pady=(2, 14))
        self.occupancy_body = tk.Frame(occ_body, bg=CARD)
        self.occupancy_body.pack(fill="both", expand=True)

        comp_outer, comp_body = make_card(lower, padding=(24, 22))
        comp_outer.grid(row=0, column=1, sticky="nsew", padx=(12, 0))
        text_label(comp_body, "Complaints", F.h2).pack(anchor="w")
        self.complaint_hint = text_label(comp_body, "", F.small, MUTED)
        self.complaint_hint.pack(anchor="w", pady=(2, 14))
        self.complaints_body = tk.Frame(comp_body, bg=CARD)
        self.complaints_body.pack(fill="both", expand=True)

    def _set_stat(self, key, value, sub):
        value_label, sub_label = self.stat_widgets[key]
        value_label.config(text=value)
        sub_label.config(text=sub)

    def refresh(self):
        students = list(self.hostel.students.values())
        rooms = sorted(self.hostel.rooms.values(), key=lambda r: r.room_number)

        allotted = sum(1 for s in students if s.room_number is not None)
        total_beds = sum(r.capacity for r in rooms)
        occupied = sum(len(r.student_ids) for r in rooms)
        total_fees = sum(s.total_fee for s in students)
        collected = sum(s.fee_paid for s in students)
        owing = [s for s in students if s.fee_balance() > 0]
        pending = sum(s.fee_balance() for s in owing)
        percent = round(collected * 100 / total_fees) if total_fees else 0

        self._set_stat("students", str(len(students)),
                       f"{allotted} with a room \u00b7 {len(students) - allotted} without")
        self._set_stat("beds", f"{occupied}/{total_beds}",
                       f"{total_beds - occupied} bed(s) free across {len(rooms)} room(s)")
        self._set_stat("collected", money(collected),
                       f"{percent}% of {money(total_fees)} billed")
        self._set_stat("pending", money(pending),
                       f"{len(owing)} student(s) with pending fees")

        for widget in self.occupancy_body.winfo_children():
            widget.destroy()
        if not rooms:
            text_label(self.occupancy_body, "No rooms yet. Add one from the Rooms page.",
                       F.body, MUTED).pack(anchor="w")
        for room in rooms[:8]:
            row = tk.Frame(self.occupancy_body, bg=CARD)
            row.pack(fill="x", pady=6)
            row.columnconfigure(1, weight=1)
            tk.Label(row, text=f"Room {room.room_number}", font=F.body_bold, fg=TEXT,
                     bg=CARD, anchor="w", width=10).grid(row=0, column=0, sticky="w")
            occupancy_bar(row, room).grid(row=0, column=1, sticky="ew", padx=12)
            tk.Label(row, text=f"{len(room.student_ids)}/{room.capacity}", font=F.small_bold,
                     fg=MUTED, bg=CARD, width=7, anchor="e").grid(row=0, column=2, sticky="e")
        if len(rooms) > 8:
            text_label(self.occupancy_body, f"+ {len(rooms) - 8} more on the Rooms page",
                       F.small, MUTED).pack(anchor="w", pady=(8, 0))

        for widget in self.complaints_body.winfo_children():
            widget.destroy()
        entries = [(s.student_id, s.name, c) for s in students for c in s.complaints]
        self.complaint_hint.config(text=f"{len(entries)} complaint(s) logged")
        if not entries:
            text_label(self.complaints_body, "No complaints logged.", F.body, MUTED).pack(anchor="w")
        for sid, name, text in entries[:6]:
            item = tk.Frame(self.complaints_body, bg=CARD)
            item.pack(fill="x", pady=(0, 12))
            tk.Label(item, text=f"{sid} \u00b7 {name}", font=F.small_bold, fg=ACCENT,
                     bg=CARD, anchor="w").pack(anchor="w")
            tk.Label(item, text=text, font=F.body, fg=TEXT, bg=CARD, wraplength=300,
                     justify="left", anchor="w").pack(anchor="w")
        if len(entries) > 6:
            text_label(self.complaints_body, f"+ {len(entries) - 6} more on the Complaints page",
                       F.small, MUTED).pack(anchor="w")


class StudentsPage(Page):
    COLUMNS = [
        ("id", "Student ID", 100, "w"),
        ("name", "Name", 150, "w"),
        ("phone", "Phone", 115, "w"),
        ("course", "Course", 125, "w"),
        ("room", "Room", 60, "center"),
        ("fee", "Total fee", 95, "e"),
        ("paid", "Paid", 90, "e"),
        ("balance", "Balance", 100, "e"),
    ]

    def build(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        bar = tk.Frame(self, bg=BG)
        bar.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        text_label(bar, "Search", F.small_bold, MUTED).pack(side="left", padx=(0, 10))
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self.refresh())
        ttk.Entry(bar, textvariable=self.search_var, style="Modern.TEntry",
                  width=36).pack(side="left")
        self.count_label = text_label(bar, "", F.small, MUTED)
        self.count_label.pack(side="left", padx=16)
        accent_button(bar, "+  Add student",
                      lambda: self.app.show_page("add_student")).pack(side="right")

        outer, self.tree = make_table(self, self.COLUMNS)
        outer.grid(row=1, column=0, sticky="nsew")

    def refresh(self):
        query = self.search_var.get().strip().lower()
        self.tree.delete(*self.tree.get_children())
        students = list(self.hostel.students.values())
        shown = 0
        for student in students:
            room = "\u2014" if student.room_number is None else str(student.room_number)
            haystack = " ".join([student.student_id, student.name, student.phone,
                                 student.course, room]).lower()
            if query and query not in haystack:
                continue
            balance = student.fee_balance()
            tags = ["odd"] if shown % 2 else []
            self.tree.insert("", "end", tags=tags, values=(
                student.student_id, student.name, student.phone, student.course, room,
                money(student.total_fee), money(student.fee_paid), money(balance)))
            shown += 1

        if query:
            self.count_label.config(text=f"Showing {shown} of {len(students)}")
        else:
            self.count_label.config(text=f"{len(students)} student(s)")


class RoomsPage(Page):
    def build(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        scroll = ScrollableFrame(self, BG)
        scroll.grid(row=0, column=0, sticky="nsew")
        self.grid_area = scroll.inner
        self.grid_area.columnconfigure(0, weight=1, uniform="rooms")
        self.grid_area.columnconfigure(1, weight=1, uniform="rooms")

        side_outer, side = make_card(self, padding=(24, 22))
        side_outer.grid(row=0, column=1, sticky="ns", padx=(20, 0))
        text_label(side, "Add a room", F.h2).grid(row=0, column=0, sticky="w")
        text_label(side, "Room numbers must be unique.", F.small, MUTED,
                   wraplength=260, justify="left").grid(row=1, column=0, sticky="w", pady=(4, 18))
        side.columnconfigure(0, weight=1)
        self.room_entry = form_field(side, 2, 0, "Room number", ttk.Entry,
                                     style="Modern.TEntry", width=26)
        self.capacity_entry = form_field(side, 4, 0, "Capacity (beds)", ttk.Entry,
                                         style="Modern.TEntry", width=26)
        self.room_entry.bind("<Return>", lambda e: self.submit())
        self.capacity_entry.bind("<Return>", lambda e: self.submit())
        accent_button(side, "Add room", self.submit).grid(row=6, column=0, sticky="w")

    def focus_first(self):
        self.room_entry.focus_set()

    def submit(self):
        try:
            number = parse_positive_int(self.room_entry.get(), "Room number")
            capacity = parse_positive_int(self.capacity_entry.get(), "Capacity")
        except FormError as exc:
            self.app.notify(str(exc), "error")
            return
        if number in self.hostel.rooms:
            self.app.notify("A room with this number already exists.", "error")
            return
        self.hostel.add_room(number, capacity)
        self.room_entry.delete(0, "end")
        self.capacity_entry.delete(0, "end")
        self.room_entry.focus_set()
        self.app.commit("Room added successfully.")

    def refresh(self):
        for widget in self.grid_area.winfo_children():
            widget.destroy()

        rooms = sorted(self.hostel.rooms.values(), key=lambda r: r.room_number)
        if not rooms:
            text_label(self.grid_area, "No rooms yet. Add your first room on the right.",
                       F.body, MUTED).grid(row=0, column=0, sticky="w", padx=8, pady=8)
            return

        for index, room in enumerate(rooms):
            row, col = divmod(index, 2)
            outer, body = make_card(self.grid_area, padding=(22, 20))
            outer.grid(row=row, column=col, sticky="nsew", padx=8, pady=8)

            occupied = len(room.student_ids)
            free = room.available_beds()
            header = tk.Frame(body, bg=CARD)
            header.pack(fill="x")
            text_label(header, f"Room {room.room_number}", F.h2).pack(side="left")
            if free <= 0:
                pill_text, pill_bg, pill_fg = "FULL", DANGER_SOFT, DANGER
            elif occupied == 0:
                pill_text, pill_bg, pill_fg = "EMPTY", NEUTRAL_SOFT, MUTED
            else:
                pill_text, pill_bg, pill_fg = f"{free} FREE", SUCCESS_SOFT, SUCCESS
            tk.Label(header, text=pill_text, font=F.caption, bg=pill_bg, fg=pill_fg,
                     padx=10, pady=3).pack(side="right")

            text_label(body, f"Capacity {room.capacity} \u00b7 {occupied} occupied",
                       F.small, MUTED).pack(anchor="w", pady=(4, 10))
            occupancy_bar(body, room).pack(fill="x")

            if room.student_ids:
                lines = []
                for sid in room.student_ids:
                    student = self.hostel.students.get(sid)
                    name = student.name if student else "Unknown student"
                    lines.append(f"{sid} \u00b7 {name}")
                occupants = "\n".join(lines)
            else:
                occupants = "No one assigned yet"
            text_label(body, occupants, F.small, TEXT, wraplength=230,
                       justify="left").pack(anchor="w", pady=(12, 0))


class AddStudentPage(Page):
    def build(self):
        self.columnconfigure(0, weight=1)
        outer, body = make_card(self, padding=(30, 28))
        outer.grid(row=0, column=0, sticky="nw")

        text_label(body, "New student", F.h2).grid(row=0, column=0, sticky="w")
        text_label(body, "Each student needs a unique ID. The total fee is the amount billed "
                         "for the course.", F.small, MUTED, wraplength=520,
                   justify="left").grid(row=1, column=0, sticky="w", pady=(4, 22))

        form = tk.Frame(body, bg=CARD)
        form.grid(row=2, column=0, sticky="ew")
        form.columnconfigure(0, weight=1)
        form.columnconfigure(1, weight=1)
        self.id_entry = form_field(form, 0, 0, "Student ID", ttk.Entry, style="Modern.TEntry", width=24)
        self.name_entry = form_field(form, 0, 1, "Full name", ttk.Entry, style="Modern.TEntry", width=24)
        self.phone_entry = form_field(form, 2, 0, "Phone", ttk.Entry, style="Modern.TEntry", width=24)
        self.course_entry = form_field(form, 2, 1, "Course", ttk.Entry, style="Modern.TEntry", width=24)
        self.fee_entry = form_field(form, 4, 0, f"Total fee ({CURRENCY})", ttk.Entry,
                                    colspan=2, style="Modern.TEntry")
        for entry in (self.id_entry, self.name_entry, self.phone_entry,
                      self.course_entry, self.fee_entry):
            entry.bind("<Return>", lambda e: self.submit())

        buttons = tk.Frame(body, bg=CARD)
        buttons.grid(row=3, column=0, sticky="w", pady=(8, 0))
        accent_button(buttons, "Save student", self.submit).pack(side="left")
        ghost_button(buttons, "Clear form", self.clear).pack(side="left", padx=(10, 0))

    def focus_first(self):
        self.id_entry.focus_set()

    def clear(self):
        for entry in (self.id_entry, self.name_entry, self.phone_entry,
                      self.course_entry, self.fee_entry):
            entry.delete(0, "end")
        self.id_entry.focus_set()

    def submit(self):
        if not all(entry.get().strip() for entry in
                   (self.id_entry, self.name_entry, self.phone_entry, self.course_entry)):
            self.app.notify("Please fill in all student fields.", "error")
            return
        student_id = require_text(self.id_entry.get(), "Student ID")
        name = require_text(self.name_entry.get(), "Full name")
        phone = require_text(self.phone_entry.get(), "Phone")
        course = require_text(self.course_entry.get(), "Course")
        try:
            fee = parse_positive_int(self.fee_entry.get(), "Total fee")
        except FormError as exc:
            self.app.notify(str(exc), "error")
            return
        if not any(ch.isdigit() for ch in phone):
            self.app.notify("Phone number must contain digits.", "error")
            return
        if student_id in self.hostel.students:
            self.app.notify("A student with this ID already exists.", "error")
            return

        self.hostel.add_student(Student(student_id, name, phone, course, fee))
        self.clear()
        self.app.commit("Student added successfully.")


class AllotPage(Page):
    def build(self):
        self.student_map = {}
        self.room_map = {}
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        left_outer, left = make_card(self, padding=(26, 24))
        left_outer.grid(row=0, column=0, sticky="nsew", padx=(0, 20))
        left.columnconfigure(0, weight=1)
        text_label(left, "Allot a room", F.h2).grid(row=0, column=0, sticky="w")
        text_label(left, "Only students without a room and rooms with free beds appear here.",
                   F.small, MUTED, wraplength=340, justify="left").grid(row=1, column=0, sticky="w", pady=(4, 20))
        self.student_cb = form_field(left, 2, 0, "Student", ttk.Combobox, style="Modern.TCombobox",
                                     state="readonly", width=34)
        self.room_cb = form_field(left, 4, 0, "Room", ttk.Combobox, style="Modern.TCombobox",
                                  state="readonly", width=34)
        self.info = text_label(left, "", F.small, MUTED, wraplength=340, justify="left")
        self.info.grid(row=6, column=0, sticky="w", pady=(0, 18))
        accent_button(left, "Allot room", self.submit).grid(row=7, column=0, sticky="w")
        self.student_cb.bind("<<ComboboxSelected>>", lambda e: self.update_info())
        self.room_cb.bind("<<ComboboxSelected>>", lambda e: self.update_info())

        right_outer, self.tree = make_table(self, [
            ("sid", "Student ID", 100, "w"),
            ("name", "Name", 140, "w"),
            ("course", "Course", 110, "w"),
            ("room", "Room", 90, "center"),
        ])
        right_outer.grid(row=0, column=1, sticky="nsew")

    def focus_first(self):
        self.student_cb.focus_set()

    def refresh(self):
        students = self.hostel.students
        unallotted = [s for s in students.values() if s.room_number is None]
        self.student_map = {f"{s.student_id} \u00b7 {s.name}": s.student_id for s in unallotted}
        self.student_cb.configure(values=list(self.student_map))
        if self.student_cb.get() not in self.student_map:
            self.student_cb.set("")

        free_rooms = [r for r in sorted(self.hostel.rooms.values(), key=lambda r: r.room_number)
                      if r.has_space()]
        self.room_map = {f"Room {r.room_number} \u00b7 {r.available_beds()} bed(s) free": r.room_number
                         for r in free_rooms}
        self.room_cb.configure(values=list(self.room_map))
        if self.room_cb.get() not in self.room_map:
            self.room_cb.set("")
        self.update_info()

        self.tree.delete(*self.tree.get_children())
        allotted = [s for s in students.values() if s.room_number is not None]
        allotted.sort(key=lambda s: (s.room_number, s.student_id))
        for index, student in enumerate(allotted):
            self.tree.insert("", "end", tags=["odd"] if index % 2 else [], values=(
                student.student_id, student.name, student.course, f"Room {student.room_number}"))

    def update_info(self):
        messages = []
        sid = self.student_map.get(self.student_cb.get())
        room_number = self.room_map.get(self.room_cb.get())
        if not self.student_map:
            messages.append("Every student already has a room.")
        elif sid is not None:
            student = self.hostel.students[sid]
            messages.append(f"{student.name} \u00b7 {student.course}")
        if not self.room_map:
            messages.append("No rooms have free beds right now.")
        elif room_number is not None:
            room = self.hostel.rooms[room_number]
            messages.append(f"After allotment, Room {room_number} will have "
                            f"{room.available_beds() - 1} free bed(s).")
        self.info.config(text="\n".join(messages))

    def submit(self):
        sid = self.student_map.get(self.student_cb.get())
        if sid is None:
            self.app.notify("Please choose a student.", "error")
            return
        room_number = self.room_map.get(self.room_cb.get())
        if room_number is None:
            self.app.notify("Please choose a room with free beds.", "error")
            return

        student = self.hostel.students[sid]
        room = self.hostel.rooms[room_number]
        if student.room_number is not None:
            self.app.notify("Could not allot room. Check the student ID, room number, "
                            "whether the student already has a room, and whether the room is full.", "error")
            return
        if not room.has_space():
            self.app.notify("Could not allot room. Check the student ID, room number, "
                            "whether the student already has a room, and whether the room is full.", "error")
            return
        if not self.hostel.allot_room(sid, room_number):
            self.app.notify("Could not allot room. Check the student ID, room number, "
                            "whether the student already has a room, and whether the room is full.", "error")
            return
        self.app.commit("Room allotted successfully.")


class FeePage(Page):
    def build(self):
        self.student_map = {}
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        left_outer, left = make_card(self, padding=(26, 24))
        left_outer.grid(row=0, column=0, sticky="nsew", padx=(0, 20))
        left.columnconfigure(0, weight=1)
        text_label(left, "Record a payment", F.h2).grid(row=0, column=0, sticky="w")
        text_label(left, "A payment can't be more than the student's remaining balance.",
                   F.small, MUTED, wraplength=340, justify="left").grid(row=1, column=0, sticky="w", pady=(4, 20))
        self.student_cb = form_field(left, 2, 0, "Student", ttk.Combobox, style="Modern.TCombobox",
                                     state="readonly", width=34)
        self.amount_entry = form_field(left, 4, 0, f"Amount ({CURRENCY})", ttk.Entry,
                                       style="Modern.TEntry", width=36)
        self.amount_entry.bind("<Return>", lambda e: self.submit())
        self.student_cb.bind("<<ComboboxSelected>>", lambda e: self.update_summary())

        buttons = tk.Frame(left, bg=CARD)
        buttons.grid(row=6, column=0, sticky="w")
        accent_button(buttons, "Record payment", self.submit).pack(side="left")
        self.full_button = ghost_button(buttons, "Pay full balance", self.fill_full_balance)
        self.full_button.pack(side="left", padx=(10, 0))

        summary_outer, summary = make_card(self, padding=(26, 24))
        summary_outer.grid(row=0, column=1, sticky="nsew")
        summary.columnconfigure(0, weight=1)
        self.sum_name = text_label(summary, "Select a student", F.h2, MUTED)
        self.sum_name.grid(row=0, column=0, sticky="w")
        self.sum_meta = text_label(summary, "Their balance and room appear here.", F.small, MUTED)
        self.sum_meta.grid(row=1, column=0, sticky="w", pady=(2, 18))

        rows = tk.Frame(summary, bg=CARD)
        rows.grid(row=2, column=0, sticky="ew")
        rows.columnconfigure(1, weight=1)
        self.sum_vals = {}
        for index, (key, caption) in enumerate([("course", "Course"), ("room", "Room"),
                                                ("total", "Total fee"), ("paid", "Paid so far")]):
            text_label(rows, caption, F.small, MUTED).grid(row=index, column=0, sticky="w", pady=6)
            value = text_label(rows, "\u2014", F.body_bold, TEXT)
            value.grid(row=index, column=1, sticky="e", pady=6)
            self.sum_vals[key] = value

        tk.Frame(summary, bg=BORDER, height=1).grid(row=3, column=0, sticky="ew", pady=18)
        text_label(summary, "BALANCE DUE", F.caption, MUTED).grid(row=4, column=0, sticky="w")
        self.balance_label = text_label(summary, "\u2014", F.stat, MUTED)
        self.balance_label.grid(row=5, column=0, sticky="w", pady=(6, 0))

    def focus_first(self):
        self.student_cb.focus_set()

    def refresh(self):
        students = self.hostel.students
        self.student_map = {f"{s.student_id} \u00b7 {s.name}": s.student_id for s in students.values()}
        self.student_cb.configure(values=list(self.student_map))
        if self.student_cb.get() not in self.student_map:
            self.student_cb.set("")
        self.update_summary()

    def update_summary(self):
        sid = self.student_map.get(self.student_cb.get())
        if sid is None:
            self.sum_name.config(text="Select a student", fg=MUTED)
            self.sum_meta.config(text="Their balance and room appear here.")
            for value in self.sum_vals.values():
                value.config(text="\u2014")
            self.balance_label.config(text="\u2014", fg=MUTED)
            self.full_button.state(["disabled"])
            return

        student = self.hostel.students[sid]
        balance = student.fee_balance()
        self.sum_name.config(text=student.name, fg=TEXT)
        self.sum_meta.config(text=f"ID {student.student_id} \u00b7 {student.phone}")
        self.sum_vals["course"].config(text=student.course)
        self.sum_vals["room"].config(text="Not allotted" if student.room_number is None
                                     else f"Room {student.room_number}")
        self.sum_vals["total"].config(text=money(student.total_fee))
        self.sum_vals["paid"].config(text=money(student.fee_paid))
        if balance > 0:
            self.balance_label.config(text=money(balance), fg=DANGER)
            self.full_button.state(["!disabled"])
        else:
            self.balance_label.config(text="Fully paid", fg=SUCCESS)
            self.full_button.state(["disabled"])

    def fill_full_balance(self):
        sid = self.student_map.get(self.student_cb.get())
        if sid is None:
            return
        balance = self.hostel.students[sid].fee_balance()
        if balance > 0:
            self.amount_entry.delete(0, "end")
            self.amount_entry.insert(0, str(balance))

    def submit(self):
        sid = self.student_map.get(self.student_cb.get())
        if sid is None:
            self.app.notify("Please choose a student.", "error")
            return
        try:
            amount = parse_positive_int(self.amount_entry.get(), "Amount")
        except FormError as exc:
            self.app.notify(str(exc), "error")
            return

        student = self.hostel.students[sid]
        balance = student.fee_balance()
        if balance <= 0:
            self.app.notify("Invalid amount. It must be positive and not more than the fee balance.", "error")
            return
        if amount > balance:
            self.app.notify("Invalid amount. It must be positive and not more than the fee balance.", "error")
            return
        if not self.hostel.record_fee(sid, amount):
            self.app.notify("Invalid amount. It must be positive and not more than the fee balance.", "error")
            return

        self.amount_entry.delete(0, "end")
        self.app.commit(f"Fee recorded. New fee balance: {student.fee_balance()}")


class ComplaintsPage(Page):
    def build(self):
        self.student_map = {}
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        left_outer, left = make_card(self, padding=(26, 24))
        left_outer.grid(row=0, column=0, sticky="nsew", padx=(0, 20))
        left.columnconfigure(0, weight=1)
        text_label(left, "Log a complaint", F.h2).grid(row=0, column=0, sticky="w")
        text_label(left, "Complaints are saved against the student's record.",
                   F.small, MUTED, wraplength=340, justify="left").grid(row=1, column=0, sticky="w", pady=(4, 20))
        self.student_cb = form_field(left, 2, 0, "Student", ttk.Combobox, style="Modern.TCombobox",
                                     state="readonly", width=34)

        tk.Label(left, text="COMPLAINT", font=F.caption, fg=MUTED, bg=CARD,
                 anchor="w").grid(row=4, column=0, sticky="ew", pady=(0, 6))
        self.text = tk.Text(left, height=6, width=38, wrap="word", font=F.body, bg=CARD, fg=TEXT,
                            insertbackground=TEXT, relief="flat", bd=0, highlightthickness=1,
                            highlightbackground=BORDER, highlightcolor=ACCENT, padx=10, pady=8)
        self.text.grid(row=5, column=0, sticky="ew", pady=(0, 16))
        self.text.bind(f"<{MOD}-Return>", self._on_shortcut)

        accent_button(left, "Log complaint", self.submit).grid(row=6, column=0, sticky="w")
        text_label(left, f"Tip: press {MOD_LABEL}+Return to log it quickly.", F.small, MUTED).grid(
            row=7, column=0, sticky="w", pady=(12, 0))

        right_outer, self.tree = make_table(self, [
            ("sid", "Student ID", 100, "w"),
            ("name", "Name", 130, "w"),
            ("text", "Complaint", 240, "w"),
        ])
        right_outer.grid(row=0, column=1, sticky="nsew")

    def focus_first(self):
        self.student_cb.focus_set()

    def _on_shortcut(self, _event):
        self.submit()
        return "break"

    def refresh(self):
        students = list(self.hostel.students.values())
        self.student_map = {f"{s.student_id} \u00b7 {s.name}": s.student_id for s in students}
        self.student_cb.configure(values=list(self.student_map))
        if self.student_cb.get() not in self.student_map:
            self.student_cb.set("")

        self.tree.delete(*self.tree.get_children())
        index = 0
        for student in students:
            for complaint in student.complaints:
                self.tree.insert("", "end", tags=["odd"] if index % 2 else [],
                                 values=(student.student_id, student.name, complaint))
                index += 1

    def submit(self):
        sid = self.student_map.get(self.student_cb.get())
        if sid is None:
            self.app.notify("Please choose a student.", "error")
            return
        text = self.text.get("1.0", "end").strip()
        if not text:
            self.app.notify("Please enter a complaint.", "error")
            return

        student = self.hostel.students[sid]
        self.hostel.add_complaint(sid, text)
        self.text.delete("1.0", "end")
        self.app.commit("Complaint added successfully.")


# ---------- main window ----------

NAV_GROUPS = [
    ("OVERVIEW", [("dashboard", "Dashboard")]),
    ("MANAGE", [("students", "Students"), ("rooms", "Rooms")]),
    ("ACTIONS", [("add_student", "Add student"), ("allot", "Allot room"),
                 ("fee", "Record fee"), ("complaints", "Complaints")]),
]

PAGE_TITLES = {
    "dashboard": "Dashboard",
    "students": "Students",
    "rooms": "Rooms",
    "add_student": "Add student",
    "allot": "Allot room",
    "fee": "Record fee",
    "complaints": "Complaints",
}

PAGE_SUBTITLES = {
    "students": "Everyone currently registered in the hostel.",
    "rooms": "Capacity and occupancy for every room.",
    "add_student": "Register a new student and their total fee.",
    "allot": "Assign a student to a room that has free beds.",
    "fee": "Log a payment against a student's balance.",
    "complaints": "Log and review student complaints.",
}

PAGE_CLASSES = {
    "dashboard": DashboardPage,
    "students": StudentsPage,
    "rooms": RoomsPage,
    "add_student": AddStudentPage,
    "allot": AllotPage,
    "fee": FeePage,
    "complaints": ComplaintsPage,
}


class HostelApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Hostel Management System")
        self.root.configure(bg=BG)

        width, height = 1200, 760
        root.minsize(1040, 700)
        root.update_idletasks()
        x = max(0, (root.winfo_screenwidth() - width) // 2)
        y = max(0, (root.winfo_screenheight() - height) // 3)
        root.geometry(f"{width}x{height}+{x}+{y}")

        build_fonts(root)
        self.apply_styles()

        try:
            self.hostel, warning = load_hostel()
        except OSError as exc:
            messagebox.showerror("Hostel Management System",
                                 f"The data file could not be opened:\n{exc}")
            root.destroy()
            raise SystemExit(1)

        self.current = None
        self.nav_labels = {}
        self._toast_job = None

        self._build_layout()
        self.show_page("dashboard")
        if warning:
            self.notify(warning, "error")

        for number, key in enumerate(self._page_order(), start=1):
            self.root.bind(f"<{MOD}-Key-{number}>", lambda e, k=key: self.show_page(k))

    # ----- styling -----

    def apply_styles(self):
        root = self.root
        root.option_add("*TCombobox*Listbox.font", str(F.body))
        root.option_add("*TCombobox*Listbox.background", CARD)
        root.option_add("*TCombobox*Listbox.foreground", TEXT)
        root.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
        root.option_add("*TCombobox*Listbox.selectForeground", "#FFFFFF")

        style = ttk.Style(root)
        style.theme_use("clam")  # the only built-in theme that respects custom colours on macOS

        style.configure("Modern.TEntry", fieldbackground=CARD, foreground=TEXT, insertcolor=TEXT,
                        bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER,
                        padding=(10, 8), font=F.body)
        style.map("Modern.TEntry", bordercolor=[("focus", ACCENT)],
                  lightcolor=[("focus", ACCENT)], darkcolor=[("focus", ACCENT)])

        style.configure("Modern.TCombobox", fieldbackground=CARD, background=CARD, foreground=TEXT,
                        arrowcolor=MUTED, insertcolor=TEXT, selectbackground=CARD,
                        selectforeground=TEXT, bordercolor=BORDER, lightcolor=BORDER,
                        darkcolor=BORDER, padding=(10, 8), font=F.body)
        style.map("Modern.TCombobox",
                  fieldbackground=[("readonly", CARD), ("disabled", BG)],
                  selectbackground=[("readonly", CARD)],
                  selectforeground=[("readonly", TEXT)],
                  bordercolor=[("focus", ACCENT)], lightcolor=[("focus", ACCENT)],
                  darkcolor=[("focus", ACCENT)], arrowcolor=[("active", ACCENT)])

        style.configure("Accent.TButton", background=ACCENT, foreground="#FFFFFF",
                        bordercolor=ACCENT, lightcolor=ACCENT, darkcolor=ACCENT,
                        focuscolor=ACCENT, focusthickness=0, borderwidth=0, relief="flat",
                        padding=(20, 10), font=F.button)
        style.map("Accent.TButton",
                  background=[("pressed", ACCENT_HOVER), ("active", ACCENT_HOVER),
                              ("disabled", "#A5B4FC")],
                  foreground=[("disabled", "#FFFFFF")])

        style.configure("Ghost.TButton", background=ACCENT_SOFT, foreground=ACCENT,
                        bordercolor=ACCENT_SOFT, lightcolor=ACCENT_SOFT, darkcolor=ACCENT_SOFT,
                        focuscolor=ACCENT_SOFT, focusthickness=0, borderwidth=0, relief="flat",
                        padding=(20, 10), font=F.button)
        style.map("Ghost.TButton",
                  background=[("pressed", "#C7D2FE"), ("active", "#E0E7FF"),
                              ("disabled", BG)],
                  foreground=[("disabled", MUTED)])

        style.configure("Modern.Treeview", background=CARD, fieldbackground=CARD, foreground=TEXT,
                        rowheight=36, bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER,
                        borderwidth=0, font=F.body)
        style.map("Modern.Treeview",
                  background=[("selected", ACCENT_SOFT)],
                  foreground=[("selected", TEXT)])
        style.configure("Modern.Treeview.Heading", background=ROW_ALT, foreground=MUTED,
                        relief="flat", borderwidth=0, padding=(10, 9), font=F.caption)
        style.map("Modern.Treeview.Heading", background=[("active", BORDER)])

        style.configure("Modern.Vertical.TScrollbar", background=NEUTRAL_SOFT, troughcolor=BG,
                        bordercolor=BG, lightcolor=NEUTRAL_SOFT, darkcolor=NEUTRAL_SOFT,
                        arrowcolor=MUTED, gripcount=0, relief="flat", width=12)
        style.map("Modern.Vertical.TScrollbar", background=[("active", "#CBD5E1")])

    # ----- layout -----

    def _page_order(self):
        return [key for _, items in NAV_GROUPS for key, _ in items]

    def _build_layout(self):
        root = self.root
        root.columnconfigure(1, weight=1)
        root.rowconfigure(0, weight=1)

        sidebar = tk.Frame(root, bg=SIDEBAR, width=230)
        sidebar.grid(row=0, column=0, sticky="nsw")
        sidebar.grid_propagate(False)

        brand = tk.Frame(sidebar, bg=SIDEBAR)
        brand.pack(fill="x", padx=22, pady=(28, 22))
        tk.Label(brand, text="Hostel", font=F.title, fg="#FFFFFF", bg=SIDEBAR,
                 anchor="w").pack(anchor="w")
        tk.Label(brand, text="Management System", font=F.small, fg=SIDEBAR_MUTED,
                 bg=SIDEBAR, anchor="w").pack(anchor="w")

        for group_title, items in NAV_GROUPS:
            tk.Label(sidebar, text=group_title, font=F.caption, fg=SIDEBAR_MUTED, bg=SIDEBAR,
                     anchor="w").pack(fill="x", padx=24, pady=(16, 6))
            for key, text in items:
                self._add_nav_item(sidebar, key, text)

        footer = tk.Label(sidebar, text=f"Data file: {os.path.basename(DATA_FILE)}",
                          font=F.small, fg=SIDEBAR_MUTED, bg=SIDEBAR, anchor="w", wraplength=190,
                          justify="left")
        footer.pack(side="bottom", fill="x", padx=24, pady=20)

        content = tk.Frame(root, bg=BG)
        content.grid(row=0, column=1, sticky="nsew")
        content.columnconfigure(0, weight=1)
        content.rowconfigure(1, weight=1)

        header = tk.Frame(content, bg=BG)
        header.grid(row=0, column=0, sticky="ew", padx=32, pady=(26, 16))
        self.title_label = tk.Label(header, text="", font=F.title, fg=TEXT, bg=BG, anchor="w")
        self.title_label.pack(anchor="w")
        self.subtitle_label = tk.Label(header, text="", font=F.subtitle, fg=MUTED, bg=BG, anchor="w")
        self.subtitle_label.pack(anchor="w", pady=(2, 0))

        host = tk.Frame(content, bg=BG)
        host.grid(row=1, column=0, sticky="nsew", padx=32)
        host.rowconfigure(0, weight=1)
        host.columnconfigure(0, weight=1)

        self.pages = {}
        for key in self._page_order():
            page = PAGE_CLASSES[key](host, self)
            page.grid(row=0, column=0, sticky="nsew")
            self.pages[key] = page

        self.toast = tk.Label(content, text="All changes are saved automatically.", font=F.small,
                              fg=MUTED, bg=NEUTRAL_SOFT, anchor="w", padx=16, pady=10)
        self.toast.grid(row=2, column=0, sticky="ew", padx=32, pady=(16, 24))

    def _add_nav_item(self, parent, key, text):
        label = tk.Label(parent, text=text, font=F.nav, fg=SIDEBAR_TEXT, bg=SIDEBAR,
                         anchor="w", padx=18, pady=9, cursor="hand2")
        label.pack(fill="x", padx=12, pady=2)
        label.bind("<Button-1>", lambda e, k=key: self.show_page(k))
        label.bind("<Enter>", lambda e, k=key: self._nav_hover(k, True))
        label.bind("<Leave>", lambda e, k=key: self._nav_hover(k, False))
        self.nav_labels[key] = label

    def _nav_hover(self, key, entering):
        if key != self.current:
            self.nav_labels[key].config(bg=SIDEBAR_HOVER if entering else SIDEBAR)

    def _paint_nav(self):
        for key, label in self.nav_labels.items():
            if key == self.current:
                label.config(bg=ACCENT, fg="#FFFFFF")
            else:
                label.config(bg=SIDEBAR, fg=SIDEBAR_TEXT)

    # ----- navigation & feedback -----

    def show_page(self, key):
        page = self.pages[key]
        page.refresh()
        page.tkraise()
        self.current = key
        self._paint_nav()

        self.title_label.config(text=PAGE_TITLES[key])
        if key == "dashboard":
            self.subtitle_label.config(text=f"{datetime.now():%A, %d %B %Y}")
        else:
            self.subtitle_label.config(text=PAGE_SUBTITLES.get(key, ""))
        page.focus_first()

    def refresh_pages(self):
        for page in self.pages.values():
            page.refresh()

    def notify(self, message, kind="info"):
        colours = {
            "success": (SUCCESS_SOFT, SUCCESS),
            "error": (DANGER_SOFT, DANGER),
            "info": (ACCENT_SOFT, ACCENT),
        }
        background, foreground = colours.get(kind, colours["info"])
        self.toast.config(text=message, bg=background, fg=foreground)
        if self._toast_job is not None:
            self.root.after_cancel(self._toast_job)
        self._toast_job = self.root.after(5000, self._reset_toast)

    def _reset_toast(self):
        self._toast_job = None
        self.toast.config(text="All changes are saved automatically.", bg=NEUTRAL_SOFT, fg=MUTED)

    def commit(self, message):
        """Save the data, refresh every screen and show a success (or failure) message."""
        self.refresh_pages()
        try:
            save_hostel(self.hostel)
        except OSError as exc:
            self.notify(f"Change made, but saving failed: {exc}", "error")
            return False
        self.notify(message, "success")
        return True


def main():
    root = tk.Tk()
    HostelApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
