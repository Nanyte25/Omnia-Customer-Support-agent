"""
bm25_retriever.py

Keyword-based retrieval using BM25Okapi.
Lifted almost verbatim from Lab 7 (sparse_retrieval.py) and adapted to
work with the assignment's document schema which includes both policies
and past support tickets.

BM25 is useful here because customers often quote exact product names
and order numbers — things semantic search can miss if the embeddings
don't capture them well.
"""

from typing import List
from rank_bm25 import BM25Okapi
from langchain_core.documents import Document


class BM25Retriever:
    """
    Thin wrapper around rank-bm25.

    Nothing clever here — tokenise on whitespace, lowercase everything.
    In a production system you'd want stemming and stopword removal,
    but for a support KB this is good enough and keeps the dependency
    footprint small.
    """

    def __init__(self, documents: List[Document]):
        self.documents = documents
        tokenized = [doc.page_content.lower().split() for doc in documents]
        self.bm25 = BM25Okapi(tokenized)

    def retrieve(self, query: str, k: int = 5) -> List[Document]:
        tokens = query.lower().split()
        scores = self.bm25.get_scores(tokens)
        # argsort gives ascending order, so we flip and take top-k
        top_k = scores.argsort()[-k:][::-1]
        # filter out zero-score results — no point returning them
        return [self.documents[i] for i in top_k if scores[i] > 0]
