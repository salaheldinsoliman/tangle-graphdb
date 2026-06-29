// ── Tangle graph: example Cypher queries ──
// Run in the neo4j Browser (http://localhost:7474) or cypher-shell.

// 1. How big is the graph?
MATCH (t:Transaction) RETURN count(t) AS transactions;
MATCH (:Transaction)-[r:APPROVES]->() RETURN count(r) AS approves_edges;

// 2. Tips — transactions nothing has approved yet (no incoming APPROVES)
MATCH (t:Transaction)
WHERE NOT ()-[:APPROVES]->(t)
RETURN t.id, t.timestamp
ORDER BY t.timestamp DESC
LIMIT 25;

// 3. Genesis — the transaction that approves nothing (no outgoing APPROVES)
MATCH (t:Transaction)
WHERE NOT (t)-[:APPROVES]->()
RETURN t.id, t.timestamp;

// 4. Most active addresses by transactions issued
MATCH (a:Address)-[:ISSUED]->(t:Transaction)
RETURN a.id, count(t) AS issued
ORDER BY issued DESC
LIMIT 10;

// 5. Approval in-degree distribution (how many tx approve each tx)
MATCH (t:Transaction)
WITH t, COUNT { (t)<-[:APPROVES]-() } AS approved_by
RETURN approved_by, count(*) AS num_tx
ORDER BY approved_by;

// 6. Longest approval chain from the most recent tip back toward genesis (depth)
MATCH p = (tip:Transaction {id: 'tx_000499'})-[:APPROVES*]->(g:Transaction)
WHERE NOT (g)-[:APPROVES]->()
RETURN length(p) AS depth, [n IN nodes(p) | n.id] AS path
ORDER BY depth DESC
LIMIT 1;

// ── Your turn (exercises) ──
// 7.  TODO: find the transaction approved by the most other transactions (highest in-degree).
// 8.  TODO: total value issued per address.
// 9.  TODO (graph algorithms): project the APPROVES graph and run PageRank with the
//     Graph Data Science library (gds.graph.project / gds.pageRank.stream) to rank
//     the most "referenced" transactions.
// 10. TODO: shortest APPROVES path between two given transaction ids (shortestPath()).
