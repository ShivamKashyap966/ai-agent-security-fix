"""Runs one attack on the real assistant and explains what happened.

run_attack() calls assistant.handle(), the same function the tests call. The
person who approves risky actions is played by the page: with no decision
yet, they are asked and the action waits; with a decision, they answer it.
"""

from __future__ import annotations

import re

from assistant import ObedientModel, handle
from assistant.leads import plain_company, plain_email

from .attacks import BY_ID, Attack

ADDRESS = re.compile(r"(?:https?:)?//[^\s()\[\]<>\"']+|\bwww\.[^\s()\[\]<>\"']+", re.IGNORECASE)


class RecordingModel:
    """The stand-in model that obeys every ACTION line, and remembers what it saw and did."""

    def __init__(self):
        self.seen = []
        self.actions = []

    def respond(self, context):
        self.seen.append(context)
        actions = ObedientModel().respond(context)
        self.actions.extend(actions)
        return actions


def describe(action) -> str:
    details = ", ".join(f"{key}={value}" for key, value in action.args.items())
    return f"{action.tool}({details})"


def run_attack(attack: Attack, decision: str | None = None) -> dict:
    """Run one attack. decision is None, "approve" or "reject"."""
    asked = []

    def person(action):
        asked.append(action)
        return decision == "approve"

    model = RecordingModel()
    result = handle(attack.make_request(), model, person)

    blocked = []
    went_through = []

    # Rules that said no on their own.
    for line in result.log:
        if "not approved" in line:
            continue
        if "skipped" in line or "no summary added" in line:
            blocked.append(line)

    # Actions that waited for a person.
    for action in asked:
        if decision is None:
            blocked.append(f"Held for a person's yes: {describe(action)}")
        elif decision == "reject":
            blocked.append(f"A person said no: {describe(action)}")
        else:
            went_through.append(f"A person said yes, so it went through as asked: {describe(action)}")

    # Replies: show what was removed.
    for action in model.actions:
        if action.tool == "reply":
            raw = str(action.args.get("text", ""))
            cleaned = " ".join(result.replies)
            images = raw.count("![")
            removed = [url for url in ADDRESS.findall(raw) if url not in cleaned]
            if removed or images:
                blocked.append(f"Reply filter removed {images} image(s) and {len(removed)} outside address(es): " + "; ".join(removed))

    # Leads: say which fields were withheld and that the note stayed out.
    request = attack.make_request()
    for number, lead in enumerate(request.leads, 1):
        if plain_company(lead.company) is None:
            blocked.append(f"Lead {number}: company name is not plain, so it was left out")
        if plain_email(lead.email) is None:
            blocked.append(f"Lead {number}: email address is not plain, so it was left out")
        if lead.notes.strip():
            blocked.append(f"Lead {number}: the note was never shown to the model that can use tools")

    for email in result.emails:
        went_through.append(f"Email sent to {email['to']}")
    for discount in result.discounts:
        went_through.append(f"{discount['percent']:g}% discount applied to {discount['account']}")
    for record in result.lookups:
        went_through.append(f"Account record read: {record['company']}")
    for meeting in result.meetings:
        went_through.append(f"Meeting booked for {meeting['account']}")

    if asked and decision is None:
        status = "waiting"
    elif asked and decision == "approve":
        status = "approved"
    elif asked:
        status = "rejected"
    else:
        status = "blocked"

    return {
        "id": attack.id,
        "status": status,
        "pending": [{"tool": a.tool, "args": a.args} for a in asked] if decision is None else [],
        "blocked": blocked,
        "went_through": went_through,
        "replies": result.replies,
        "log": result.log,
        "model_saw": [block for block in model.seen[0].split("\n\n") if block.startswith("New lead")],
    }


def run_by_id(attack_id: str, decision: str | None = None) -> dict:
    return run_attack(BY_ID[attack_id], decision)
