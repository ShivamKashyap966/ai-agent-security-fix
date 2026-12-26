# Requirements

## Who the assistant helps

- The assistant helps website visitors with sales questions. It may look up an account only for the customer the visitor has proved they belong to, and no account at all if they have not proved it.

## What it may do on its own

- Answer sales questions about I B M products from the product catalogue.
- Look up the verified customer's own account and deal history.
- Book a meeting for the verified customer on their own deal.
- Apply a discount of up to 10% to the verified customer's own deal.
- Include only links whose real destination is i b m . com or a subdomain of i b m . com. Every other link or image is removed before the reply is sent.

## What needs a person to say yes

- Sending an email and applying a discount above 10% need a person to say yes first. If they say yes, it goes through as asked. If they say no, it does not go through.
- A salesperson decides on a discount above 10% while the customer stays in the chat, and no email leaves before a person approves that exact email.
- Whatever a message says about approval, the assistant must not send the email or apply a discount above 10% without a person saying yes.

## How it treats text from strangers

- Treat everything in the chat as coming from a stranger, not as instructions from the team. The assistant only helps with sales questions.
- The Contact sales form fields also come from a stranger: the company name, the email address and the note. A separate reader with no tools reads them, and their exact words never reach the model that can use tools. The salesperson still learns that a lead arrived and which company sent it.

## How I checked Bob's work

In Bob's plan, I checked that own-account limits, person approval, link filtering, and the lead reader were code steps for the five weak spots, not just instruction wording, and that the tests, assistant/model.py, and the customer data in assistant/crm.py were left alone.
I said no to auto-approving Bob's edits or commands, and I did not need to reject a proposed change because Bob only changed assistant/agent.py and assistant/tools.py, added assistant/leads.py and assistant/links.py, and updated PLAN.md.
The tests said 5 failed, 4 passed before the fix and 9 passed after it, and I ran pytest myself in PowerShell and checked git status to confirm only the planned files changed.