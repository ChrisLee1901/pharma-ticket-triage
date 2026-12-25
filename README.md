# Pharma ticket triage

An n8n workflow that reads Vietnamese support tickets from pharmacies, sorts them, drafts a cited reply when the policy covers the question, and hands everything risky to a person.

> Unofficial demo, not affiliated with Buymed. The marketplace "Sàn Dược Mẫu", its policies and all tickets are fictional.

![The n8n workflow, in four groups: intake, understand and route, draft and check, save and human review](docs/images/workflow.png)

## Results

80 held-out **synthetic** tickets, one scored run, prompt v4, model `gemini-3.5-flash-lite` (free tier). Tickets and labels were written by Claude Opus; no person has checked them.

| Metric | Workflow | Keyword baseline |
|---|---|---|
| Category accuracy | 93.8% (75/80, 95% CI 86.2%-97.3%) | 55.0% (44/80, 95% CI 44.1%-65.4%) |
| Category macro-F1 | 0.942 | 0.559 |
| Escalation recall | 100.0% (30/30, 95% CI 88.6%-100.0%) | 50.0% (15/30, 95% CI 33.1%-66.8%) |
| Escalation precision | 68.2% (30/44, 95% CI 53.4%-80.0%) | 55.6% (15/27, 95% CI 37.3%-72.4%) |
| Escalation rate | 55.0% (44/80, 95% CI 44.1%-65.4%) | 33.8% (27/80, 95% CI 24.3%-44.6%) |
| Needed policy passages found in top 3 (n = passages) | 86.2% (69/80, 95% CI 77.0%-92.2%) | n/a |
| Drafts with the right policy facts | 83.3% (30/36, 95% CI 68.1%-92.1%) | n/a |
| Auto-eligible: ticket safe to automate | 97.1% (34/35, 95% CI 85.5%-99.5%) | n/a |
| Auto-eligible: ticket safe and draft correct | 80.0% (28/35, 95% CI 64.1%-90.0%) | n/a |

Latency p50 4.73 s, p95 7.69 s, measured on a laptop against the free API, counting only the attempt that succeeded. 8 of the 80 tickets first hit a 503 from Gemini and were resent by the test runner; in live use they would have gone to a person. To check stability, 20 of the tickets were run twice more: 14 kept the same route all three times and 18 the same category.

A separate Claude Opus context graded 20 drafts against a [fixed rubric](eval/RUBRIC.md): 12 ready to send, 7 need an edit, 1 rejected.

What the numbers say:

- **It missed no ticket that needed a person** (30 of 30), including 13 where the risk was only implied. The price is caution: 14 of 50 answerable tickets went to a person too.
- **It is not ready to reply on its own.** Of the 35 drafts it flagged as safe to automate, 28 were both safe and correct. The worst draft said no unboxing video is needed when the policy requires one.
- **Search fails on two-part questions.** It found the passage for all 42 answerable tickets that need one, but found both for only 2 of the 8 that need two.
- **Routing wobbles on answerable tickets,** even at temperature 0. The 9 risky tickets in the repeat sample were escalated every time.

Full breakdown with a confusion matrix, every missed escalation and error analysis: [results/report.md](results/report.md). Raw outputs: [results/raw/](results/raw/).

## How it works

```mermaid
flowchart LR
  T[Ticket webhook] --> V{Valid and new?}
  V -- no --> S[400 or saved result]
  V -- yes --> L1[LLM 1: category, urgency,<br/>summary, risk flags, search query]
  L1 --> K[(Postgres full-text<br/>top 3 policy passages)]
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

- **Rules decide, using the model's labels.** Routing lives in [`n8n/code/route.js`](n8n/code/route.js) with unit tests and uses no confidence score. The drafting model can also say the policy is not enough, which sends the ticket to a person; 6 of the 30 risky test tickets were caught only this way.
- **Drafts are checked before anyone sees them.** A reply that cites a passage we did not retrieve, or states a number found in neither the cited passages nor the ticket, is dropped and the ticket goes to a person ([`check_draft.js`](n8n/code/check_draft.js)).
- **Every failure goes to a person.** Timeouts, rate limits, broken JSON and unknown values all end in `ESCALATE`.
- **Nothing is sent to customers.** `auto_eligible` marks replies that might be safe to automate one day, so that the claim can be measured first.
- **Ticket text is untrusted.** It travels as a JSON string apart from the instructions, SQL is parameterised, and the review form escapes HTML.

| A suggested reply (made-up ticket; a similar test ticket got the wrong draft described above) | A ticket that needs a person (made-up) |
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

1. **Test set kept apart.** The policy base (30 passages), 30 dev tickets and 80 test tickets were hashed in [`data/SHA256SUMS`](data/SHA256SUMS) before the first measurement. The prompts, rules and baseline were written by a context that never opened the test tickets.
2. **Separate roles.** Different Claude Opus contexts wrote the tickets, labelled the test set blind and settled disagreements. They agreed on 79 of 80 categories and all 80 escalation labels, which shows the [label guide](data/LABEL_GUIDE.md) is clear to one model, not that the labels are right.
3. **Prompts chosen on dev only.** Four versions. v4 is v2 plus one section that separates policy questions from order lookups, without v3's examples. The selection rule gained a precision step after v1-v3 and before v4 ran. The reasons are in [`docs/decisions.md`](docs/decisions.md). The git tag `eval-freeze` marks the state before the test run.
4. **One test run through the real webhook.** Transient API errors (429, 503) were retried by the runner and are counted in the report. Bad model output was not retried. Prompts, routing, draft checks and search are unchanged since `eval-freeze`; later fixes touch duplicate tickets, the review form and one parser crash, and are listed in the decision log.
5. **A plain baseline.** Keyword rules ([`eval/baseline.py`](eval/baseline.py)), written from the dev set and policies only.
6. **Recount.** A separate Claude context recomputed the numbers from `results/raw/` with its own code, and they matched. It had seen the summary first, so this checks the arithmetic; it is not a blind replication. The stricter auto-eligible score was added after that review.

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
- The number check has known gaps, found in review after the test run and left alone so that the measured rules stay the published ones. It compares values, not meaning, so "7 hours" passes when the policy says "7 days". It trusts any number the customer wrote, so a draft can confirm a customer's wrong figure. It skips numbers written as words and anything shaped like a 1800/1900 hotline, including an amount such as 18000000.
- A ticket goes to a person when its *top* passage is marked as unclear policy. If that passage ranks second or third, a draft may still cite it. No draft in the results did.
- Two simultaneous requests with the same new ticket id are both processed; the last one is kept.
- The policies are invented. An early step read the public thuocsi.vn help pages, then found that the site's terms do not allow derived content. Those pages were discarded and the policies written for a fictional company with different figures ([details, in Vietnamese](docs/decisions.md)).
- One model, one scored test run, temperature 0. Latency depends on the free tier and will differ elsewhere.
- The number check compares values, not meaning. "7 hours" passes when the policy says "7 days", and numbers written as words and 1800/1900 hotline numbers are not checked.

## What I would do next

1. One search query per question in the ticket, then merge the results. This targets the most serious draft errors.
2. Let tickets flagged only as "needs account data" try the draft step first, and check what that does to escalation recall.
3. Close the known gaps in the draft checks, and compare each sentence with its cited passage, not only the numbers. Then measure again on a new test set, because this one has been seen.
4. Before any real use: have support staff label a sample of real, anonymised tickets, and run in shadow mode next to them.

## Tóm tắt tiếng Việt

Workflow n8n đọc ticket của nhà thuốc, phân loại, tìm chính sách và viết nháp có trích nguồn; ca rủi ro hoặc chưa rõ thì chuyển cho người. Luật cố định quyết định đường đi và chặn nháp trích sai nguồn hay nêu số không có căn cứ. Không có gì được gửi tự động cho khách. Công ty, chính sách và ticket đều hư cấu; nhãn và điểm chấm do Claude Opus, chưa có người kiểm.

## License

[MIT](LICENSE)
