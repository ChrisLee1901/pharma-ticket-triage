# Pharma ticket triage

An n8n workflow that reads Vietnamese support tickets from pharmacies, sorts them, drafts a cited reply when the policy covers the question, and hands everything risky to a person.

> Unofficial demo, not affiliated with Buymed. The marketplace "Sàn Dược Mẫu", its policies and all tickets are fictional.

![The n8n workflow, in four groups: intake, understand and route, draft and check, save and human review](docs/images/workflow.png)

## Results

80 held-out **synthetic** tickets, one scored run, prompt v7, model `gemini-3.5-flash-lite` (free tier). Tickets and labels were written by Claude Opus; no person has checked them. "Handled correctly" means a person got the ticket when one was needed, and otherwise the draft stated the right policy facts.

| Metric | Workflow (v7) | Keyword baseline |
|---|---|---|
| Tickets handled correctly | 95.0% (76/80, 95% CI 87.8%-98.0%) | n/a |
| Category accuracy | 96.2% (77/80, 95% CI 89.5%-98.7%) | 57.5% (46/80, 95% CI 46.6%-67.7%) |
| Category macro-F1 | 0.963 | 0.573 |
| Escalation recall | 100.0% (30/30, 95% CI 88.6%-100.0%) | 33.3% (10/30, 95% CI 19.2%-51.2%) |
| Escalation precision | 88.2% (30/34, 95% CI 73.4%-95.3%) | 58.8% (10/17, 95% CI 36.0%-78.4%) |
| Escalation rate | 42.5% (34/80, 95% CI 32.3%-53.4%) | 21.2% (17/80, 95% CI 13.7%-31.4%) |
| Needed policy passages given to the draft step (n = passages) | 98.7% (78/79, 95% CI 93.2%-99.8%) | n/a |
| Drafts with the right policy facts | 100.0% (46/46, 95% CI 92.3%-100.0%) | n/a |
| Auto-eligible: ticket safe to automate | 95.6% (43/45, 95% CI 85.2%-98.8%) | n/a |
| Auto-eligible: ticket safe and draft correct | 95.6% (43/45, 95% CI 85.2%-98.8%) | n/a |

Latency p50 4.91 s, p95 7.16 s, measured on a laptop against the free API, counting only the attempt that succeeded. The test runner resends a ticket when Gemini answers 429 or 503 (1 of 80 this time); in live use it would go to a person.

A separate Claude Opus context graded 20 drafts against a [fixed rubric](eval/RUBRIC.md): 17 ready to send, 2 need an edit, 1 rejected.

What the numbers say:

- **It missed no ticket that needed a person** (30 of 30), including 12 where the risk was only implied. 4 of 50 answerable tickets went to a person without need.
- **It is still not ready to reply on its own.** Every draft had the right facts, but the grader rejected one of 20: it quoted the 15% return cap and never told the customer that their return exceeds it.
- **30 risky tickets are few.** The interval still allows a miss rate of about one in nine.

### Did it improve?

The first release (v4) was measured on a different set of 80 tickets, and its errors showed what to fix:

| | v4, first test set | v7, second test set |
|---|---|---|
| Tickets handled correctly | 75.0% (60/80, 95% CI 64.5%-83.2%) | 95.0% (76/80, 95% CI 87.8%-98.0%) |
| Escalation precision | 68.2% (30/44, 95% CI 53.4%-80.0%) | 88.2% (30/34, 95% CI 73.4%-95.3%) |
| Drafts with the right policy facts | 83.3% (30/36, 95% CI 68.1%-92.1%) | 100.0% (46/46, 95% CI 92.3%-100.0%) |
| Both passages found, tickets that need two | 2 of 8 | 8 of 8 |

Different tickets can differ in difficulty, so v4 is also being run on the second set. The free daily quota stopped it after 20 of 80 tickets. On those 20, v4 handled 15 correctly and v7 20 (exact McNemar p = 0.0625), too few to settle it.

What changed: the first LLM call splits a ticket into questions and labels each as a policy question, a status check or a request for action; search runs once per question; and the drafting call must list any question the policy does not answer.

Full breakdown with a confusion matrix, every missed escalation and error analysis: [results/report.md](results/report.md). Raw outputs: [results/raw/](results/raw/).

## How it works

```mermaid
flowchart LR
  T[Ticket webhook] --> V{Valid and new?}
  V -- no --> S[400 or saved result]
  V -- yes --> L1[LLM 1: category, urgency,<br/>risk flags, one search query<br/>and type per question]
  L1 --> K[BM25 search over Postgres rows<br/>6 policy passages]
  K --> R{Fixed rules}
  R -- risky, unclear or<br/>needs account data --> E[ESCALATE]
  R -- covered by policy --> L2[LLM 2: draft from passages only]
  L2 --> C{Can it answer?<br/>Citations and numbers valid?}
  C -- fails --> E
  C -- passes --> G[SUGGEST]
  E --> H[Review form]
  G --> H
  H --> D[(Approve, edit or reject)]
```

- **Rules decide, using the model's labels.** Routing lives in [`n8n/code/route.js`](n8n/code/route.js) with unit tests and uses no confidence score. The drafting model can also say the policy is not enough, which sends the ticket to a person; 4 of the 30 risky test tickets were caught only this way.
- **Drafts are checked before anyone sees them.** A reply that cites a passage we did not retrieve, or states a number found in neither the cited passages nor the ticket, is dropped and the ticket goes to a person ([`check_draft.js`](n8n/code/check_draft.js)).
- **Every failure goes to a person.** Timeouts, rate limits, broken JSON and unknown values all end in `ESCALATE`.
- **Nothing is sent to customers.** `auto_eligible` marks replies that might be safe to automate one day, so that the claim can be measured first.
- **Ticket text is untrusted.** It travels as a JSON string apart from the instructions, SQL is parameterised, and the review form escapes HTML.

| A suggested reply (made-up ticket) | A ticket that needs a person (made-up) |
|---|---|
| ![Review form with a drafted reply and its policy source](docs/images/review-suggest.png) | ![Review form listing why the ticket was escalated, with an empty reply box](docs/images/review-escalate.png) |

## Run it

You need Docker, [uv](https://docs.astral.sh/uv/) and a free [Gemini API key](https://aistudio.google.com/apikey). No card.

```bash
git clone https://github.com/ChrisLee1901/pharma-ticket-triage && cd pharma-ticket-triage
echo "GEMINI_API_KEY=your-key" > .env
uv run scripts/bootstrap.py
```

On Windows, set `PYTHONUTF8=1` first. In PowerShell write the file with `Set-Content -Encoding ascii .env "GEMINI_API_KEY=your-key"`.

Bootstrap generates the remaining secrets, starts n8n and Postgres on `127.0.0.1`, loads the policies and prompts, and publishes the workflow. Then send a ticket:

```bash
curl -s localhost:5678/webhook/ticket -H "content-type: application/json" \
  -d '{"ticket_id":"demo-1","text":"hang giao sai thi co may ngay de gui yeu cau tra hang?","mode":"live"}'
```

Open the `review_url` from the answer to approve, edit or reject the draft. The editor is at http://localhost:5678 (`owner@example.com`, password in `.env` as `N8N_OWNER_PASSWORD`). Pending reviews are in the `review_queue` view.

The free Gemini tier may use what you send to improve Google products. Send made-up tickets only.

## How it was measured

1. **Test sets kept apart.** Policies and tickets were hashed in [`data/SHA256SUMS`](data/SHA256SUMS) before they were used for measuring. The first test set was opened after v1.0.0 to study errors, so it counts as development data now. The second was written by a context that saw no prompt, code or result, and was not opened until v7 had run on it.
2. **Separate roles.** Different Claude Opus contexts wrote the tickets, labelled the test set blind and settled disagreements. On the second set they agreed on every category and escalation label (first set: 79 of 80 categories). That shows the [label guide](data/LABEL_GUIDE.md) is clear to one model, not that the labels are right.
3. **Tuned on development tickets only.** Seven prompt versions. v6 and v7 were checked on part of the development tickets to save quota: every ticket that needs a person, plus the ones the version before got wrong. The reasons are in [`docs/decisions.md`](docs/decisions.md). The tag `eval-freeze-2` marks the state before the second test, `eval-freeze` before the first.
4. **One test run through the real webhook.** The main metric, the comparison and the rule for rejecting v7 were written down before the run. Bad model output is not retried.
5. **A plain baseline.** Keyword rules ([`eval/baseline.py`](eval/baseline.py)), written before either test set was opened.

```bash
node --test "n8n/tests/*.test.js"          # routing and draft rules
uv run python -m unittest discover tests   # scripts and scoring
uv run eval/score.py                       # rebuild results/ from raw outputs
```

## Limitations

- Tickets are synthetic and written by an AI. Real ones are messier, and the share of risky tickets here is set by design, not observed.
- Labels and draft grades come from Claude Opus. The same model wrote and judged, so shared mistakes are invisible. Nobody from customer service has reviewed anything.
- The samples are small: 30 risky and 50 answerable test tickets. Read the confidence intervals, not just the percentages.
- The policies are invented. An early step read the public thuocsi.vn help pages, then found that the site's terms do not allow derived content. Those pages were discarded and the policies written for a fictional company with different figures ([details, in Vietnamese](docs/decisions.md)).
- One model, one scored test run, temperature 0. Latency depends on the free tier and will differ elsewhere.
- Repeat runs of v7 have not been measured. With v4, only 14 of 20 tickets kept the same route over three runs; all 9 risky ones did.
- The number check compares values, not meaning. "3 working days" passes when the policy says "3 days", a wrong figure the customer wrote can be repeated, and numbers written as words are not checked.
- Two simultaneous requests with the same new ticket id are both processed; the last one is kept.
- Search scores every passage in memory. That suits 30 passages, not thousands.

## What I would do next

1. Finish the v4 comparison and measure how stable v7 is over repeat runs.
2. Let the draft apply a rule to the customer's own numbers, with the arithmetic done in code.
3. Compare each sentence of a draft with its cited passage, units included.
4. Before any real use: have support staff label a sample of real, anonymised tickets, and run in shadow mode next to them.

## Tóm tắt tiếng Việt

Workflow n8n đọc ticket của nhà thuốc, phân loại, tìm chính sách và viết nháp có trích nguồn; ca rủi ro hoặc chưa rõ thì chuyển cho người. Luật cố định quyết định đường đi và chặn nháp trích sai nguồn hay nêu số không có căn cứ. Không có gì được gửi tự động cho khách. Công ty, chính sách và ticket đều hư cấu; nhãn và điểm chấm do Claude Opus, chưa có người kiểm.

## License

[MIT](LICENSE)
