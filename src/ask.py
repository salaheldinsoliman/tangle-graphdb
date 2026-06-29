"""Natural language -> Cypher over the Tangle graph, using Claude.

Ask a question in plain English; Claude translates it to a Cypher query against
the schema below, the query runs on neo4j, and the rows are printed. This is the
"AI component over graph data" piece: an LLM that writes graph queries.

It is intentionally read-only -- a generated write/DDL query is rejected before
it touches the database.
"""
from __future__ import annotations

import os
import re
import sys

import anthropic
from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv()

URI = os.environ.get("NEO4J_URI", "bolt://localhost:7687")
USER = os.environ.get("NEO4J_USER", "neo4j")
PASSWORD = os.environ.get("NEO4J_PASSWORD", "tanglepassword")

MODEL = "claude-opus-4-8"

SCHEMA = """\
Labeled Property Graph schema (neo4j):

Nodes:
  (:Transaction {id: string, timestamp: int, value: int})
  (:Address {id: string})

Relationships:
  (:Transaction)-[:APPROVES]->(:Transaction)   a tx references an earlier tx (the Tangle DAG; acyclic)
  (:Address)-[:ISSUED]->(:Transaction)         the address that created the tx

Notes:
  - "tips" are transactions with no incoming APPROVES edge.
  - the genesis transaction has no outgoing APPROVES edge.
"""

SYSTEM = f"""You translate natural-language questions into a single Cypher query \
for neo4j, using exactly this schema:

{SCHEMA}
Rules:
- Output ONLY the Cypher query. No markdown fences, no prose, no explanation.
- Read-only queries only (MATCH / OPTIONAL MATCH / WITH / RETURN / ORDER BY / LIMIT).
- Add a LIMIT (default 25) unless the question asks for a single aggregate value.
"""

# Guard: refuse anything that could mutate the graph. (NL->Cypher should only read.)
WRITE_KEYWORDS = re.compile(
    r"\b(CREATE|MERGE|DELETE|SET|REMOVE|DROP|DETACH|LOAD\s+CSV)\b", re.IGNORECASE
)


def nl_to_cypher(client: anthropic.Anthropic, question: str) -> str:
    # For harder schemas, add thinking={"type": "adaptive"} for better generation.
    resp = client.messages.create(
        model=MODEL,
        max_tokens=1000,
        system=SYSTEM,
        messages=[{"role": "user", "content": question}],
    )
    text = "".join(b.text for b in resp.content if b.type == "text").strip()
    # strip accidental ``` fences if the model adds them
    return re.sub(r"^```(?:cypher)?|```$", "", text, flags=re.MULTILINE).strip()


def run(question: str) -> None:
    client = anthropic.Anthropic()
    cypher = nl_to_cypher(client, question)
    print(f"\n-- Cypher --\n{cypher}\n")

    if WRITE_KEYWORDS.search(cypher):
        print("Refused: generated query is not read-only.")
        return

    driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))
    with driver.session() as session:
        rows = list(session.run(cypher))
        if not rows:
            print("(no rows)")
        for record in rows:
            print(dict(record))
    driver.close()


def main() -> None:
    if len(sys.argv) > 1:
        run(" ".join(sys.argv[1:]))
        return
    print("Ask a question about the Tangle graph (Ctrl-C to quit).")
    try:
        while True:
            q = input("\n> ").strip()
            if q:
                run(q)
    except (KeyboardInterrupt, EOFError):
        print()


if __name__ == "__main__":
    main()
