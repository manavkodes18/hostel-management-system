import sqlite3


class Person:
    def __init__(self, name, phone):
        self.name = name
        self.phone = phone

    def __str__(self):
        return f"Name: {self.name}, Phone: {self.phone}"


class Student(Person):
    def __init__(self, student_id, name, phone, course, total_fee):
        super().__init__(name, phone)
        self.student_id = student_id
        self.course = course
        self.total_fee = total_fee
        self.room_number = None
        self.fee_paid = 0
        self.complaints = []

    def fee_balance(self):
        return self.total_fee - self.fee_paid

    def add_complaint(self, complaint):
        self.complaints.append(complaint)

    def __str__(self):
        return (
            f"Student ID: {self.student_id}, Name: {self.name}, "
            f"Course: {self.course}, Room number: {self.room_number}, "
            f"Fee balance: {self.fee_balance()}"
        )

    def to_dict(self):
        return {
            "student_id": self.student_id,
            "name": self.name,
            "phone": self.phone,
            "course": self.course,
            "total_fee": self.total_fee,
            "room_number": self.room_number,
            "fee_paid": self.fee_paid,
            "complaints": list(self.complaints),
        }

    @classmethod
    def from_dict(cls, data):
        student = cls(
            student_id=data["student_id"],
            name=data["name"],
            phone=data["phone"],
            course=data["course"],
            total_fee=data["total_fee"],
        )
        student.room_number = data["room_number"]
        student.fee_paid = data["fee_paid"]
        student.complaints = list(data["complaints"])
        return student


class Room:
    def __init__(self, room_number, capacity):
        self.room_number = room_number
        self.capacity = capacity
        self.student_ids = []

    def has_space(self):
        return len(self.student_ids) < self.capacity

    def add_student(self, student_id):
        if self.has_space() and student_id not in self.student_ids:
            self.student_ids.append(student_id)
            return True
        else:
            return False

    def remove_student(self, student_id):
        if student_id in self.student_ids:
            self.student_ids.remove(student_id)
            return True
        else:
            return False

    def available_beds(self):
        return self.capacity - len(self.student_ids)

    def __str__(self):
        return (
            f"Room Number: {self.room_number}, Capacity: {self.capacity}, "
            f"Occupied Beds: {len(self.student_ids)}, "
            f"Available Beds: {self.available_beds()}"
        )

    def to_dict(self):
        return {
            "room_number": self.room_number,
            "capacity": self.capacity,
            "student_ids": list(self.student_ids),
        }

    @classmethod
    def from_dict(cls, data):
        room = cls(
            room_number=data["room_number"],
            capacity=data["capacity"],
        )
        room.student_ids = list(data["student_ids"])
        return room


class Hostel:
    def __init__(self):
        self.students = {}
        self.rooms = {}

    def add_room(self, room_number, capacity):
        if room_number in self.rooms:
            return False
        else:
            self.rooms[room_number] = Room(room_number, capacity)
            return True

    def add_student(self, student):
        if student.student_id in self.students:
            return False
        else:
            self.students[student.student_id] = student
            return True

    def allot_room(self, student_id, room_number):
        if student_id not in self.students or room_number not in self.rooms:
            return False

        student = self.students[student_id]
        room = self.rooms[room_number]

        if student.room_number is not None:
            return False

        if room.add_student(student_id):
            student.room_number = room_number
            return True

        return False

    def record_fee(self, student_id, amount):
        if student_id not in self.students:
            return False

        student = self.students[student_id]

        if amount <= 0 or amount > student.fee_balance():
            return False
        else:
            student.fee_paid += amount
            return True

    def add_complaint(self, student_id, complaint):
        if student_id in self.students:
            student = self.students[student_id]
            student.add_complaint(complaint)
            return True
        else:
            return False

    def save_to_file(self, filename="hostel.db"):
        """Save all students, rooms and complaints to a SQLite database."""
        connection = sqlite3.connect(filename)
        try:
            cursor = connection.cursor()
            cursor.executescript("""
                CREATE TABLE IF NOT EXISTS students (
                    student_id TEXT PRIMARY KEY,
                    name TEXT,
                    phone TEXT,
                    course TEXT,
                    total_fee INTEGER,
                    room_number INTEGER,
                    fee_paid INTEGER
                );
                CREATE TABLE IF NOT EXISTS rooms (
                    room_number INTEGER PRIMARY KEY,
                    capacity INTEGER
                );
                CREATE TABLE IF NOT EXISTS room_students (
                    room_number INTEGER,
                    student_id TEXT
                );
                CREATE TABLE IF NOT EXISTS complaints (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id TEXT,
                    complaint TEXT
                );
            """)
            cursor.execute("DELETE FROM complaints")
            cursor.execute("DELETE FROM room_students")
            cursor.execute("DELETE FROM students")
            cursor.execute("DELETE FROM rooms")
            for student in self.students.values():
                cursor.execute(
                    "INSERT INTO students VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (student.student_id, student.name, student.phone,
                     student.course, student.total_fee, student.room_number,
                     student.fee_paid),
                )
                for complaint in student.complaints:
                    cursor.execute(
                        "INSERT INTO complaints (student_id, complaint) VALUES (?, ?)",
                        (student.student_id, complaint),
                    )
            for room in self.rooms.values():
                cursor.execute(
                    "INSERT INTO rooms VALUES (?, ?)",
                    (room.room_number, room.capacity),
                )
                for student_id in room.student_ids:
                    cursor.execute(
                        "INSERT INTO room_students VALUES (?, ?)",
                        (room.room_number, student_id),
                    )
            connection.commit()
        finally:
            connection.close()
        return True

    def load_from_file(self, filename="hostel.db"):
        """Load students, rooms and complaints from a SQLite database."""
        try:
            connection = sqlite3.connect(f"file:{filename}?mode=ro", uri=True)
            try:
                cursor = connection.cursor()
                student_rows = cursor.execute(
                    "SELECT student_id, name, phone, course, total_fee, "
                    "room_number, fee_paid FROM students"
                ).fetchall()
                complaint_rows = cursor.execute(
                    "SELECT student_id, complaint FROM complaints ORDER BY id"
                ).fetchall()
                room_rows = cursor.execute(
                    "SELECT room_number, capacity FROM rooms"
                ).fetchall()
                room_student_rows = cursor.execute(
                    "SELECT room_number, student_id FROM room_students"
                ).fetchall()
            finally:
                connection.close()
        except sqlite3.Error:
            return False

        self.students = {}
        self.rooms = {}

        for row in student_rows:
            student = Student(row[0], row[1], row[2], row[3], row[4])
            student.room_number = row[5]
            student.fee_paid = row[6]
            self.students[student.student_id] = student

        for student_id, complaint in complaint_rows:
            if student_id in self.students:
                self.students[student_id].complaints.append(complaint)

        for room_number, capacity in room_rows:
            room = Room(room_number, capacity)
            self.rooms[room.room_number] = room

        for room_number, student_id in room_student_rows:
            if room_number in self.rooms:
                self.rooms[room_number].student_ids.append(student_id)

        return True
