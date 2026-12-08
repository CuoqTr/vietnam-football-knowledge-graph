"""Scoped Neo4j storage and retrieval for the versioned 2-hop pilot."""

import os
import re
from collections import Counter
from pathlib import Path

from neo4j import GraphDatabase

from football_graph.chatbot.evidence import DATASET, FULL_CORPUS, load_evidence_graph
from slm_graphrag.corpus.build import ROOT, checksum, read_json, read_jsonl

from .embedding import MODEL_ID, MODEL_SHA256


PILOT_CORPUS = ROOT / "runtime" / "phase2" / "vnfootball_rag_v1_pilot"
VECTOR_INDEX = "rag_chunk_v1_vector"
TEXT_INDEX = "rag_chunk_v1_text"


PATH_QUERY = """
MATCH (a:VNFootballClean {dataset:$dataset,id:$left})
      <-[e1:PLAYED_FOR]-(p:VNFootballClean {dataset:$dataset})
      -[e2:PLAYED_FOR]->(b:VNFootballClean {dataset:$dataset,id:$right})
MATCH (p)<-[:SUBJECT]-(c1:RAGClaimV1 {corpus_id:$corpus,source_dataset:$dataset,review_status:'verified_pilot'})
      -[:OBJECT]->(a)
MATCH (p)<-[:SUBJECT]-(c2:RAGClaimV1 {corpus_id:$corpus,source_dataset:$dataset,review_status:'verified_pilot'})
      -[:OBJECT]->(b)
MATCH (c1)<-[:SUPPORTS]-(s1:RAGChunkV1|RAGFullChunkV1 {corpus_id:$corpus,kind:'infobox'})
      -[:PART_OF_DOCUMENT]->(d1:RAGDocumentV1 {corpus_id:$corpus})
MATCH (c2)<-[:SUPPORTS]-(s2:RAGChunkV1|RAGFullChunkV1 {corpus_id:$corpus,kind:'infobox'})
      -[:PART_OF_DOCUMENT]->(d2:RAGDocumentV1 {corpus_id:$corpus})
WHERE e1.dataset=$dataset AND e2.dataset=$dataset
  AND e1.evidence_status='infobox_source_supported' AND e2.evidence_status='infobox_source_supported'
  AND c1.edge_id=e1.id AND c2.edge_id=e2.id
  AND c1.predicate=type(e1) AND c2.predicate=type(e2)
  AND e1.evidence_url=d1.source_url AND e2.evidence_url=d2.source_url
  AND c1.start_time=coalesce(toString(e1.start_time),'') AND c1.end_time=coalesce(toString(e1.end_time),'')
  AND c2.start_time=coalesce(toString(e2.start_time),'') AND c2.end_time=coalesce(toString(e2.end_time),'')
  AND ($year IS NULL OR (toInteger(c1.start_time)<=$year AND toInteger(c1.end_time)>=$year
                     AND toInteger(c2.start_time)<=$year AND toInteger(c2.end_time)>=$year))
RETURN DISTINCT
  [{edge:{Id:e1.id,Source:p.id,Target:a.id,relation:type(e1),evidence_status:e1.evidence_status,
          start_time:c1.start_time,end_time:c1.end_time},
    source:{id:s1.id,chunk_id:s1.id,document_id:d1.id,title:d1.title,language:d1.language,
            revision_id:d1.revision_id,section:s1.section,kind:s1.kind,text:s1.quote,url:d1.source_url}},
   {edge:{Id:e2.id,Source:p.id,Target:b.id,relation:type(e2),evidence_status:e2.evidence_status,
          start_time:c2.start_time,end_time:c2.end_time},
    source:{id:s2.id,chunk_id:s2.id,document_id:d2.id,title:d2.title,language:d2.language,
            revision_id:d2.revision_id,section:s2.section,kind:s2.kind,text:s2.quote,url:d2.source_url}}] AS pair,
   coalesce($ranks[s1.id],0.0)+coalesce($ranks[s2.id],0.0) AS score
ORDER BY score DESC, pair[0].edge.Source, pair[0].edge.Id, pair[1].edge.Id
LIMIT $limit
"""

TIMELINE_PATTERN = """
MATCH (p:VNFootballClean {dataset:$dataset,entity_type:'Person'})-[e]->
      (a:VNFootballClean {dataset:$dataset,entity_type:'Club'})
WHERE ($person IS NULL OR p.id=$person) AND ($club IS NULL OR a.id=$club)
  AND type(e) IN $roles
WITH [e] AS topology
"""

TEAM_PATTERN = """
MATCH (a:VNFootballClean {dataset:$dataset,id:$club,entity_type:'Club'})
      <-[e1:PLAYED_FOR]-(p:VNFootballClean {dataset:$dataset,entity_type:'Person'})
      -[e2:NATIONAL_TEAM_AFFILIATION]->(t:VNFootballClean {dataset:$dataset,entity_type:'NationalTeam'})
      <-[e3:NATIONAL_TEAM_AFFILIATION]-(q:VNFootballClean {dataset:$dataset,entity_type:'Person'})
WHERE p <> q
WITH [e1,e2,e3] AS topology
"""

PROVEN_PATHS = """
UNWIND range(0,size(topology)-1) AS step
WITH topology,step,topology[step] AS e
WITH topology,step,e,startNode(e) AS p,endNode(e) AS t
MATCH (p)<-[:SUBJECT]-(c:RAGClaimV1 {corpus_id:$corpus,source_dataset:$dataset,review_status:'verified_pilot'})
      -[:OBJECT]->(t)
MATCH (c)<-[:SUPPORTS]-(s:RAGChunkV1|RAGFullChunkV1 {corpus_id:$corpus,kind:'infobox'})
      -[:PART_OF_DOCUMENT]->(d:RAGDocumentV1 {corpus_id:$corpus})
WHERE e.dataset=$dataset AND e.evidence_status='infobox_source_supported'
  AND c.edge_id=e.id AND c.predicate=type(e) AND e.evidence_url=d.source_url
  AND c.start_time=coalesce(toString(e.start_time),'') AND c.end_time=coalesce(toString(e.end_time),'')
  AND ($year IS NULL OR (toInteger(c.start_time)<=$year AND toInteger(c.end_time)>=$year))
WITH topology,step,
     {edge:{Id:e.id,Source:p.id,Target:t.id,relation:type(e),evidence_status:e.evidence_status,
            start_time:c.start_time,end_time:c.end_time},
      source:{id:s.id,chunk_id:s.id,document_id:d.id,title:d.title,language:d.language,
              revision_id:d.revision_id,section:s.section,kind:s.kind,text:s.quote,url:d.source_url}} AS item,
     coalesce($ranks[s.id],0.0) AS rank
ORDER BY step,item.source.id
WITH topology,step,head(collect(item)) AS item,max(rank) AS rank ORDER BY step
WITH topology,collect(item) AS path,sum(rank) AS score
WHERE size(path)=size(topology)
RETURN path ORDER BY score DESC,[item IN path | item.edge.Id] LIMIT $limit
"""


def connect():
    uri = os.getenv("GRAPHRAG_NEO4J_URI", "bolt://127.0.0.1:7688")
    password = os.getenv("GRAPHRAG_NEO4J_PASSWORD")
    auth = (os.getenv("GRAPHRAG_NEO4J_USER", "neo4j"), password) if password else None
    return GraphDatabase.driver(uri, auth=auth, connection_timeout=4, max_transaction_retry_time=0)


def database_name():
    return os.getenv("GRAPHRAG_NEO4J_DATABASE", "neo4j")


def corpus_payload(corpus: Path, embedder):
    verified_graph = load_evidence_graph(corpus)
    manifest = read_json(corpus / "manifest.json")
    documents = [{
        "id": doc["id"], "title": doc["title"], "language": doc["language"], "page_id": doc["page_id"],
        "revision_id": doc["revision_id"], "source_url": doc["source_url"], "content_sha256": doc["content_sha256"],
        "retrieved_at": doc["retrieved_at"], "license": doc["licensing"]["default_text_license"],
        "license_url": doc["licensing"]["license_url"],
    } for doc in read_jsonl(corpus / "documents.jsonl")]
    chunks = []
    for chunk in read_jsonl(corpus / "chunks.jsonl"):
        chunks.append({
            "id": chunk["id"], "document_id": chunk["document_id"], "position": chunk["position"],
            "section": chunk["section"], "kind": chunk["kind"], "text": chunk["text"],
            "quote": "\n".join(field["raw_quote"] for field in chunk.get("fields", ())),
            "normalized_start": chunk["normalized_span"]["start"], "normalized_end": chunk["normalized_span"]["end"],
            "embedding": embedder.encode(chunk["embedding_prefix"] + chunk["text"]),
            "embedding_model": MODEL_ID, "embedding_sha256": MODEL_SHA256,
            "chunking_version": manifest["chunking"]["version"],
        })
    proofs = []
    for edge, source in verified_graph.verified:
        proofs.append({
            "id": edge["Id"], "edge_id": edge["Id"], "source_dataset": DATASET,
            "subject_id": edge["Source"], "object_id": edge["Target"], "predicate": edge["relation"],
            "source_url": source["url"], "chunk_id": source["chunk_id"],
            "start_time": edge["start_time"], "end_time": edge["end_time"], "review_status": "verified_pilot",
        })
    by_position = {(row["document_id"], row["position"]): row["id"] for row in chunks}
    adjacent = [
        {"left": row["id"], "right": next_id} for row in chunks
        if (next_id := by_position.get((row["document_id"], row["position"] + 1)))
    ]
    return manifest["corpus_id"], documents, chunks, proofs, adjacent


def install_records(tx, corpus, fingerprint, documents, chunks, proofs, adjacent, chunk_label):
    bound = tx.run("""
        MATCH (r:RAGCorpusV1 {id:$corpus}) RETURN r.manifest_sha256 AS fingerprint
    """, corpus=corpus).single()
    if bound and bound["fingerprint"] != fingerprint:
        raise ValueError("This corpus ID is already installed with a different manifest")
    tx.run("""
        UNWIND $rows AS row
        MERGE (d:RAGDocumentV1 {corpus_id:$corpus,id:row.id})
        SET d += row
    """, rows=documents, corpus=corpus).consume()
    tx.run(f"""
        UNWIND $rows AS row
        MATCH (d:RAGDocumentV1 {{corpus_id:$corpus,id:row.document_id}})
        MERGE (s:{chunk_label} {{corpus_id:$corpus,id:row.id}})
        SET s += row
        MERGE (s)-[:PART_OF_DOCUMENT]->(d)
    """, rows=chunks, corpus=corpus).consume()
    tx.run(f"""
        UNWIND $rows AS row
        MATCH (s:{chunk_label} {{corpus_id:$corpus,id:row.left}}), (t:{chunk_label} {{corpus_id:$corpus,id:row.right}})
        MERGE (s)-[:NEXT_CHUNK]->(t)
    """, rows=adjacent, corpus=corpus).consume()
    linked = tx.run(f"""
        UNWIND $rows AS row
        MATCH (p:VNFootballClean {{dataset:$dataset,id:row.subject_id}})
              -[e {{dataset:$dataset,id:row.edge_id}}]->
              (t:VNFootballClean {{dataset:$dataset,id:row.object_id}})
        MATCH (s:{chunk_label} {{corpus_id:$corpus,id:row.chunk_id}})
              -[:PART_OF_DOCUMENT]->(d:RAGDocumentV1 {{corpus_id:$corpus,source_url:row.source_url}})
        WHERE type(e)=row.predicate AND e.evidence_status='infobox_source_supported' AND e.evidence_url=d.source_url
          AND coalesce(toString(e.start_time),'')=row.start_time AND coalesce(toString(e.end_time),'')=row.end_time
        MERGE (c:RAGClaimV1 {{corpus_id:$corpus,id:row.id}})
        SET c += row
        MERGE (c)-[:SUBJECT]->(p)
        MERGE (c)-[:OBJECT]->(t)
        MERGE (s)-[:SUPPORTS]->(c)
        MERGE (s)-[:MENTIONS]->(p)
        MERGE (s)-[:MENTIONS]->(t)
        RETURN count(c) AS count
    """, rows=proofs, dataset=DATASET, corpus=corpus).single(strict=True)["count"]
    if linked != len(proofs):
        raise ValueError(f"Only {linked}/{len(proofs)} pilot claims match the Neo4j baseline")
    tx.run("""
        MERGE (r:RAGCorpusV1 {id:$corpus})
        SET r.manifest_sha256=$fingerprint,r.dataset=$dataset
    """, corpus=corpus, fingerprint=fingerprint, dataset=DATASET).consume()


class Neo4jEvidenceStore:
    def __init__(self, driver, database, corpus):
        self.driver = driver
        self.database = database
        self.corpus = corpus
        if corpus == FULL_CORPUS.name:
            self.chunk_label = "RAGFullChunkV1"
            self.vector_index = "rag_full_chunk_v1_vector"
            self.text_index = "rag_full_chunk_v1_text"
        else:
            self.chunk_label = "RAGChunkV1"
            self.vector_index = VECTOR_INDEX
            self.text_index = TEXT_INDEX

    def read(self, query, **parameters):
        with self.driver.session(database=self.database) as session:
            return session.execute_read(lambda tx: tx.run(query, **parameters).data())

    def import_corpus(self, path, embedder):
        corpus, documents, chunks, proofs, adjacent = corpus_payload(path, embedder)
        if corpus != self.corpus:
            raise ValueError("Corpus ID differs from the selected namespace")
        constraints = ("RAGDocumentV1", self.chunk_label, "RAGClaimV1")
        with self.driver.session(database=self.database) as session:
            session.run("CREATE CONSTRAINT rag_corpus_v1 IF NOT EXISTS FOR (r:RAGCorpusV1) REQUIRE r.id IS UNIQUE").consume()
            for label in constraints:
                session.run(
                    f"CREATE CONSTRAINT {label}_unique IF NOT EXISTS FOR (n:{label}) "
                    "REQUIRE (n.corpus_id,n.id) IS UNIQUE"
                ).consume()
            session.execute_write(
                install_records, corpus, checksum(path / "manifest.json"), documents, chunks, proofs, adjacent,
                self.chunk_label,
            )
            session.run(f"""
                CREATE VECTOR INDEX {self.vector_index} IF NOT EXISTS FOR (n:{self.chunk_label}) ON (n.embedding)
                OPTIONS {{indexConfig: {{`vector.dimensions`:768,`vector.similarity_function`:'cosine'}}}}
            """).consume()
            session.run(f"CREATE FULLTEXT INDEX {self.text_index} IF NOT EXISTS FOR (n:{self.chunk_label}) ON EACH [n.text]").consume()
            for name in (self.vector_index, self.text_index):
                session.run("CALL db.awaitIndex($name, 60)", name=name).consume()
        return self.check(checksum(path / "manifest.json"))

    def check(self, fingerprint):
        records = self.read("""
            MATCH (r:RAGCorpusV1 {id:$corpus,manifest_sha256:$fingerprint,dataset:$dataset})
            RETURN COUNT { MATCH (:RAGDocumentV1 {corpus_id:$corpus}) } AS documents,
                   COUNT { MATCH (:RAGChunkV1|RAGFullChunkV1 {corpus_id:$corpus}) } AS chunks,
                   COUNT { MATCH (:RAGClaimV1 {corpus_id:$corpus,review_status:'verified_pilot'}) } AS verified_claims,
                   COUNT { MATCH (:VNFootballClean {dataset:$dataset}) } AS baseline_nodes,
                   COUNT { MATCH ()-[e {dataset:$dataset}]->() } AS baseline_edges
        """, corpus=self.corpus, fingerprint=fingerprint, dataset=DATASET)
        indexes = [self.vector_index, self.text_index]
        state = self.read("SHOW INDEXES YIELD name,state WHERE name IN $names RETURN name,state", names=indexes)
        if not records or not records[0]["verified_claims"] or {r["name"] for r in state if r["state"] == "ONLINE"} != set(indexes):
            raise ValueError("Neo4j GraphRAG corpus is unavailable or its indexes are not online")
        return {**records[0], "indexes": {r["name"]: r["state"] for r in state}, "corpus_id": self.corpus}

    def hybrid(self, vector, club_names, limit=12):
        terms = " OR ".join(
            '"' + " ".join(words) + '"' for name in club_names if (words := re.findall(r"\w+", name))
        )
        vector_hits = self.read("""
            CALL db.index.vector.queryNodes($index,$limit,$vector) YIELD node,score
            WHERE node.corpus_id=$corpus
            RETURN node.id AS id,score ORDER BY score DESC,id
        """, index=self.vector_index, limit=limit, vector=vector, corpus=self.corpus)
        text_hits = self.read("""
            CALL db.index.fulltext.queryNodes($index,$terms,{limit:$limit}) YIELD node,score
            WHERE node.corpus_id=$corpus
            RETURN node.id AS id,score ORDER BY score DESC,id
        """, index=self.text_index, terms=terms, limit=limit, corpus=self.corpus) if terms else []
        ranks = Counter()
        for hits in (vector_hits, text_hits):
            for position, hit in enumerate(hits, 1):
                ranks[hit["id"]] += 1.0 / (60 + position)
        return dict(ranks), vector_hits, text_hits

    def pairs(self, left, right, year, ranks, limit):
        for row in self.read(
            PATH_QUERY, dataset=DATASET, corpus=self.corpus, left=left, right=right, year=year,
            ranks=ranks, limit=limit,
        ):
            yield tuple((item["edge"], item["source"]) for item in row["pair"])

    def proven_paths(self, pattern, year, ranks, limit, **anchors):
        for row in self.read(
            pattern + PROVEN_PATHS, dataset=DATASET, corpus=self.corpus, year=year,
            ranks=ranks, limit=limit, **anchors,
        ):
            yield tuple((item["edge"], item["source"]) for item in row["path"])
