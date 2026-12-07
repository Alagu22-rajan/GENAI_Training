students = []


# Function to calculate grade
def get_grade(mark):
    if mark >= 90:
        return "A"
    elif mark >= 80:
        return "B"
    elif mark >= 70:
        return "C"
    elif mark >= 60:
        return "D"
    else:
        return "E"


# Function to add a student
def add_student():
    name = input("Enter student name: ").strip()

    if name == "":
        print("Name cannot be empty.")
        return

    try:
        mark = int(input("Enter student mark: "))

        if mark < 0 or mark > 100:
            print("Mark must be between 0 and 100.")
            return

        grade = get_grade(mark)

        student = {
            "name": name,
            "mark": mark,
            "grade": grade
        }

        students.append(student)

        print("Student added successfully!")

    except ValueError:
        print("Invalid input. Please enter a whole number.")


# Function to display results
def show_results():
    if not students:
        print("No students added yet.")
        return

    print(f"{'Name':<20}{'Mark':>8}{'Grade':>8}")
    print("-" * 36)

    for student in students:
        print(
            f"{student['name']:<20}"
            f"{student['mark']:>8}"
            f"{student['grade']:>8}"
        )

    marks = []

    for student in students:
        marks.append(student["mark"])

    average = sum(marks) / len(marks)
    highest = max(marks)
    lowest = min(marks)

    print("-" * 36)
    print(f"Average: {average:.1f}")
    print(f"Highest: {highest}")
    print(f"Lowest: {lowest}")


# Main menu
while True:
    print("\n===== STUDENT GRADE MANAGER =====")
    print("1. Add Student")
    print("2. Show Results")
    print("3. Quit")

    choice = input("Enter your choice: ").strip()

    if choice == "1":
        add_student()

    elif choice == "2":
        show_results()

    elif choice == "3":
        print("Thank you! Goodbye.")
        break

    else:
        print("Invalid choice. Please select 1, 2 or 3.")