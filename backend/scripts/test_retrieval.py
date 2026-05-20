from __future__ import annotations

import sys
from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.rag.retrieval.pipeline import DEFAULT_TOP_K, retrieve


def main() -> int:
    """Run Vietnamese semantic retrieval checks for manual quality verification."""
    queries = [
        "điểm rèn luyện loại xuất sắc là bao nhiêu",
        "hiến máu có được cộng điểm rèn luyện không",
        "điểm rèn luyện xét tốt nghiệp",
        "quy định cộng điểm hoạt động ngoại khóa",
    ]

    top_k = DEFAULT_TOP_K
    print(f"[TEST-RETRIEVAL] Running {len(queries)} queries with top_k={top_k}")
    print("=" * 100)

    for index, query in enumerate(queries, start=1):
        print(f"\n[{index}] Query: {query}")
        results = retrieve(query=query, top_k=top_k)

        if not results:
            print("  [No results found]")
            continue

        for rank, item in enumerate(results, start=1):
            metadata = item["metadata"]
            preview = item["text"][:140].replace("\n", " ")
            print(
                f"  #{rank} score={item['score']:.4f} "
                f"chunk_id={metadata['chunk_id']} source={metadata['source']} page={metadata['page']}"
            )
            print(f"     text: {preview}...")

    print("\n" + "=" * 100)
    print("[TEST-RETRIEVAL] Manual verification complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
