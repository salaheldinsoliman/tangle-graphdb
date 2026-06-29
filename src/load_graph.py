"""ETL: load the generated Tangle DAG into neo4j as a Labeled Property Graph.

Model
-----
(:Transaction {id, timestamp, value})         a Tangle transaction (a DAG vertex)
(:Address {id})                               an account
(:Transaction)-[:APPROVES]->(:Transaction)    DAG edge: a tx references an earlier tip
(:Address)-[:ISSUED]->(:Transaction)          who created the transaction
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv()

URI = os.environ.get("NEO4J_URI", "bolt://localhost:7687")
USER = os.environ.get("NEO4J_USER", "neo4j")
PASSWORD = os.environ.get("NEO4J_PASSWORD", "tanglepassword")

CONSTRAINTS = [
    "CREATE CONSTRAINT tx_id IF NOT EXISTS FOR (t:Transaction) REQUIRE t.id IS UNIQUE",
    "CREATE CONSTRAINT addr_id IF NOT EXISTS FOR (a:Address) REQUIRE a.id IS UNIQUE",
]

LOAD = """
UNWIND $batch AS tx
MERGE (t:Transaction {id: tx.id})
  SET t.timestamp = tx.timestamp, t.value = tx.value
MERGE (a:Address {id: tx.address})
MERGE (a)-[:ISSUED]->(t)
WITH t, tx
UNWIND tx.approves AS approved_id
MERGE (p:Transaction {id: approved_id})
MERGE (t)-[:APPROVES]->(p)
"""


def main() -> None:
    data = Path(__file__).resolve().parent.parent / "data" / "tangle.json"
    txs = json.loads(data.read_text())

    driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))
    with driver.session() as session:
        for c in CONSTRAINTS:
            session.run(c)

        batch_size = 500
        for i in range(0, len(txs), batch_size):
            session.run(LOAD, batch=txs[i:i + batch_size])

        n_tx = session.run("MATCH (t:Transaction) RETURN count(t) AS n").single()["n"]
        n_edges = session.run(
            "MATCH (:Transaction)-[r:APPROVES]->() RETURN count(r) AS n"
        ).single()["n"]
        print(f"Loaded {n_tx} transactions and {n_edges} APPROVES edges")

    driver.close()


if __name__ == "__main__":
    main()
