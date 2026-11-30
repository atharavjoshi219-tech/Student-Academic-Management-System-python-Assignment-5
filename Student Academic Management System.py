from abc import ABC, abstractmethod
import csv
from datetime import date
from pathlib import Path


class Subject:
    def __init__(self, code, title):
        self.code = code.strip()
        self.title = title.strip()


class Examination:
    def __init__(self):
        self.marks = {}

    def set_marks(self, subject, mark):
        subject = subject.strip()
        if not subject:
            raise ValueError("Subject name is required.")
        mark = float(mark)
        if not 0 <= mark <= 100:
            raise ValueError("Marks must be between 0 and 100.")
        self.marks[subject] = mark

    def average(self):
        return sum(self.marks.values()) / len(self.marks) if self.marks else 0.0

    def grade(self):
        a = self.average()
        if a >= 90:
            return "A"
        if a >= 80:
            return "B"
        if a >= 70:
            return "C"
        if a >= 60:
            return "D"
        if a >= 50:
            return "E"
        return "F"


class Attendance:
    def __init__(self):
        self.entries = {}  # date string (YYYY-MM-DD) -> Present / Absent

    def mark(self, day, status):
        day = day.strip()
        date.fromisoformat(day)  # validates ISO date YYYY-MM-DD
        status = status.strip().title()
        if status not in ("Present", "Absent"):
            raise ValueError("Status must be Present or Absent.")
        self.entries[day] = status

    def percentage(self):
        if not self.entries:
            return 0.0
        present = sum(s == "Present" for s in self.entries.values())
        return 100 * present / len(self.entries)

    def summary(self):
        p = sum(s == "Present" for s in self.entries.values())
        return p, len(self.entries) - p, self.percentage()


class Student:
    def __init__(self, roll_no, name, department):
        roll_no = str(roll_no).strip()
        name = name.strip()
        department = department.strip()
        if not roll_no or not name or not department:
            raise ValueError("All student fields are required.")
        self.roll_no = roll_no
        self.name = name
        self.department = department
        self.examination = Examination()
        self.attendance = Attendance()

    def update_details(self, name=None, department=None):
        if name and name.strip():
            self.name = name.strip()
        if department and department.strip():
            self.department = department.strip()

    def display(self):
        return f"{self.roll_no} | {self.name} | {self.department}"


class Reportable(ABC):
    @abstractmethod
    def display_report(self):
        pass


class StudentReport(Reportable):
    def __init__(self, student):
        self.student = student

    def display_report(self):
        s = self.student
        present, absent, pct = s.attendance.summary()
        lines = [
            "STUDENT ACADEMIC REPORT",
            f"Roll: {s.roll_no}",
            f"Name: {s.name}",
            f"Department: {s.department}",
            "Marks:",
        ]
        if s.examination.marks:
            lines.extend(
                f"  {sub}: {mark:.1f}" for sub, mark in s.examination.marks.items()
            )
        else:
            lines.append("  No marks recorded")
        lines += [
            f"Average: {s.examination.average():.2f}",
            f"Grade: {s.examination.grade()}",
            f"Attendance: {present} present, {absent} absent ({pct:.1f}%)",
        ]
        return "\n".join(lines)


class AcademicSystem:
    def __init__(self, folder="data"):
        self.students = {}
        self.folder = Path(folder)
        self.folder.mkdir(exist_ok=True)
        self.students_path = self.folder / "students.csv"
        self.marks_path = self.folder / "marks.csv"
        self.attendance_path = self.folder / "attendance.csv"

    def add_student(self, student):
        if student.roll_no in self.students:
            raise ValueError("Roll number already exists.")
        self.students[student.roll_no] = student

    def search_student(self, roll):
        return self.students.get(str(roll).strip())

    def update_student(self, roll, name=None, department=None):
        s = self.search_student(roll)
        if not s:
            raise KeyError("Student record not found.")
        s.update_details(name, department)

    def delete_student(self, roll):
        if self.students.pop(str(roll).strip(), None) is None:
            raise KeyError("Student record not found.")

    def report(self, roll):
        s = self.search_student(roll)
        if not s:
            raise KeyError("Student record not found.")
        return StudentReport(s).display_report()

    def save(self):
        with self.students_path.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["roll_no", "name", "department"])
            for s in self.students.values():
                w.writerow([s.roll_no, s.name, s.department])

        with self.marks_path.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["roll_no", "subject", "mark"])
            for s in self.students.values():
                for subject, mark in s.examination.marks.items():
                    w.writerow([s.roll_no, subject, mark])

        with self.attendance_path.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["roll_no", "date", "status"])
            for s in self.students.values():
                for day, status in s.attendance.entries.items():
                    w.writerow([s.roll_no, day, status])

    def load(self):
        if self.students_path.exists():
            with self.students_path.open("r", newline="", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    try:
                        student = Student(
                            row["roll_no"], row["name"], row["department"]
                        )
                        self.add_student(student)
                    except (KeyError, ValueError):
                        continue

        if self.marks_path.exists():
            with self.marks_path.open("r", newline="", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    try:
                        s = self.search_student(row["roll_no"])
                        if s:
                            s.examination.set_marks(row["subject"], row["mark"])
                    except (KeyError, ValueError):
                        continue

        if self.attendance_path.exists():
            with self.attendance_path.open("r", newline="", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    try:
                        s = self.search_student(row["roll_no"])
                        if s:
                            s.attendance.mark(row["date"], row["status"])
                    except (KeyError, ValueError):
                        continue


def main():
    system = AcademicSystem()
    system.load()

    while True:
        print("\n1 Add  2 Search  3 Update  4 Delete")
        print("5 Marks  6 Attendance  7 Report  8 Exit")
        choice = input("Choice: ").strip()

        try:
            if choice == "1":
                s = Student(
                    input("Roll: "), input("Name: "), input("Department: ")
                )
                system.add_student(s)
                system.save()
                print("Added.")

            elif choice == "2":
                s = system.search_student(input("Roll: "))
                print(s.display() if s else "Record not found.")

            elif choice == "3":
                roll = input("Roll: ")
                system.update_student(
                    roll,
                    input("New name (leave blank to keep): "),
                    input("New department (leave blank to keep): "),
                )
                system.save()
                print("Updated.")

            elif choice == "4":
                roll = input("Roll: ")
                confirm = input("Confirm delete? (y/n): ").strip().lower()
                if confirm == "y":
                    system.delete_student(roll)
                    system.save()
                    print("Deleted.")
                else:
                    print("Delete cancelled.")

            elif choice == "5":
                s = system.search_student(input("Roll: "))
                if not s:
                    raise KeyError("Record not found.")
                s.examination.set_marks(input("Subject: "), input("Marks: "))
                system.save()
                print("Marks saved.")

            elif choice == "6":
                s = system.search_student(input("Roll: "))
                if not s:
                    raise KeyError("Record not found.")
                s.attendance.mark(
                    input("Date (YYYY-MM-DD): "), input("Present/Absent: ")
                )
                system.save()
                print("Attendance saved.")

            elif choice == "7":
                print(system.report(input("Roll: ")))

            elif choice == "8":
                system.save()
                print("Saved. Bye.")
                break

            else:
                print("Invalid menu choice.")

        except (ValueError, KeyError) as err:
            print("Input or record error:", err)
        except OSError as err:
            print("File operation error:", err)


if __name__ == "__main__":
    main()