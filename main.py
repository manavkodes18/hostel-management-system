from logic import Hostel, Student

DATA_FILE = "hostel_data.json"


def input_int(prompt):
    while True:
        try:
            return int(input(prompt))
        except ValueError:
            print("Please enter a valid number.")


def add_student_menu(hostel):
    student_id = input("Enter student ID: ").strip()
    name = input("Enter name: ").strip()
    phone = input("Enter phone: ").strip()
    course = input("Enter course: ").strip()
    total_fee = input_int("Enter total fee: ")

    student = Student(student_id, name, phone, course, total_fee)
    if hostel.add_student(student):
        print("Student added successfully.")
        return True
    else:
        print("A student with this ID already exists.")
        return False


def add_room_menu(hostel):
    room_number = input_int("Enter room number: ")
    capacity = input_int("Enter room capacity: ")

    if hostel.add_room(room_number, capacity):
        print("Room added successfully.")
        return True
    else:
        print("A room with this number already exists.")
        return False


def allot_room_menu(hostel):
    student_id = input("Enter student ID: ").strip()
    room_number = input_int("Enter room number: ")

    if hostel.allot_room(student_id, room_number):
        print("Room allotted successfully.")
        return True
    else:
        print("Could not allot room. Check the student ID, room number, "
              "whether the student already has a room, and whether the room is full.")
        return False


def record_fee_menu(hostel):
    student_id = input("Enter student ID: ").strip()

    if student_id not in hostel.students:
        print("Student not found.")
        return False

    student = hostel.students[student_id]
    print(f"Current fee balance: {student.fee_balance()}")
    amount = input_int("Enter fee amount: ")

    if hostel.record_fee(student_id, amount):
        print(f"Fee recorded. New fee balance: {student.fee_balance()}")
        return True
    else:
        print("Invalid amount. It must be positive and not more than the fee balance.")
        return False


def add_complaint_menu(hostel):
    student_id = input("Enter student ID: ").strip()
    complaint = input("Enter complaint: ").strip()

    if hostel.add_complaint(student_id, complaint):
        print("Complaint added successfully.")
        return True
    else:
        print("Student not found.")
        return False


def view_students(hostel):
    if not hostel.students:
        print("No students found.")
        return

    for student in hostel.students.values():
        print(student)
        if student.complaints:
            print("  Complaints:", ", ".join(student.complaints))


def view_rooms(hostel):
    if not hostel.rooms:
        print("No rooms found.")
        return

    for room in hostel.rooms.values():
        print(room)
        if room.student_ids:
            print("  Students:", ", ".join(room.student_ids))


def create_default_rooms(hostel):
    hostel.add_room(101, 2)
    hostel.add_room(102, 2)
    hostel.add_room(103, 2)
    hostel.add_room(104, 3)
    hostel.add_room(105, 3)


def main():
    hostel = Hostel()

    if hostel.load_from_file(DATA_FILE):
        print("Saved hostel data loaded.")
    else:
        print("No saved data found. Creating default rooms.")
        create_default_rooms(hostel)
        hostel.save_to_file(DATA_FILE)

    while True:
        print("\n===== Hostel Management System =====")
        print("1. Add Student")
        print("2. Add Room")
        print("3. Allot Room")
        print("4. Record Fee")
        print("5. Add Complaint")
        print("6. View Students")
        print("7. View Rooms")
        print("0. Exit")

        choice = input("Enter your choice: ").strip()

        changed = False
        if choice == "1":
            changed = add_student_menu(hostel)
        elif choice == "2":
            changed = add_room_menu(hostel)
        elif choice == "3":
            changed = allot_room_menu(hostel)
        elif choice == "4":
            changed = record_fee_menu(hostel)
        elif choice == "5":
            changed = add_complaint_menu(hostel)
        elif choice == "6":
            view_students(hostel)
        elif choice == "7":
            view_rooms(hostel)
        elif choice == "0":
            hostel.save_to_file(DATA_FILE)
            print("Data saved. Goodbye!")
            break
        else:
            print("Invalid choice. Please try again.")

        if changed:
            hostel.save_to_file(DATA_FILE)


if __name__ == "__main__":
    main()
