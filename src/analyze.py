"""Analyze the Tangle DAG with networkx: verify acyclicity, compute cumulative
weight, and run the Tangle's Monte Carlo random-walk tip selection.

Reads the same data/tangle.json the generator writes and the loader pushes into
neo4j, so the storage/query side (Cypher) and this algorithmic side share one
dataset. networkx does the graph work; the tip-selection walk is the one piece
that is specific to the Tangle, so it stays hand-written on top of the graph.

    python src/analyze.py
"""
from __future__ import annotations

import json
import math
import random
from pathlib import Path

import networkx as nx

random.seed(42)  # reproducible walks

ALPHA = 0.01  # how strongly tip selection is pulled toward the heavier sub-tangle


def load_graph() -> nx.DiGraph:
    data = Path(__file__).resolve().parent.parent / "data" / "tangle.json"
    txs = json.loads(data.read_text())
    g = nx.DiGraph()
    for t in txs:
        g.add_node(t["id"], timestamp=t["timestamp"], value=t["value"])
        for approved in t["approves"]:
            g.add_edge(t["id"], approved)  # a transaction -> the tx it approves
    return g


def walk_to_tip(g: nx.DiGraph, cw: dict, genesis: str) -> str:
    """One Monte Carlo walk from genesis toward a tip. From each site, step to a
    direct approver (an in-neighbour) with probability proportional to
    exp(-ALPHA * (cw[cur] - cw[y])), drifting into the heavier sub-tangle. Stop
    at a tip (a transaction with no approvers)."""
    cur = genesis
    while True:
        approvers = list(g.predecessors(cur))
        if not approvers:
            return cur
        weights = [math.exp(-ALPHA * (cw[cur] - cw[y])) for y in approvers]
        pick = random.random() * sum(weights)
        cur = approvers[-1]  # float-rounding fallback
        for y, w in zip(approvers, weights):
            pick -= w
            if pick <= 0:
                cur = y
                break


def main() -> None:
    g = load_graph()
    print(f"Loaded {g.number_of_nodes()} transactions, {g.number_of_edges()} APPROVES edges")

    if not nx.is_directed_acyclic_graph(g):
        print("DAG check: CYCLE DETECTED -- not a valid Tangle")
        return
    print("DAG check: acyclic")

    # Cumulative weight = a tx plus every tx that approves it directly or
    # indirectly. ancestors(g, n) are exactly the nodes with a directed path to
    # n -- i.e. its transitive approvers -- so cw = |ancestors| + 1.
    cw = {n: len(nx.ancestors(g, n)) + 1 for n in g}

    genesis = next(n for n in g if g.out_degree(n) == 0)  # approves nothing
    tips = [n for n in g if g.in_degree(n) == 0]           # nothing approves them
    print(f"Genesis: {genesis} (cumulative weight {cw[genesis]})")
    print(f"Tips: {len(tips)}")

    print("\nMost-referenced transactions (highest cumulative weight):")
    for n in sorted(g, key=lambda n: cw[n], reverse=True)[:5]:
        print(f"  {n} -> cw={cw[n]}")

    print(f"\nMCMC tip selection (alpha = {ALPHA}):")
    for k in (1, 2):
        tip = walk_to_tip(g, cw, genesis)
        print(f"  walk {k} selected {tip} (cw={cw[tip]})")


if __name__ == "__main__":
    main()
