import tempfile, unittest
from datetime import datetime
from pathlib import Path
import services as s

class Rules(unittest.TestCase):
    def setUp(self):
        s.DATA = Path(tempfile.mkdtemp())
        s.now = lambda: datetime(2027, 1, 4, 13, 0)  # Monday

    def book(self, party=4, start="19:00", day="2027-01-05"):
        return s.book_table("Ali", "ali@example.com", day, start, party)

    def order(self, items, area="Clifton", email="ali@example.com"):
        return s.quote_order("Ali", email, "House 1", area, items)

    def test_total(self):
        self.assertEqual(len(s.MENU), 23)
        self.assertEqual(self.order({"M3": 2, "R2": 1})["total"], 1380)

    def test_bad_orders(self):
        for kw in [dict(items={"M3": 1}), dict(items={"M3": 21}), dict(items={"Z9": 1}),
                   dict(items={"M2": 1}, area="Korangi"), dict(items={"M2": 1}, email="bad")]:
            with self.assertRaises(ValueError):
                self.order(**kw)

    def test_double_booking(self):
        tables = [self.book()["table_no"] for _ in range(7)]
        self.assertEqual(tables, [4, 5, 6, 7, 8, 9, 10])
        with self.assertRaisesRegex(ValueError, "Available"):
            self.book(start="19:30")
        self.assertEqual(self.book(start="20:30")["table_no"], 4)

    def test_bad_times(self):
        for kw in [dict(day="2027-01-03"), dict(start="21:45"), dict(day="2027-01-08", start="13:00"),
                   dict(day="2027-03-01"), dict(party=11)]:
            with self.assertRaises(ValueError):
                self.book(**kw)

    def test_complaint(self):
        with self.assertRaisesRegex(ValueError, "not found"):
            s.add_complaint("ORD-WRONG", "cold food")
        oid = s.save_order(self.order({"M2": 1}))
        self.assertTrue(s.add_complaint(oid, "cold food").startswith("CMP-"))

if __name__ == "__main__":
    unittest.main()
