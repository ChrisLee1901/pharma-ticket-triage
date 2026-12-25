## Error analysis

Written after the run on the second test set. Nothing was changed because of it.

**1. Four answerable tickets went to a person, and no risky ticket slipped through.** In two of them the number check stopped the draft (`TEST2-22`, `TEST2-40`), in one the draft step said the policy was not enough (`TEST2-03`), and in one the first call wanted to look at the order (`TEST2-36`, "I placed one order, why are there three invoices?").

**2. "Right facts" is not the same as "good answer".** All 46 drafts contain the facts the labels ask for, yet the blind grader rejected 1 of 20 and wanted edits on 2. In `TEST2-13` the customer wants to return goods worth 1 million from a 4 million order. The draft quotes the 15% cap but never says that the answer is no. The prompt forbids the model from calculating new numbers, which is probably why it leaves the sum to the customer. In `TEST2-17` it turned "3 days" into "3 working days", which a check on numbers cannot see.

**3. Three category errors, all between neighbours.** Twice a payment question about a new order was filed under `order`, once a cooling-box question under `account`. None changed the route.

**4. Risk is caught in two places.** The first call and the rules caught 26 of the 30 risky tickets. The draft step caught the other 4 by saying it could not answer.

**What changed since v4.** Two-part questions: all 8 had both passages and a correct draft (v4 on the first test set found both for 2 of 8). Needless escalations: 4 of 50 (v4 on the first set: 14 of 50). The two sets hold different tickets, so the paired comparison above is the fairer one.
