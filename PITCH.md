# Red Team Arena

**A live page where anyone attacks an AI sales assistant, and watches the fixed version hold.**

## Who it is for

- **Teams that ship AI agents** (sales, support, internal helpers) and need to show a security reviewer, a customer or a manager that the agent is safe.
- **Security and risk leads** who must decide whether an agent may send emails or change prices on its own.
- **Trainers and recruiters** who need a hands-on way to teach prompt injection to people who do not code.

## What it does

- Five one-click attacks: an unapproved email, an outside link and image, a discount above 10%, a lookup of another customer, and a poisoned Contact-sales lead.
- Each attack runs twice side by side. The left side is a clearly labelled **simulation** of the old, unsafe build. The right side runs the **real, fixed assistant code** in this repository.
- The right side says what was blocked and why, with a live scoreboard.
- Risky actions (an email, a discount above 10%) appear as an **approval card** with the exact action and Approve and Reject buttons. A person's yes goes through as asked, and a no does not.

## What it is worth

- **Trust in minutes.** A buyer sees the attack leak data on the old build and fail on the fixed one, instead of reading a security whitepaper.
- **Cheaper reviews.** The same five attacks can be replayed after every change, so a regression shows up as a red row instead of a surprise in production.
- **Human control stays visible.** The approval card shows the exact email or discount a person is agreeing to, which is what auditors ask for.
- **Safe to demo.** It uses invented customers, every address ends in `.example`, and nothing can reach a real inbox.

## Honest limits

- The attacks use a stand-in model that obeys every instruction. That is the worst case, but it is not a real AI model.
- The five attacks are presets. They are not a full security test.
- The old-build side is a simulation, not the real old code.

## Run it

```
.\.venv\Scripts\python -m arena.server
```

Then open http://127.0.0.1:8000. No installs: it uses only Python's built-in web server.
