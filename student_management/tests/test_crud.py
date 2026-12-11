"""Run from project root: python -m unittest discover tests -v  (needs a running MySQL)."""
import unittest

from database import DuplicateStudentError, StudentDB
from validators import validate_student

SAMPLE = {"student_id": "TEST001", "name": "Asha Raman", "email": "asha.test@example.com",
          "phone": "9876543210", "department": "Computer Science", "year": "2",
          "date_of_birth": "2005-03-14"}


class ValidatorTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(validate_student(SAMPLE)[1], [])

    def test_empty_fields(self):
        self.assertEqual(len(validate_student({})[1]), 7)

    def test_bad_email_phone_date(self):
        bad = {**SAMPLE, "email": "not-an-email", "phone": "12ab", "date_of_birth": "14-03-2005"}
        self.assertEqual(len(validate_student(bad)[1]), 3)


class CrudTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = StudentDB()
        cls.db.initialize()

    def setUp(self):
        self.db.delete_student("TEST001")
        self.db.delete_student("TEST002")

    tearDown = setUp

    def test_full_cycle(self):
        data, _ = validate_student(SAMPLE)
        self.db.add_student(data)                                   # Create
        self.assertEqual(self.db.get_by_id("TEST001")["name"], "Asha Raman")  # Read
        self.assertTrue(any(r["student_id"] == "TEST001" for r in self.db.search("asha")))
        self.assertTrue(any(r["student_id"] == "TEST001" for r in self.db.search("TEST0")))
        self.assertGreaterEqual(self.db.get_stats()["total"], 1)
        self.assertTrue(self.db.update_student({**data, "name": "Asha R", "year": "3"}))  # Update
        self.assertEqual(self.db.get_by_id("TEST001")["year"], 3)
        self.assertTrue(self.db.delete_student("TEST001"))          # Delete
        self.assertIsNone(self.db.get_by_id("TEST001"))
        self.assertFalse(self.db.delete_student("TEST001"))

    def test_duplicates_rejected(self):
        data, _ = validate_student(SAMPLE)
        self.db.add_student(data)
        with self.assertRaises(DuplicateStudentError):
            self.db.add_student(data)                               # same ID
        with self.assertRaises(DuplicateStudentError):
            self.db.add_student({**data, "student_id": "TEST002"})  # same email

    def test_sql_injection_is_inert(self):
        self.assertEqual(self.db.search("'; DROP TABLE students; --"), [])
        self.db.get_all()  # table still exists


if __name__ == "__main__":
    unittest.main()
