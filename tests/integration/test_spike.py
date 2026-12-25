"""Needs the running stack and spends one Gemini call: uv run python -m unittest tests.integration.test_spike"""
import json
import os
import subprocess
import unittest
import urllib.request
import uuid

URL = f"http://localhost:{os.environ.get('N8N_PORT', '5678')}/webhook/ticket"
CATEGORIES = {"account", "product", "order", "return_refund", "promotion", "payment_invoice",
              "consignment", "shipping", "other"}


class SpikeTest(unittest.TestCase):
    def test_one_ticket_end_to_end(self):
        ticket_id = f"spike-{uuid.uuid4().hex[:8]}"
        body = json.dumps({"ticket_id": ticket_id, "text": "Hàng giao bị móp hộp, nhà thuốc trả lại được không?",
                           "mode": "live"}).encode()
        request = urllib.request.Request(URL, body, {"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=90) as r:
            self.assertEqual(r.status, 200)
            out = json.load(r)
        self.assertIn(out["category"], CATEGORIES)
        count = subprocess.run(
            ["docker", "compose", "exec", "-T", "postgres", "sh", "-c",
             f"psql -U $POSTGRES_USER -d app -Atc \"SELECT count(*) FROM triage_runs WHERE ticket_id='{ticket_id}'\""],
            capture_output=True, text=True, check=True).stdout.strip()
        self.assertEqual(count, "1")
        with urllib.request.urlopen(out["review_url"], timeout=30) as r:
            self.assertEqual(r.status, 200)
        print("\nreview_url:", out["review_url"])


if __name__ == "__main__":
    unittest.main()
