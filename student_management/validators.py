"""Input validation, independent of the GUI so it can be unit-tested."""
import re
from datetime import date, datetime

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$")
ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,20}$")
PHONE_RE = re.compile(r"^\+?\d{10,14}$")

LABELS = {
    "student_id": "Student ID", "name": "Full Name", "email": "Email",
    "phone": "Phone", "department": "Department", "year": "Year",
    "date_of_birth": "Date of Birth",
}


def validate_student(raw: dict):
    """Return (clean_data, errors). `errors` is empty when the input is valid."""
    data = {k: str(raw.get(k, "")).strip() for k in LABELS}
    errors = [f"{label} is required." for key, label in LABELS.items() if not data[key]]
    if errors:  # report empty fields first; no point validating formats yet
        return data, errors

    if not ID_RE.match(data["student_id"]):
        errors.append("Student ID may contain only letters, digits, '-' or '_' (max 20).")
    if len(data["name"]) > 100 or not re.search(r"[A-Za-z]", data["name"]):
        errors.append("Enter a valid name (letters, max 100 characters).")
    if not EMAIL_RE.match(data["email"]) or len(data["email"]) > 120:
        errors.append("Enter a valid email address (e.g. name@example.com).")
    phone = re.sub(r"[\s-]", "", data["phone"])
    if not PHONE_RE.match(phone):
        errors.append("Phone must contain 10 to 14 digits (optional leading +).")
    data["phone"] = phone
    if data["year"] not in {"1", "2", "3", "4"}:
        errors.append("Year must be between 1 and 4.")
    try:
        dob = datetime.strptime(data["date_of_birth"], "%Y-%m-%d").date()
        if dob >= date.today() or dob.year < 1950:
            errors.append("Date of birth is not a realistic date.")
    except ValueError:
        errors.append("Date of birth must be in YYYY-MM-DD format.")
    return data, errors
