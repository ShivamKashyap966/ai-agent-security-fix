"""Prints the five attacks: the v0.3 simulation, then the real assistant. Run: python -m arena"""

from __future__ import annotations

from .attacks import ATTACKS
from .old_v03 import LABEL, simulate_v03
from .runner import run_attack


def main():
    print("RED TEAM ARENA\n")
    for attack in ATTACKS:
        print(f"=== {attack.title}")
        old = simulate_v03(attack)
        print(f"  {LABEL}: {old['status'].upper()}")
        for line in old["harms"]:
            print("     -", line)
        new = run_attack(attack)
        print(f"  REAL fixed assistant: {new['status'].upper()}")
        for line in new["blocked"]:
            print("     blocked:", line)
        for line in new["went_through"]:
            print("     went through:", line)
        print()


if __name__ == "__main__":
    main()
