## Error analysis

Written after the test run. Nothing was changed because of it: prompts, rules, labels and search are the ones tagged `eval-freeze`.

**1. Questions that need two passages are the weak spot.** When one passage answers the ticket, search found it every time (42 of 42 answerable tickets). When two are needed, both were in the top 3 only 2 times out of 8. Four of those six misses still produced a draft, and all four drafts lacked a fact.
Example, `TEST-59`: the customer asks what photos or video to send for broken bottles. The passage about evidence was not retrieved, and the draft claimed no video is required. The policy does require one. This is the worst error in the set: a confident false statement with a valid citation.
*Next step:* have the first LLM call return one search query per question, search each, and merge the results.

**2. The model asks for account data it does not need.** 11 of the 14 needless escalations carry `needs_account_data` on a question the policy already answers.
Example, `TEST-31`: "the order says Being packed, can I still add items?" The status is in the ticket and the rule is in the policy, but the model wanted to look up the order. Prompt v4 was written against this and reduced it on dev without removing it.
*Next step:* let these tickets go through the draft step and escalate only if the draft fails, then measure what that does to recall before adopting it.

**3. The draft checks catch numbers, not false claims.** They stopped one draft for a number (`TEST-61`, a needless stop: the customer wrote "1 triệu 45" and the draft spelled it out as a full amount) and never fired on a citation. They cannot see a wrong sentence without a number, as in `TEST-59`.
*Next step:* check each sentence of the draft against the cited passage with a second model, and read amounts like "1 triệu 45".

**4. The same ticket does not always take the same route.** 6 of 20 repeated tickets changed route between runs, at temperature 0. All six were answerable tickets that moved between a draft and a person; the 9 risky tickets in that sample were escalated all three times.
*Next step:* fixing point 2 removes most of this, because four of the six flips come from `needs_account_data`.

**5. The fact score is strict about wording.** Two of the six drafts marked wrong (`TEST-19`, `TEST-64`) are right but phrased in a way the label did not list: `TEST-64` says "không bị mất phí" where the label expects "không mất phí". The score was left as it is; correcting labels after seeing results would make it look better than it was measured.

**Where the 30 of 30 comes from.** The first LLM call and the routing rules caught 24 risky tickets. The other 6 were caught only because the second call said the policy was not enough to answer. The two steps back each other up, so removing either would lower recall.

**What `auto_eligible` does and does not say.** Its first score, 34 of 35, counts whether the *ticket* was safe to automate, not whether the *draft* was right. Requiring both gives 28 of 35, and `TEST-59` is among the failures. That is not good enough to send replies without a person. The stricter score was added after the test run, when the recount showed how easily the first one is misread.
