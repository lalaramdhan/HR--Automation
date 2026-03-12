import tempfile
import unittest
from pathlib import Path

import attendance_tools as at


class AttendanceToolsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = str(Path(self.tmp.name) / "test.db")
        self.conn = at.connect(self.db)
        at.init_db(self.conn)

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def test_end_to_end_attendance_flow(self):
        staff_id = at.add_staff(self.conn, "Alex Kim", "Operations", "alex@example.com")
        training_id = at.add_training(self.conn, "Safety 101", "HR", True)
        session_id = at.add_session(self.conn, training_id, "2026-03-10", "Room A")

        at.mark_attendance(self.conn, staff_id, session_id, "present", "On time")
        rows = at.get_staff_report(self.conn, staff_id)

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].status, "present")
        self.assertEqual(rows[0].training_title, "Safety 101")

    def test_export_csv(self):
        staff_id = at.add_staff(self.conn, "Jordan Lee", "Finance", None)
        training_id = at.add_training(self.conn, "Compliance", "Legal", False)
        session_id = at.add_session(self.conn, training_id, "2026-03-11", "Room B")
        at.mark_attendance(self.conn, staff_id, session_id, "late", None)

        rows = at.get_training_report(self.conn, training_id)
        out = Path(self.tmp.name) / "attendance.csv"
        at.export_report_csv(rows, str(out))

        content = out.read_text(encoding="utf-8")
        self.assertIn("Jordan Lee", content)
        self.assertIn("late", content)


if __name__ == "__main__":
    unittest.main()
