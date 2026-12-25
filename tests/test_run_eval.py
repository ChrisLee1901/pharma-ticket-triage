import json
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "eval"))
from run_eval import Stopped, run_eval

TICKETS = [{"id": f"T{i}", "text": "x"} for i in range(1, 6)]


class FakeWebhook(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.calls.append(body)
        error = self.server.errors.pop(0) if self.server.errors else None
        out = json.dumps({"ticket_id": body["ticket_id"], "llm_calls": 2, "error_code": error}).encode()
        self.send_response(200)
        self.end_headers()
        self.wfile.write(out)

    def log_message(self, *args):
        pass


class RunEvalTest(unittest.TestCase):
    def setUp(self):
        self.server = HTTPServer(("127.0.0.1", 0), FakeWebhook)
        self.server.calls, self.server.errors = [], []
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name) / "dev.jsonl"
        self.slept = []

    def run_eval(self, tickets=TICKETS):
        run_eval(tickets, "v1", "dev-v1", self.out, url=f"http://127.0.0.1:{self.server.server_port}",
                 sleep=self.slept.append)

    def saved(self):
        return [json.loads(line)["ticket_id"] for line in self.out.read_text("utf-8").splitlines()]

    def test_resume_only_calls_what_is_missing(self):
        self.run_eval(TICKETS[:3])
        self.server.calls.clear()
        self.run_eval()
        self.assertEqual([c["ticket_id"] for c in self.server.calls], ["T4", "T5"])
        self.assertEqual(self.saved(), ["T1", "T2", "T3", "T4", "T5"])

    def test_request_and_saved_latency(self):
        self.run_eval(TICKETS[:1])
        self.assertEqual(self.server.calls, [{"ticket_id": "T1", "text": "x", "mode": "eval",
                                              "prompt_version": "v1", "run_tag": "dev-v1"}])
        row = json.loads(self.out.read_text("utf-8"))
        self.assertGreater(row["latency_s"], 0)
        self.assertEqual(row["failed_attempts"], [])

    def test_stays_under_twelve_calls_a_minute(self):
        self.run_eval(TICKETS[:3])
        self.assertGreaterEqual(sum(self.slept), 3 * 2 * 5 - 1)

    def test_retries_a_transient_error(self):
        self.server.errors = ["429", "503"]
        self.run_eval(TICKETS[:1])
        self.assertEqual(self.slept.count(60), 2)
        self.assertEqual(json.loads(self.out.read_text("utf-8"))["failed_attempts"], ["429", "503"])

    def test_stops_after_three_retries_and_saves_nothing_for_that_ticket(self):
        self.server.errors = [None] + ["429"] * 9
        with self.assertRaises(Stopped):
            self.run_eval()
        self.assertEqual(self.saved(), ["T1"])
        self.assertEqual(len(self.server.calls), 1 + 4)

    def test_a_bad_answer_is_a_result_not_a_retry(self):
        self.server.errors = ["bad_json"]
        self.run_eval(TICKETS[:1])
        self.assertEqual((len(self.server.calls), self.saved()), (1, ["T1"]))


if __name__ == "__main__":
    unittest.main()
