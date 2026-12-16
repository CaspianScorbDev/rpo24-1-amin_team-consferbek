"""Ручная разметка source/expected; строгие метрики совпадения правок."""

from __future__ import annotations

import argparse
import asyncio
import json
import time
from pathlib import Path

from app.schemas import CheckRequest
from app.services.corrector import build_edits
from app.services.processor import check_text

CORPUS = Path(__file__).resolve().parents[1] / "tests/fixtures/spelling_corpus.json"


def edit_scores(source: str, expected: str, actual: str) -> dict[str, int]:
    def signatures(target: str) -> set[tuple[int, int, str]]:
        return {
            (edit.start, edit.end, edit.replacement)
            for edit in build_edits(source, target)
        }

    gold, predicted = signatures(expected), signatures(actual)
    return {
        "tp": len(gold & predicted),
        "fp": len(predicted - gold),
        "fn": len(gold - predicted),
    }


async def benchmark(mode: str = "local", corpus: Path = CORPUS) -> dict:
    data = json.loads(corpus.read_text(encoding="utf-8"))
    rows = []
    for case in data["cases"]:
        start = time.perf_counter()
        result = await check_text(
            CheckRequest(
                text=case["source"],
                mode=mode,
                depth=case["depth"],
                protected_terms=case.get("protected_terms", []),
            )
        )
        elapsed = round((time.perf_counter() - start) * 1000)
        rows.append(
            {
                "id": case["id"],
                **edit_scores(case["source"], case["expected"], result.corrected),
                "exact": result.corrected == case["expected"],
                "elapsed_ms": elapsed,
                "engine": result.engine,
                "warnings": result.warnings,
                **(
                    {
                        "source": case["source"],
                        "expected": case["expected"],
                        "actual": result.corrected,
                    }
                    if result.corrected != case["expected"]
                    else {}
                ),
            }
        )
    tp, fp, fn = (sum(row[key] for row in rows) for key in ("tp", "fp", "fn"))
    return {
        "description": data["description"],
        "mode": mode,
        "cases": rows,
        "precision": tp / (tp + fp) if tp + fp else 1.0,
        "recall": tp / (tp + fn) if tp + fn else 1.0,
        "false_positives": fp,
        "missed_edits": fn,
        "exact_documents": sum(row["exact"] for row in rows),
        "max_elapsed_ms": max((row["elapsed_ms"] for row in rows), default=0),
        "llm_documents": sum(row["engine"] == "llm" for row in rows),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("local", "auto", "llm"), default="local")
    parser.add_argument("--corpus", type=Path, default=CORPUS)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = asyncio.run(benchmark(args.mode, args.corpus))
    output = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    print(output, end="")
    if args.output:
        args.output.write_text(output, encoding="utf-8")


if __name__ == "__main__":
    main()
