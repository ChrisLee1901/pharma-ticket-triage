"""Needs the running stack, spends about 4 Gemini calls. Restarts n8n and stops Postgres for a moment.

uv run --with playwright tests/integration/test_review.py   (uses the installed Edge)
"""
import subprocess
import time
import unittest
import urllib.request
import uuid

from common import ROOT, send, send_until_llm_answers, sql
from playwright.sync_api import sync_playwright

RUN = uuid.uuid4().hex[:8]
WAITING = "SELECT count(*) FROM execution_entity WHERE status = 'waiting'"


def compose(*args):
    subprocess.run(["docker", "compose", *args], cwd=ROOT, check=True, capture_output=True)


def review(run_id):
    return sql(f"SELECT decision, final_reply, note FROM reviews WHERE run_id = '{run_id}'")


class ReviewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.playwright = sync_playwright().start()
        cls.addClassCleanup(cls.playwright.stop)
        browser = cls.playwright.chromium.launch(channel="msedge")
        cls.addClassCleanup(browser.close)
        cls.page = browser.new_page()

    def live(self, name, text):
        status, out = send_until_llm_answers(f"it-{name}-{RUN}", text, mode="live")
        self.assertEqual(status, 200, out)
        return out

    def submit(self, url, choice, reply=None, note=""):
        self.page.goto(url)
        box = self.page.locator("textarea")
        shown = box.input_value()
        self.page.locator("select").select_option(label=choice)
        if reply is not None:
            box.fill(reply)
        self.page.locator("input[type=text]").fill(note)
        self.page.locator("button[type=submit], #submit-btn").first.click()
        self.page.get_by_text("Form Submitted").wait_for(timeout=15000)
        return shown

    def wait_for_review(self, run_id):
        for _ in range(20):
            if row := review(run_id):
                return row
            time.sleep(0.5)
        self.fail("no row in reviews")

    def test_suggested_reply_is_approved(self):
        out = self.live("suggest", "Hàng giao sai thì có mấy ngày để gửi yêu cầu trả hàng?")
        self.assertEqual(out["route"], "SUGGEST")
        queued = f"SELECT count(*) FROM review_queue WHERE run_id = '{out['run_id']}'"
        self.assertEqual(sql(queued), "1")
        self.assertEqual(self.submit(out["review_url"], "Duyệt"), out["reply"])
        self.assertEqual(self.wait_for_review(out["run_id"]), f"approve|{out['reply']}|")
        self.assertEqual(sql(queued), "0")

    def test_escalated_ticket_with_html_survives_a_restart(self):
        out = self.live("html", "<img src=x onerror=alert(1)>{{ 7*7 }} Khách uống thuốc xong nổi mẩn, khó thở")
        self.assertEqual((out["route"], out["reply"]), ("ESCALATE", None))
        compose("restart", "n8n")
        compose("up", "-d", "--wait")
        with urllib.request.urlopen(out["review_url"], timeout=30) as r:
            html = r.read().decode("utf-8")
        self.assertNotIn("<img src=x", html)
        self.page.goto(out["review_url"])
        self.assertIn("<img src=x onerror=alert(1)>{{ 7*7 }}", self.page.inner_text("body"))
        self.assertEqual(self.page.locator("img[src=x]").count(), 0)
        self.assertEqual(self.submit(out["review_url"], "Sửa", "Dạ, dược sĩ sẽ gọi ngay ạ.", "đã gọi"), "")
        self.assertEqual(self.wait_for_review(out["run_id"]), "edit|Dạ, dược sĩ sẽ gọi ngay ạ.|đã gọi")

    def test_reviewed_ticket_is_not_reopened_after_an_llm_error(self):
        ticket_id = f"it-reviewed-{RUN}"
        text = "Phí giao hàng bao nhiêu?"
        sql(f"""WITH r AS (INSERT INTO triage_runs (ticket_id, run_tag, mode, ticket_text, prompt_version, route, reasons, error_code)
                VALUES ('{ticket_id}', 'live', 'live', '{text}', 'v4', 'ESCALATE', '["llm_error"]', '503') RETURNING run_id)
                INSERT INTO reviews (run_id, decision, final_reply) SELECT run_id, 'edit', 'đã trả lời' FROM r""")
        status, out = send(ticket_id, text, mode="live")
        self.assertEqual((status, out["route"], out["llm_calls"]), (200, "ESCALATE", 0))

    def test_eval_ticket_creates_no_form(self):
        before = sql(WAITING, "n8n")
        status, out = send_until_llm_answers(f"it-eval-{RUN}", "Đơn DH123456 tới đâu rồi?")
        self.assertEqual((status, out["review_url"]), (200, None))
        self.assertEqual(sql(WAITING, "n8n"), before)

    def test_database_down_is_not_a_fake_success(self):
        compose("stop", "postgres")
        try:
            try:
                status, _ = send(f"it-db-{RUN}", "Phí giao hàng bao nhiêu?")
            except OSError as e:
                status = f"no answer ({e})"
        finally:
            compose("up", "-d", "--wait")
        self.assertIn(status, range(500, 600))
        for _ in range(30):
            status, out = send(f"it-db-{RUN}", "Đơn DH123456 tới đâu rồi?")
            if status == 200:
                break
            time.sleep(1)
        self.assertEqual(status, 200, out)


if __name__ == "__main__":
    unittest.main()
