"""Generate a synthetic IOTA-Tangle-style DAG and write it to data/tangle.json.

The Tangle is a directed acyclic graph (DAG): each new transaction approves
("references") a couple of earlier transactions called tips. That produces
graph-shaped data that maps naturally onto a Labeled Property Graph in neo4j.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

random.seed(42)  # reproducible output

N_TX = 500          # number of transactions to generate
N_ADDRESSES = 40    # distinct addresses
APPROVALS = 2       # parents each new transaction approves (the Tangle uses 2)
WINDOW = 25         # parents are drawn from the most recent WINDOW transactions


def generate(n_tx: int = N_TX) -> list[dict]:
    addresses = [f"addr_{i:03d}" for i in range(N_ADDRESSES)]

    # genesis transaction approves nothing
    txs = [{"id": "tx_000000", "timestamp": 0, "address": addresses[0],
            "value": 0, "approves": []}]

    for i in range(1, n_tx):
        tx_id = f"tx_{i:06d}"
        # Approve APPROVALS distinct recent transactions (the "tip window"); a
        # transaction nothing approves yet is a tip. Drawing parents from a
        # window -- rather than a single current tip -- is what makes the graph
        # branch into a real DAG instead of collapsing to a straight chain.
        lo = max(0, i - WINDOW)
        candidates = [txs[j]["id"] for j in range(lo, i)]
        approved = random.sample(candidates, min(APPROVALS, len(candidates)))
        txs.append({
            "id": tx_id,
            "timestamp": i,
            "address": random.choice(addresses),
            "value": random.randint(1, 1000),
            "approves": approved,
        })

    return txs


def main() -> None:
    out = Path(__file__).resolve().parent.parent / "data" / "tangle.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    txs = generate()
    out.write_text(json.dumps(txs, indent=2))
    print(f"Wrote {len(txs)} transactions to {out}")


if __name__ == "__main__":
    main()
