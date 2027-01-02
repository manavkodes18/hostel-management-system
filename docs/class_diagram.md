# Hostel Management System — Class Diagram

**Student:** Manav Kumar  
**Student ID:** 26UCES0302

```mermaid
classDiagram
    class Person {
        +str name
        +str phone
        +__str__() str
    }

    class Student {
        +str student_id
        +str course
        +str room_number
        +float total_fee
        +float fee_paid
        +list complaints
        +fee_balance() float
        +add_complaint(complaint) None
        +__str__() str
        +to_dict() dict
        +from_dict(data)$ Student
    }

    class Room {
        +str room_number
        +int capacity
        +list student_ids
        +has_space() bool
        +add_student(student_id) bool
        +remove_student(student_id) bool
        +available_beds() int
        +__str__() str
        +to_dict() dict
        +from_dict(data)$ Room
    }

    class Hostel {
        +dict students
        +dict rooms
        +add_room(room_number, capacity) bool
        +add_student(student) bool
        +allot_room(student_id, room_number) bool
        +record_fee(student_id, amount) bool
        +add_complaint(student_id, complaint) bool
        +save_to_file(filename) bool
        +load_from_file(filename) bool
    }

    Student --|> Person : inherits
    Hostel "1" *-- "0..*" Student : contains
    Hostel "1" *-- "0..*" Room : contains
```

## Relationships and Notes

- **Inheritance:** `Student` inherits from `Person` (`Student --|> Person`). `Student.__init__` calls `super().__init__(name, phone)`, so every student has a `name` and `phone`, and overrides `__str__` with a student-specific representation.
- **Composition — Hostel and Student:** One `Hostel` contains zero or more `Student` objects (`Hostel "1" *-- "0..*" Student`), stored in the `students` dictionary keyed by `student_id`.
- **Composition — Hostel and Room:** One `Hostel` contains zero or more `Room` objects (`Hostel "1" *-- "0..*" Room`), stored in the `rooms` dictionary keyed by `room_number`.
- **Student–Room link:** A student is linked to a room by value, not by object reference: `Student.room_number` holds the allotted room's number (or `None` if unallotted), and `Room.student_ids` holds the IDs of students in that room. `Hostel.allot_room(student_id, room_number)` keeps both sides consistent.
- **Persistence:** `Student.to_dict()` / `Student.from_dict(data)` and `Room.to_dict()` / `Room.from_dict(data)` convert objects to and from plain dictionaries. `Hostel.save_to_file()` writes all students, rooms and complaints to the SQLite database `hostel.db` (tables `students`, `rooms`, `room_students`, `complaints`), and `Hostel.load_from_file()` rebuilds them from it. `from_dict` is a class method (marked `$` in the diagram).
- **Defaults:** A new `Student` starts with `room_number = None`, `fee_paid = 0`, and an empty `complaints` list; a new `Room` starts with an empty `student_ids` list.
