import sys
import unicodedata
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "eval"))
from facts import contains


class ContainsTest(unittest.TestCase):
    def test_money_formats(self):
        for reply in ("phí 30.000đ", "phí 30,000 VNĐ", "phí 30k", "phí 30 nghìn", "phí 30000 đồng"):
            with self.subTest(reply):
                self.assertTrue(contains(reply, ["30.000"]))
        self.assertTrue(contains("từ 1.500.000đ", ["1,5 triệu"]))

    def test_number_inside_a_longer_number(self):
        self.assertFalse(contains("trong 15 ngày", ["5 ngày"]))
        self.assertFalse(contains("phí 130.000đ", ["30.000"]))
        self.assertFalse(contains("phí 30.000.000đ", ["30.000"]))
        self.assertFalse(contains("giảm 15%", ["5%"]))
        self.assertTrue(contains("trong 5 ngày.", ["15 ngày", "5 ngày"]))

    def test_number_starting_with_the_expected_one(self):
        self.assertFalse(contains("trong 5 ngày", ["5 ngà"]))
        self.assertFalse(contains("phí 20 nghìn", ["20"]))

    def test_case_and_unicode(self):
        self.assertTrue(contains(unicodedata.normalize("NFD", "Mục Đơn Hàng"), ["đơn hàng"]))

    def test_leading_zero_and_spacing(self):
        self.assertTrue(contains("trong 05  ngày", ["5 ngày"]))

    def test_no_match(self):
        self.assertFalse(contains("Dạ được ạ", ["5 ngày", "30.000"]))


if __name__ == "__main__":
    unittest.main()
