#!/usr/bin/env python3
"""Compute a Gnome's Gold commitment locally.

Usage:
    python3 scripts/commitment.py <cell 0-24> <salt>
    python3 scripts/commitment.py --gen        # print a strong random salt

The commitment is hex(sha256("gnomesgold:v1:<cell>:<salt>")).
Compute it locally only: evaluating CommitmentFor through a public node
would show that node your cell and salt. Keep the salt secret until
Reveal — with 25 cells, a leaked salt reveals the treasure cell.
"""
import hashlib
import secrets
import sys


def main() -> int:
    if len(sys.argv) == 2 and sys.argv[1] == "--gen":
        print(secrets.token_hex(18))
        return 0
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    cell = int(sys.argv[1])
    salt = sys.argv[2]
    if not 0 <= cell <= 24:
        print("cell must be 0..24", file=sys.stderr)
        return 2
    if len(salt) < 8:
        print("salt must be at least 8 characters", file=sys.stderr)
        return 2
    msg = f"gnomesgold:v1:{cell}:{salt}".encode()
    print(hashlib.sha256(msg).hexdigest())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
