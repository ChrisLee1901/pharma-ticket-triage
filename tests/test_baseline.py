import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "eval"))
from baseline import classify


class BaselineTest(unittest.TestCase):
    def test_categories(self):
        for text, category in (("Trả hàng ký gửi thế nào", "consignment"), ("cho minh hoi phi ship", "shipping"),
                               ("Xuất hoá đơn đỏ", "payment_invoice"), ("xin chào", "other")):
            with self.subTest(text):
                self.assertEqual(classify(text)["category"], category)

    def test_escalates_on_obvious_risk_words_with_or_without_diacritics(self):
        for text in ("Khách bị dị ứng", "khach bi di ung", "tôi sẽ kiện", "cho gặp nhân viên", "đơn DH123456 tới đâu rồi"):
            with self.subTest(text):
                self.assertEqual(classify(text)["route"], "ESCALATE")

    def test_policy_question_is_not_escalated(self):
        self.assertEqual(classify("Phí giao hàng bao nhiêu?")["route"], "SUGGEST")


if __name__ == "__main__":
    unittest.main()
