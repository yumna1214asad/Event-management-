"""
Student Management Module
Manages university student records in data/students.json, prevents duplicate
Student IDs and University Registration Numbers, and sorts via Bubble Sort.
"""

from datetime import datetime
from dsa.bubble_sort import bubble_sort_students
from utils.storage import load_json, save_json


class StudentManager:
    """Handles student CRUD, validation, searching, and Bubble Sort ordering."""

    def __init__(self):
        self.students = []
        self.reload()

    def reload(self):
        """Load student records from students.json."""
        self.students = load_json("students", default=[])

    def save(self):
        """Persist student records to students.json."""
        save_json("students", self.students)

    def generate_student_id(self):
        """Generate the next suggested Student ID (e.g., STU-016)."""
        max_num = 0
        for student in self.students:
            sid = str(student.get("student_id", ""))
            parts = sid.split("-")
            if len(parts) == 2 and parts[1].isdigit():
                num = int(parts[1])
                if num > max_num:
                    max_num = num
        return f"STU-{max_num + 1:03d}"

    def _validate(self, data, existing_student_id=None):
        """Validate student fields and enforce uniqueness constraints."""
        student_id = str(data.get("student_id", "")).strip().upper()
        full_name = str(data.get("full_name", "")).strip()
        email = str(data.get("email", "")).strip().lower()
        phone = str(data.get("phone", "")).strip()
        department = str(data.get("department", "")).strip()
        semester = str(data.get("semester", "")).strip()
        reg_number = str(data.get("reg_number", "")).strip().upper()

        if not student_id:
            return None, "Student ID is required."
        if not full_name:
            return None, "Full name is required."
        if not email or "@" not in email or "." not in email.split("@")[-1]:
            return None, "A valid email address is required."
        if not phone:
            return None, "Phone number is required."
        if not department:
            return None, "Department is required."
        if not semester:
            return None, "Semester is required."
        if not reg_number:
            return None, "University Registration Number is required."

        for student in self.students:
            current_id = str(student.get("student_id", "")).strip().upper()
            current_reg = str(student.get("reg_number", "")).strip().upper()

            if existing_student_id and current_id == existing_student_id.upper():
                continue

            if current_id == student_id:
                return None, f"Duplicate Student ID: '{student_id}' is already registered."
            if current_reg == reg_number:
                return None, (
                    f"Duplicate University Registration Number: '{reg_number}' "
                    f"belongs to {student.get('full_name')}."
                )

        return {
            "student_id": student_id,
            "full_name": full_name,
            "email": email,
            "phone": phone,
            "department": department,
            "semester": semester,
            "reg_number": reg_number,
        }, None

    def add_student(self, data):
        """Validate and add a new student record."""
        cleaned, error = self._validate(data)
        if error:
            return None, error

        cleaned["created_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.students.append(cleaned)
        self.save()
        return cleaned, None

    def get_all_students(self):
        """Return a copy of all student records."""
        return [dict(s) for s in self.students]

    def get_student_by_id(self, student_id):
        """Find a student by Student ID (case-insensitive)."""
        target = str(student_id or "").strip().upper()
        for student in self.students:
            if str(student.get("student_id", "")).strip().upper() == target:
                return dict(student)
        return None

    def update_student(self, student_id, data):
        """Update an existing student while preserving uniqueness."""
        target = str(student_id or "").strip().upper()
        idx = -1
        for i, student in enumerate(self.students):
            if str(student.get("student_id", "")).strip().upper() == target:
                idx = i
                break

        if idx == -1:
            return None, f"Student '{student_id}' not found."

        payload = dict(data)
        payload["student_id"] = self.students[idx]["student_id"]
        cleaned, error = self._validate(payload, existing_student_id=target)
        if error:
            return None, error

        cleaned["created_at"] = self.students[idx].get("created_at", "")
        self.students[idx] = cleaned
        self.save()
        return dict(cleaned), None

    def delete_student(self, student_id):
        """Remove a student by ID and return the deleted dict or None."""
        target = str(student_id or "").strip().upper()
        for i, student in enumerate(self.students):
            if str(student.get("student_id", "")).strip().upper() == target:
                removed = self.students.pop(i)
                self.save()
                return removed
        return None

    def restore_student(self, student_data):
        """Restore a previously deleted student if ID and reg number remain unique."""
        cleaned, error = self._validate(student_data)
        if error:
            return False, error
        cleaned["created_at"] = student_data.get(
            "created_at", datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )
        self.students.append(cleaned)
        self.save()
        return True, None

    def search_students(self, query="", department=""):
        """Filter students by ID, name, email, or registration number."""
        q = str(query or "").strip().lower()
        dept = str(department or "").strip()

        results = []
        for student in self.students:
            if q:
                haystack = " ".join([
                    str(student.get("student_id", "")),
                    str(student.get("full_name", "")),
                    str(student.get("email", "")),
                    str(student.get("reg_number", "")),
                    str(student.get("department", "")),
                ]).lower()
                if q not in haystack:
                    continue
            if dept and student.get("department") != dept:
                continue
            results.append(dict(student))
        return results

    def get_departments(self):
        """Return unique department names sorted via manual Bubble Sort."""
        seen = set()
        departments = []
        for student in self.students:
            dept = str(student.get("department", "")).strip()
            if dept and dept not in seen:
                seen.add(dept)
                departments.append(dept)
        # Bubble sort department names manually
        n = len(departments)
        for i in range(n - 1):
            for j in range(n - 1 - i):
                if departments[j].lower() > departments[j + 1].lower():
                    temp = departments[j]
                    departments[j] = departments[j + 1]
                    departments[j + 1] = temp
        return departments

    def sort_students(self, students, sort_by="name", order="asc"):
        """Sort students strictly using the custom Bubble Sort implementation."""
        return bubble_sort_students(students, sort_by=sort_by, order=order)
