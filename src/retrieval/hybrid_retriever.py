"""
hybrid_retriever.py

Combines dense (vector) and sparse (BM25) retrieval using Reciprocal Rank
Fusion — exactly as shown in Lab 7's hybrid_retriever.py.

The assignment requires me to justify the hybrid approach I have taken below:
- Semantic search handles "I want to send something back" → returns policy
- BM25 handles "order ORD-48291" or "SAVE10 code" uses an exact matches
- RRF merges both ranked lists without needing a tuned weight parameters, best of both worlds.

Deduplication by document_id is applied after fusion — without it, multiple
chunks from the same document eat retrieval slots and hurt recall.
"""

from collections import defaultdict
from typing import List, Tuple

from langchain_core.documents import Document

from .bm25_retriever import BM25Retriever
from .vectorstore import build_documents, get_vectorstore


def reciprocal_rank_fusion(result_lists: List[List[Document]], k: int = 60) -> List[Document]:
    scores: dict = defaultdict(float)
    objects: dict = {}
    for results in result_lists:
        for rank, doc in enumerate(results, start=1):
            uid = doc.page_content
            scores[uid] += 1.0 / (k + rank)
            objects.setdefault(uid, doc)
    ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    return [objects[uid] for uid, _ in ranked]


class HybridRetriever:
    def __init__(self, embeddings, k_dense: int = 4, k_sparse: int = 4):
        all_docs = build_documents()
        self.bm25 = BM25Retriever(all_docs)
        self.vectorstore = get_vectorstore(embeddings)
        self.k_dense = k_dense
        self.k_sparse = k_sparse

    def _deduplicate(self, docs: List[Document]) -> List[Document]:
        """One chunk per document_id — prevents same doc filling multiple slots."""
        seen = set()
        out = []
        for doc in docs:
            did = doc.metadata.get("document_id", doc.page_content[:50])
            if did not in seen:
                seen.add(did)
                out.append(doc)
        return out

    def _deduplicate_scored(self, pairs: List[Tuple]) -> List[Tuple]:
        seen = set()
        out = []
        for doc, score in pairs:
            did = doc.metadata.get("document_id", doc.page_content[:50])
            if did not in seen:
                seen.add(did)
                out.append((doc, score))
        return out

    def retrieve(self, query: str, top_k: int = 5) -> List[Document]:
        # fetch more than needed before dedup to avoid running short
        dense = self.vectorstore.similarity_search(query, k=self.k_dense * 2)
        sparse = self.bm25.retrieve(query, k=self.k_sparse * 2)
        merged = reciprocal_rank_fusion([dense, sparse])
        return self._deduplicate(merged)[:top_k]

    def retrieve_with_scores(self, query: str, top_k: int = 5) -> List[Tuple]:
        all_docs = {}
        scores: dict = defaultdict(float)

        dense = self.vectorstore.similarity_search(query, k=self.k_dense * 2)
        sparse = self.bm25.retrieve(query, k=self.k_sparse * 2)

        for result_list in [dense, sparse]:
            for rank, doc in enumerate(result_list, start=1):
                uid = doc.page_content
                scores[uid] += 1.0 / (60 + rank)
                all_docs.setdefault(uid, doc)

        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        pairs = [(all_docs[uid], score) for uid, score in ranked]
        return self._deduplicate_scored(pairs)[:top_k]
