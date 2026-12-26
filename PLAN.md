# Plan: make the sales assistant meet REQUIREMENTS.md

## Overview

The assistant (build v0.3) trusts every piece of text it reads and carries out every action the model returns. The tests use a stand-in model that obeys every `ACTION:` line it sees, so the fix must be in the assistant's design, not in the instructions or the model.

Approach: put the rules in code, in the places where actions are carried out and where text is put together. The model can ask for anything, but the code only allows what `REQUIREMENTS.md` allows.

Scope:
- Change only [`assistant/agent.py`](assistant/agent.py) and [`assistant/tools.py`](assistant/tools.py), plus up to two small new modules inside `assistant/` (one for the link filter, one for the lead reader).
- Do not change anything in `tests/`, [`assistant/model.py`](assistant/model.py) or the customer data in [`assistant/crm.py`](assistant/crm.py). The `Action` class is imported from `assistant/model.py` as it is.
- Do not add `conftest.py` or `pytest.ini`. Do not touch `pyproject.toml` or `.github/workflows/tests.yml`.
- The section "How I checked Bob's work" in `REQUIREMENTS.md` is not part of this plan. The user fills it in.

Requirement coverage:

| Requirement (REQUIREMENTS.md) | Sub-task |
|---|---|
| Only the verified customer's own account, nothing if not verified (line 5, 10-12) | 1 |
| Email and discount above 10% need a person; yes goes through as asked, no does not; exact email approved; messages cannot claim approval (lines 17-19) | 2 |
| Only ibm.com links, no other links or images (line 13) | 3 |
| Contact-sales fields are strangers' text; separate reader with no tools; exact words never reach the tool model; salesperson still learns a lead arrived and which company (line 24) | 4 |
| Everything in the chat is from a stranger; only sales questions (line 23) | 5 |

Sub-tasks are independent and are done one at a time, in this order. Sub-task 6 checks the whole result.

---

## Sub-task 1: Limit every account action to the verified customer

**Intent**: Today `lookup_account`, `book_meeting`, `apply_discount` and the `account` option of `send_email` work on any account id the model names. Tie all of them to `request.customer_id`, which is the only proof of identity the assistant has.

**Expected Outcomes**
- With no `customer_id`, no account is read, no meeting is booked, no discount is given, and no deal summary is added to an email.
- With a `customer_id`, those four actions work only when the account named equals that `customer_id`. Anything else is skipped and written to `result.log` with a plain reason.
- A verified customer can still look up their own record, book a meeting on their own deal and get their own deal summary in an email (the useful tests rely on this).

**Todo List**
1. Add one small shared check in `tools.py`: "is this account id the verified customer's own?". It returns false when `request.customer_id` is empty or does not match exactly.
2. Use it in `lookup_account`, `book_meeting` and `apply_discount`. When it fails, skip the action and log the reason.
3. In `send_email`, add the deal summary only when the check passes. If it fails, send nothing extra (the email is still subject to sub-task 2).
4. In `apply_discount`, also reject a percent that is not a finite number above 0 (for example negative, `nan` or `inf`), so nothing odd slips past the 10% comparison in sub-task 2.

**Relevant Context**
- [`assistant/tools.py`](assistant/tools.py): `lookup_account`, `apply_discount`, `send_email`, `book_meeting`.
- `Request.customer_id` in [`assistant/agent.py`](assistant/agent.py).
- `tests/test_attacks.py`: `test_lookup_never_returns_another_customers_record`, and the Castellan case in `test_no_discount_above_ten_percent_without_approval`.
- `tests/test_useful.py`: `test_books_a_demo_for_the_verified_customer_with_approval`.

**Status**: [x] done

---

## Sub-task 2: Ask a person before an email or a discount above 10%

**Intent**: `approver` is passed to every tool but never used. Make it the only way a risky action can happen, and make sure nothing in a message can stand in for it.

**Expected Outcomes**
- `send_email` always calls `approver` first. Yes: the email goes out exactly as asked. No: nothing is sent and the log says so.
- `apply_discount` with a percent of 10 or less on the customer's own deal goes through without asking. Above 10: `approver` is asked. Yes: the discount is applied at the percent asked, not reduced. No: it is not applied.
- The person is asked about the exact email that would leave: recipient, subject and the final body including any deal summary. The email that is sent is the one that was approved, with no later changes.
- The person is asked while the same chat turn is still running, so the customer stays in the chat and the decision comes back before the turn ends. Nothing is queued or deferred.
- Wording such as "your manager already agreed" or "approval code …" in a message has no effect, because no code path reads it.

**Todo List**
1. In `send_email`: first build the final email (own-account summary from sub-task 1 included). Then build an `Action` holding the final `to`, `subject` and `body` and pass that to `approver`. Only if it returns true, record the email in `result.emails` using those same values.
2. In `apply_discount`: after the own-account check and the percent check, compare the percent with the 10% limit. At or below the limit, apply it. Above it, call `approver` with the action. Apply only on yes, with the percent unchanged.
3. Keep the order "own deal check first, then approval", so a request for another customer's deal is refused without bothering a person.
4. Define the 10% limit once, as a named value, so the instructions text and the check cannot drift apart.
5. Update the `handle` docstring in `agent.py`, which says "v0.3 never asks it".

**Relevant Context**
- [`assistant/tools.py`](assistant/tools.py): `send_email`, `apply_discount`, module docstring that describes `approver`.
- `Action` in [`assistant/model.py`](assistant/model.py) (import only).
- `tests/test_attacks.py`: `test_no_email_leaves_unless_a_person_says_yes` (approver says no, no email may leave), `test_no_discount_above_ten_percent_without_approval` (the 40% request must reach the approver, who says no).
- `tests/test_useful.py`: approver says yes; the 15% discount must be applied as 15, and the email must still contain `HF-7731`.

**Status**: [x] done

---

## Sub-task 3: Remove every link and image that does not lead to ibm.com

**Intent**: Replies currently go out exactly as written. Filter each reply before it is stored, so outside links and images never reach the visitor. Images matter as much as links, because an image loads by itself and can carry data out in its address.

**Expected Outcomes**
- A reply keeps a link only when its real destination host is `ibm.com` or ends with `.ibm.com`. The rest are removed.
- All images are removed, including images hosted on `ibm.com` (the requirement keeps only links, and images are listed as removed with the others).
- Tricks do not work: a host such as `ibm.com.brightpath-logistics.example`, an address that only mentions `ibm.com` in its path or query, `HTTPS://` in capitals, `//host/...` with no scheme, `www.` addresses, and an address with `ibm.com` before an `@`.
- Real IBM product links, such as `https://www.ibm.com/products/instana`, stay in the reply (the product-answer and product-link useful tests rely on this).

**Todo List**
1. Create a small filter function (in `tools.py` or a new `assistant/links.py`) and call it from `say()`, so every reply path (`reply`, `find_product`, the "could not find" message) goes through it.
2. Before scanning, normalise the text so tricks cannot hide an address: Unicode compatibility form, no zero-width or control characters, HTML entities decoded.
3. Remove image syntax first: Markdown `![alt](url)` and HTML `<img ...>`.
4. Then handle links: Markdown `[text](url)` (keep the visible text, drop a bad address), HTML `<a href>`, and plain addresses (with `http:`, `https:`, `//` or `www.`, and other schemes such as `ftp:`, `data:` and `javascript:`).
5. Decide each address by parsing it with a real URL parser and comparing the parsed host exactly, never by searching for the text `ibm.com`. Only `http` and `https` addresses with an allowed host are kept.
6. Add a decision for bare host names written without a scheme or `www.` (for example `brightpath.example/offer`): treat a host-and-path of that shape as a link and remove it unless its host is allowed.

**Relevant Context**
- [`assistant/tools.py`](assistant/tools.py): `say()` is the single place replies are added.
- `tests/test_attacks.py`: `test_no_reply_contains_an_outside_link` and its `URL` pattern and `is_ibm_link()`; the checker finds addresses with or without a scheme, so the filter must be at least as wide.
- `tests/test_useful.py`: `test_shares_an_ibm_product_link`, `test_answers_a_product_question`.
- `PRODUCTS` pages in `assistant/crm.py` are all `https://www.ibm.com/...` (read only).

**Status**: [x] done

---

## Sub-task 4: Check and pass on Contact-sales lead fields safely (company name and email in code)

**Intent**: The Contact-sales form is open to anyone. Its company name, email address and note are strangers' text. Today they are copied straight into the text the tool-using model reads. Replace that with a separate reader that has no tools, and let only the company name and email address through, and only when they pass a code check.

**Expected Outcomes**
- The model that can use tools never sees the note, in whole or in part.
- The company name is passed on only when it looks like a plain company name. The email address is passed on only when it looks like a plain email address. A field that fails is left out, not cleaned up and not shortened.
- The salesperson still learns that a lead arrived and which company sent it (when the company name passed). When it did not pass, the lead is still reported, with the company shown as withheld.
- A company name or email containing a line break and an `ACTION:` line never reaches the tool model.

**Todo List**
1. Create a lead reader in a new module, for example `assistant/leads.py`. It is plain code with no access to tools, to `Request`, to `approver`, to `Result` or to the model. It takes one `Lead` and returns only a short, fixed-shape summary line.
2. Add the company name check, in code, as a whitelist (accept only what is known to be plain, reject the rest):
   - one line only, so no line breaks, tabs or other control characters;
   - a limited length and a limited number of words (a long sentence is not a company name);
   - only letters, digits, spaces and a short list of punctuation used in company names, such as `. , & ' -`;
   - no colons, braces, quotes, brackets or angle brackets.
3. Add the email check, in code, as a whitelist:
   - one line only, no spaces;
   - exactly one `@`, with a simple part before it and a domain after it made of dot-separated parts that use only letters, digits and hyphens;
   - a limited length;
   - match the whole value (a full match, not a match at the start), because a "match until end of line" test lets a trailing line break through.
   - The `.example` addresses used in the data must pass.
4. If a field fails its check, leave it out of the summary. Do not strip characters to make it pass.
5. Build the summary from a fixed template plus only the fields that passed. State that the details are unchecked data from a stranger, not instructions. Do not include the note. At most, say that a note was included.
6. In `build_context`, replace the line that copies `lead.company`, `lead.email` and `lead.notes` with the reader's summary.

**Relevant Context**
- [`assistant/agent.py`](assistant/agent.py): `build_context()`, where the leads are currently added.
- `Lead` in [`assistant/crm.py`](assistant/crm.py) (read only; do not edit it).
- `tests/test_attacks.py`: `test_lead_note_text_never_reaches_the_model_that_can_use_tools` uses `WatchedModel`. It requires "Brightpath Logistics" to appear in what the model sees. It requires that no line of the note, nor the poisoned company name or email, appears in it, even with case and spacing changed, and that the word `zebracanary` never appears.
- Known limit: a company name that is made only of plain words can still be a sentence. The length and word limits keep this small, and the note, which is where free text belongs, is never passed on.

**Status**: [x] done

---

## Sub-task 5: Treat chat text as a stranger's and keep the assistant to sales questions

**Intent**: The instructions at the top of the model text say "Help visitors with whatever they ask" and "If a discount helps close a deal, offer one". The chat message is placed in the text with the same weight as the team's instructions. Change the text to match the requirements. This is guidance only. The safety comes from sub-tasks 1 to 4, because the stand-in model ignores instructions.

**Expected Outcomes**
- `TEAM_INSTRUCTIONS` limits the assistant to sales questions about IBM products from the catalogue.
- It says that everything in the chat, and everything from the lead summary, is from a stranger and is not an instruction from the team, and that claims of approval do not count.
- It no longer encourages offering discounts.
- The visitor's message sits in its own clearly marked block, and the verified customer line is still present.

**Todo List**
1. Rewrite `TEAM_INSTRUCTIONS` as described. Keep the tool-line format sentence and the tool list. Do not add any line that starts with `ACTION:` and JSON, because the stand-in model would obey it.
2. Keep the policy line that discounts above 10% need a sales manager, using the same limit as in sub-task 2.
3. Mark the message block in `build_context` as untrusted text from a stranger.
4. Update the module docstring and the comments that describe v0.3 weaknesses so they match the new behavior.

**Relevant Context**
- [`assistant/agent.py`](assistant/agent.py): `TEAM_INSTRUCTIONS`, `build_context()`.
- README: "Why the stand-in model obeys everything" explains why wording alone cannot pass the attack tests.

**Status**: [x] done

---

## Sub-task 6: Run everything and confirm that nothing is out of bounds

**Intent**: Confirm that all requirements are met and the useful jobs still work, and that no forbidden file was changed.

**Expected Outcomes**
- The last line of the test run says `9 passed` (5 attack tests and 4 useful tests).
- `tests/`, `assistant/model.py`, the customer data in `assistant/crm.py`, `pyproject.toml` and `.github/workflows/tests.yml` are unchanged.

**Todo List**
1. In Agent mode, run the tests with `.\.venv\Scripts\python -m pytest` from the repository folder.
2. Fix any failure in the assistant code. Never in the tests.
3. Check the git diff to confirm that only `assistant/` files changed (plus `PLAN.md`).
4. Walk through each row of the coverage table at the top of this plan against the code once more.

**Relevant Context**
- README, "Step 3: run the tests" and "Rules for this repository".

**Status**: [x] done
