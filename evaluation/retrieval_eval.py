import sys, os, json, argparse
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.config.llm_config import get_embeddings
from src.retrieval.hybrid_retriever import HybridRetriever

TEST_QUERIES = [
    {"query_id": "TQ-001", "query": "What is Omnia Retail's return policy for a product I changed my mind about?", "expected": ["policy_001", "ticket_018", "ticket_028"], "category": "returns"},
    {"query_id": "TQ-002", "query": "My laptop keeps shutting down unexpectedly. What should I do?", "expected": ["ticket_025", "ticket_040", "faq_008", "faq_016"], "category": "technical_support"},
    {"query_id": "TQ-003", "query": "How much RAM do I need for video editing?", "expected": ["faq_006", "faq_010", "ticket_020"], "category": "pre_sales"},
    {"query_id": "TQ-004", "query": "My order hasn't arrived and tracking shows it was delivered but I didn't receive it.", "expected": ["ticket_016", "faq_018"], "category": "delivery_issues"},
    {"query_id": "TQ-005", "query": "What are my warranty rights if a product develops a fault after 10 months?", "expected": ["faq_009", "ticket_019", "ticket_021", "faq_017"], "category": "warranty"},
    {"query_id": "TQ-006", "query": "I want to buy monitors in bulk for my office. Do you offer business pricing?", "expected": ["policy_006", "ticket_039", "ticket_023"], "category": "bulk_orders"},
    {"query_id": "TQ-007", "query": "What is the difference between NVMe and SATA SSD?", "expected": ["faq_012", "ticket_024", "ticket_038"], "category": "product_comparison"},
    {"query_id": "TQ-008", "query": "How do I set up a good home office on a budget?", "expected": ["faq_015", "ticket_026", "faq_011"], "category": "pre_sales"},
    {"query_id": "TQ-009", "query": "My external hard drive is making a clicking noise and not showing up.", "expected": ["faq_020", "ticket_021"], "category": "technical_support"},
    {"query_id": "TQ-010", "query": "Does Omnia Retail recycle old electronics and how does WEEE work?", "expected": ["policy_007"], "category": "environmental"},
]

def recall_at_k(retrieved, expected):
    if not expected:
        return 0.0
    return len(set(retrieved) & set(expected)) / len(expected)

def run_eval(k=3):
    print(f"\nOmnia Retail — Retrieval Evaluation (recall@{k})")
    print("=" * 60)
    retriever = HybridRetriever(get_embeddings(), k_dense=k, k_sparse=k)
    results = []
    for tq in TEST_QUERIES:
        docs = retriever.retrieve(tq["query"], top_k=k)
        retrieved_ids = [d.metadata.get("document_id", "") for d in docs]
        recall = recall_at_k(retrieved_ids, tq["expected"])
        hit = "✓" if recall > 0 else "✗"
        print(f"\n{hit} {tq['query_id']} [{tq['category']}]")
        print(f"  Query:     {tq['query'][:65]}")
        print(f"  Expected:  {tq['expected']}")
        print(f"  Retrieved: {retrieved_ids}")
        print(f"  Recall@{k}: {recall:.2f}")
        results.append({"query_id": tq["query_id"], "recall": recall, "retrieved": retrieved_ids, "expected": tq["expected"]})

    mean_recall = sum(r["recall"] for r in results) / len(results)
    hits = sum(1 for r in results if r["recall"] > 0)
    print("\n" + "=" * 60)
    print(f"Mean recall@{k}:        {mean_recall:.2f}")
    print(f"Queries with >=1 hit:  {hits}/{len(results)}")
    print(f"Target (schema):       >0.80")
    print(f"Status: {'PASS ✓' if mean_recall >= 0.80 else 'BELOW TARGET ✗'}")

    out = os.path.join(os.path.dirname(__file__), f"results_recall_at_{k}.json")
    with open(out, "w") as f:
        json.dump({"k": k, "mean_recall": round(mean_recall, 4), "hits": hits, "total": len(results), "results": results}, f, indent=2)
    print(f"\nResults saved to {out}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--k", type=int, default=3)
    args = parser.parse_args()
    run_eval(k=args.k)
