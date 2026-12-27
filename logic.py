import json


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

    def save_to_file(self, filename="hostel_data.json"):
        data = {
            "students": [student.to_dict() for student in self.students.values()],
            "rooms": [room.to_dict() for room in self.rooms.values()],
        }
        with open(filename, "w") as file:
            json.dump(data, file, indent=4)
        return True

    def load_from_file(self, filename="hostel_data.json"):
        try:
            with open(filename, "r") as file:
                data = json.load(file)
        except (FileNotFoundError, json.JSONDecodeError):
            return False

        self.students = {}
        self.rooms = {}

        for student_data in data["students"]:
            student = Student.from_dict(student_data)
            self.students[student.student_id] = student

        for room_data in data["rooms"]:
            room = Room.from_dict(room_data)
            self.rooms[room.room_number] = room

        return True
