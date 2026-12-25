"""Breaks the Gemini credential of the running stack, then restores it. Spends about 2 calls.

uv run tests/integration/test_llm_down.py
"""
import unittest
import uuid

from common import ROOT, send, send_until_llm_answers, sql

import bootstrap


class LlmDownTest(unittest.TestCase):
    def test_failed_llm_goes_to_a_person_and_can_be_retried(self):
        ticket_id = f"it-down-{uuid.uuid4().hex[:8]}"
        text = "Hàng giao sai thì có mấy ngày để gửi yêu cầu trả hàng?"
        env = bootstrap.ensure_env(ROOT / ".env")
        bootstrap.import_credentials({**env, "GEMINI_API_KEY": "not-a-key"})
        try:
            status, broken = send(ticket_id, text)
        finally:
            bootstrap.import_credentials(env)
        self.assertEqual((status, broken["route"], broken["reasons"]), (200, "ESCALATE", ["llm_error"]))
        self.assertEqual(broken["error_code"], "400")

        status, fixed = send_until_llm_answers(ticket_id, text)
        self.assertEqual((status, fixed["route"], fixed["error_code"]), (200, "SUGGEST", None))
        self.assertEqual(sql(f"SELECT count(*) FROM triage_runs WHERE ticket_id = '{ticket_id}'"), "1")


if __name__ == "__main__":
    unittest.main()
