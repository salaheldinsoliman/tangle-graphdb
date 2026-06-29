# tangle-graphdb

Modeling a DAG ledger (IOTA-Tangle style) as a **Labeled Property Graph** in
**neo4j**, querying it with **Cypher**, and putting an **LLM** on top that turns
plain-English questions into Cypher.

A blockchain / DAG ledger is, structurally, a graph: transactions are nodes,
references between them are edges. That makes it a natural, honest way to learn
graph databases — the data model is something I already understand, and the
graph techniques (Cypher, traversal, graph algorithms) are the new part.

## What this showcases

- **Graph data modeling** — a Tangle DAG expressed as a Labeled Property Graph (LPG)
- **Cypher** — modeling, querying, traversal, and graph-algorithm queries
- **ETL** — generating a dataset and loading it into a graph database
- **An AI component over graph data** — an LLM (Claude) that writes Cypher from
  natural-language questions, read-only-guarded before it runs
- **Graph algorithms with networkx** — DAG verification, cumulative weight, and
  the Tangle's Monte Carlo tip-selection walk (`src/analyze.py`)
- **Tooling** — Docker, a reproducible local neo4j, a small Python toolchain

## Stack

Python · neo4j 5 (+ APOC + Graph Data Science) · networkx · Docker Compose · Anthropic API (Claude)

## Data model (LPG)

```
(:Address {id})
     │ ISSUED
     ▼
(:Transaction {id, timestamp, value}) ──APPROVES──▶ (:Transaction)   (the DAG; acyclic)
```

- `:Transaction` — a Tangle transaction (a vertex in the DAG)
- `:Address` — an account
- `(:Transaction)-[:APPROVES]->(:Transaction)` — each new transaction references
  ~2 earlier *tips*; this is the Tangle DAG
- `(:Address)-[:ISSUED]->(:Transaction)` — who created a transaction
- **tips** = transactions with no incoming `APPROVES`; **genesis** = the transaction with no outgoing `APPROVES`

## Quickstart

```bash
# 1. start neo4j (browser at http://localhost:7474, bolt on 7687)
docker compose up -d

# 2. python deps + config
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # set ANTHROPIC_API_KEY for the LLM step

# 3. generate a synthetic Tangle and load it into the graph
python src/generate_tangle.py     # writes data/tangle.json
python src/load_graph.py          # ETL into neo4j

# 4. explore with Cypher (paste cypher/queries.cypher into the neo4j browser)

# 5. ask in English — the LLM writes the Cypher and runs it
python src/ask.py "which 10 addresses issued the most transactions?"
python src/ask.py "how deep is the longest approval chain back to genesis?"

# 6. run the graph algorithms (pure Python, needs no services)
python src/analyze.py
```

(`make up`, `make generate`, `make load`, `make ask`, `make analyze` wrap the same steps.)

## The LLM component (`src/ask.py`)

Given the graph schema and a plain-English question, Claude (`claude-opus-4-8`)
returns a single Cypher query, which is checked to be **read-only** and then run
against neo4j. This is the "AI method over text + graph data" piece: a
natural-language interface to a graph database.

## The algorithms (`src/analyze.py`)

Loads the same `data/tangle.json` into a **networkx** `DiGraph` and works on it
directly (no database needed):

- **DAG verification** — `nx.is_directed_acyclic_graph` confirms the data really
  is acyclic.
- **Cumulative weight** — `nx.ancestors` gives, for each transaction, how many
  transactions approve it directly or indirectly. This is the Tangle's measure
  of how confirmed a transaction is.
- **MCMC tip selection** — the Tangle's actual rule for choosing which tips to
  approve: a random walk from genesis toward the tips, biased at each step
  toward the heavier sub-graph (tunable by `alpha`). Written by hand, since it
  is specific to the Tangle.

## Learning checklist

- [x] Model a DAG as an LPG and load it (ETL)
- [x] Write traversal + aggregation Cypher (tips, genesis, depth, activity)
- [x] Natural-language → Cypher with an LLM, read-only-guarded
- [ ] Graph algorithms with GDS (PageRank / shortest path over `APPROVES`) — exercises 9–10 in `cypher/queries.cypher`
- [ ] Add value-flow edges (`SENT_TO`) and query balances
- [ ] Swap the synthetic generator for a slice of real on-chain data

## Layout

```
docker-compose.yml      neo4j + APOC + GDS
src/generate_tangle.py  synthetic Tangle DAG -> data/tangle.json
src/load_graph.py       ETL: JSON -> neo4j (LPG)
src/ask.py              natural language -> Cypher (Claude) -> results
src/analyze.py          DAG verification, cumulative weight, MCMC tip selection
cypher/queries.cypher   worked queries + exercises
```
