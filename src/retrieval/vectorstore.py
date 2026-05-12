import json
from pathlib import Path
from typing import List

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

DATA_DIR   = Path(__file__).parent.parent.parent / "data"
CHROMA_DIR = Path(__file__).parent.parent.parent / ".chroma"
KB_FILE    = DATA_DIR / "omnia_retail_knowledge_base.json"


def _load_kb() -> List[dict]:
    with open(KB_FILE) as f:
        raw = json.load(f)
    return raw["documents"]


def _metadata_prefix(doc: dict) -> str:
    parts = [f"[{doc['type']}]", f"[{doc['category']}]"]
    if doc.get("product_category") and doc["product_category"] != "none":
        parts.append(f"[{doc['product_category']}]")
    return " ".join(parts) + "\n"


def build_documents() -> List[Document]:
    raw_docs = _load_kb()
    documents: List[Document] = []
    for d in raw_docs:
        content = _metadata_prefix(d) + d["content"]
        metadata = {
            "document_id":           d["document_id"],
            "type":                  d["type"],
            "category":              d["category"],
            "product_category":      d.get("product_category", "none"),
            "date":                  d.get("date", ""),
            "priority":              d.get("priority") or "none",
            "resolution_status":     d.get("resolution_status") or "none",
            "customer_satisfaction": d.get("customer_satisfaction") or 0.0,
            "source":                "omnia_kb",
        }
        documents.append(Document(page_content=content, metadata=metadata))
    return documents


def _chunk_documents(documents: List[Document]) -> List[Document]:
    faq_docs    = [d for d in documents if d.metadata["type"] == "faq"]
    ticket_docs = [d for d in documents if d.metadata["type"] == "support_ticket"]
    policy_docs = [d for d in documents if d.metadata["type"] == "policy"]

    chunks: List[Document] = []
    chunks.extend(faq_docs)

    ticket_splitter = RecursiveCharacterTextSplitter(
        separators=["\n\n", "\n", ". "],
        chunk_size=600, chunk_overlap=60,
    )
    chunks.extend(ticket_splitter.split_documents(ticket_docs))

    policy_splitter = RecursiveCharacterTextSplitter(
        separators=["\n\n", "\n", ". "],
        chunk_size=500, chunk_overlap=80,
    )
    chunks.extend(policy_splitter.split_documents(policy_docs))
    return chunks


def get_vectorstore(embeddings, force_rebuild: bool = False) -> Chroma:
    if CHROMA_DIR.exists() and not force_rebuild:
        return Chroma(
            collection_name="omnia_kb",
            embedding_function=embeddings,
            persist_directory=str(CHROMA_DIR),
        )
    docs   = build_documents()
    chunks = _chunk_documents(docs)
    type_counts = {}
    for d in docs:
        t = d.metadata["type"]
        type_counts[t] = type_counts.get(t, 0) + 1
    print(f"Source documents: {len(docs)} {type_counts}")
    print(f"Chunks after splitting: {len(chunks)}")
    vs = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        collection_name="omnia_kb",
        persist_directory=str(CHROMA_DIR),
    )
    return vs


def _chunk_documents(documents: List[Document]) -> List[Document]:
    """
    Policies are fairly long — split them so retrieval is more targeted.
    Tickets are short enough to keep whole; the splitter handles this
    gracefully since chunk_size > ticket length in most cases.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=400,
        chunk_overlap=60,
        length_function=len,
    )
    return splitter.split_documents(documents)


def get_vectorstore(embeddings, force_rebuild: bool = False) -> Chroma:
    """
    Return the Chroma vectorstore, building it if it doesn't exist yet.

    force_rebuild=True is useful when you've updated the knowledge base
    and need to re-embed everything.
    """
    if CHROMA_DIR.exists() and not force_rebuild:
        return Chroma(
            collection_name="omnia_kb",
            embedding_function=embeddings,
            persist_directory=str(CHROMA_DIR),
        )

    docs = build_documents()
    chunks = _chunk_documents(docs)

    print(f"Building vectorstore: {len(chunks)} chunks from {len(docs)} source documents")

    vs = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        collection_name="omnia_kb",
        persist_directory=str(CHROMA_DIR),
    )
    return vs
