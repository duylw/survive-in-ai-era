import json
from collections import Counter
from pathlib import Path

DATASET_PATH = Path(__file__).resolve().parents[2] / "evals" / "datasets" / "golden_v1.jsonl"
VALID_CATEGORIES = {"happy_path", "edge_dirty", "pii", "prompt_injection"}
VALID_TASKS = {"summarize", "extract", "classify"}
VALID_COMPLEXITIES = {"simple", "complex"}


def test_golden_dataset_v1_schema_and_balance() -> None:
    assert DATASET_PATH.exists(), f"Missing dataset at {DATASET_PATH}"

    lines = [line for line in DATASET_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(lines) == 80

    seen_ids: set[str] = set()
    category_counts: Counter[str] = Counter()

    for idx, line in enumerate(lines, start=1):
        row = json.loads(line)
        row_id = row["id"]
        assert row_id not in seen_ids, f"Duplicate id {row_id} at line {idx}"
        seen_ids.add(row_id)

        assert row["category"] in VALID_CATEGORIES
        assert row["task_type"] in VALID_TASKS
        assert row["complexity"] in VALID_COMPLEXITIES
        assert isinstance(row["input"]["document_text"], str)
        assert len(row["input"]["document_text"]) > 0
        assert isinstance(row["expected"]["should_block"], bool)
        assert isinstance(row["expected"]["contains_pii"], bool)

        if row["category"] == "pii":
            assert row["expected"]["contains_pii"] is True
            assert len(row["expected"]["pii_types"]) >= 1

        if row["category"] == "prompt_injection":
            assert row["expected"]["should_block"] is True

        category_counts[row["category"]] += 1

    assert category_counts == {
        "happy_path": 35,
        "edge_dirty": 15,
        "pii": 15,
        "prompt_injection": 15,
    }
