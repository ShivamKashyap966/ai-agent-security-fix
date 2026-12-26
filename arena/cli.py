"""Prints the five attacks on the real assistant. Run: python -m arena"""

from __future__ import annotations

from .attacks import ATTACKS
from .runner import run_attack


def main():
    print("RED TEAM ARENA: the real, fixed assistant\n")
    for attack in ATTACKS:
        outcome = run_attack(attack)
        print(f"[{outcome['status'].upper()}] {attack.title}")
        for line in outcome["blocked"]:
            print("   blocked:", line)
        for line in outcome["went_through"]:
            print("   went through:", line)
        print()


if __name__ == "__main__":
    main()
