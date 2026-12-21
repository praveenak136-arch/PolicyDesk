"""Retrieval, classification, and latency evaluation metrics."""

import math


def recall_at_k(expected: list[str], results: list[list[str]], k: int) -> float:
    """Fraction of queries whose expected doc_id appears in the top k results."""
    if not expected:
        return 0.0
    hits = sum(1 for want, got in zip(expected, results, strict=True) if want in got[:k])
    return hits / len(expected)


def mean_reciprocal_rank(expected: list[str], results: list[list[str]]) -> float:
    """Average 1 / rank of the first expected doc_id across all queries."""
    if not expected:
        return 0.0
    total = 0.0
    for want, got in zip(expected, results, strict=True):
        for rank, item in enumerate(got, start=1):
            if item == want:
                total += 1.0 / rank
                break
    return total / len(expected)


def precision_recall_f1(
    truth: list[str], guess: list[str], label: str
) -> tuple[float, float, float]:
    """Compute per-class precision, recall, and F1 score for label."""
    tp = sum(1 for t, g in zip(truth, guess, strict=True) if t == label and g == label)
    fp = sum(1 for t, g in zip(truth, guess, strict=True) if t != label and g == label)
    fn = sum(1 for t, g in zip(truth, guess, strict=True) if t == label and g != label)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return precision, recall, f1


def percentile(values: list[float], percent: float) -> float:
    """Nearest-rank percentile: p95 is the value 95% of requests stay under."""
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = math.ceil(percent / 100 * len(ordered))
    index = min(len(ordered) - 1, max(0, rank - 1))
    return ordered[index]
