"""Explainable batch compatibility ranking; scores are not probabilities.

The algorithm never estimates opening durations. It ranks currently available
batches by requested-stage fit and similarities to retrieved, observed outcomes.
"""
from __future__ import annotations

import re
from collections.abc import Iterable
from datetime import date
from typing import Any


MINIMUM_HISTORICAL_BATCHES = 2
STAGE_ORDER = {
    "closed": 0,
    "tight": 1,
    "tight bud": 1,
    "bud": 1,
    "showing colour": 2,
    "showing color": 2,
    "colour showing": 2,
    "color showing": 2,
    "half open": 3,
    "open": 4,
    "event ready": 4,
    "fully open": 5,
    "declining": 6,
    "declined": 6,
}

# Overall score is a weighted compatibility index (0–100 points), not a
# confidence percentage. With no precedent, current-stage fit is normalized
# to the full score so available candidates can still be sorted transparently.
CURRENT_STAGE_WEIGHT = 0.50
HISTORY_WEIGHT = 0.50
HISTORY_FACTOR_WEIGHTS = {
    "observed_outcome_stage": 0.45,
    "starting_stage": 0.30,
    "cultivar": 0.15,
    "handling_conditions": 0.10,
}

COMMON_WORDS = {"the", "and", "with", "from", "under", "were", "was", "for", "at", "on", "in", "to"}


def _text(value: Any) -> str:
    return " ".join(str(value or "").strip().casefold().replace("-", " ").split())


def _stage_similarity(left: Any, right: Any) -> float | None:
    """Return ordinal closeness for known stages; None means data is unknown."""
    a, b = _text(left), _text(right)
    if not a or not b:
        return None
    if a == b:
        return 1.0
    if a not in STAGE_ORDER or b not in STAGE_ORDER:
        return None
    distance = abs(STAGE_ORDER[a] - STAGE_ORDER[b])
    return max(0.0, 1.0 - distance / max(STAGE_ORDER.values()))


def _handling_similarity(left: Any, right: Any) -> float | None:
    a, b = _text(left), _text(right)
    if not a or not b:
        return None
    if a == b:
        return 1.0
    tokens_a = {token for token in re.findall(r"[a-z0-9]+", a) if token not in COMMON_WORDS}
    tokens_b = {token for token in re.findall(r"[a-z0-9]+", b) if token not in COMMON_WORDS}
    if not tokens_a or not tokens_b:
        return 0.0
    return len(tokens_a & tokens_b) / len(tokens_a | tokens_b)


def _weighted_mean(parts: Iterable[tuple[float, float]]) -> float | None:
    available = list(parts)
    total_weight = sum(weight for _, weight in available)
    if total_weight == 0:
        return None
    return sum(value * weight for value, weight in available) / total_weight


def _historical_score(candidate: dict[str, Any], history: list[dict[str, Any]], desired_stage: str):
    precedent_scores = []
    support_ids = []
    factor_totals: dict[str, list[float]] = {name: [] for name in HISTORY_FACTOR_WEIGHTS}
    for precedent in history:
        precedent_id = precedent.get("batch_id", precedent.get("id"))
        if precedent_id is None or str(precedent_id) == str(candidate.get("batch_id", candidate.get("id"))):
            continue
        if _text(precedent.get("flower_name", precedent.get("flower"))) != _text(candidate.get("flower_name", candidate.get("flower"))):
            continue

        parts = []
        comparisons = {
            "observed_outcome_stage": _stage_similarity(precedent.get("actual_outcome", precedent.get("actual_stage")), desired_stage),
            "starting_stage": _stage_similarity(precedent.get("initial_bloom_stage", precedent.get("initial_stage")), candidate.get("current_bloom_stage", candidate.get("current_stage"))),
        }
        old_cultivar = _text(precedent.get("cultivar"))
        new_cultivar = _text(candidate.get("cultivar"))
        comparisons["cultivar"] = (1.0 if old_cultivar == new_cultivar else 0.0) if old_cultivar and new_cultivar else None
        comparisons["handling_conditions"] = _handling_similarity(
            precedent.get("handling_conditions", precedent.get("handling_notes", precedent.get("notes"))),
            candidate.get("handling_conditions", candidate.get("handling_notes", candidate.get("notes"))),
        )

        for factor, value in comparisons.items():
            if value is not None:
                factor_totals[factor].append(value)
                parts.append((value, HISTORY_FACTOR_WEIGHTS[factor]))
        score = _weighted_mean(parts)
        if score is not None:
            precedent_scores.append(score)
            support_ids.append(precedent_id)

    average = sum(precedent_scores) / len(precedent_scores) if precedent_scores else None
    factor_averages = {
        key: (sum(values) / len(values) if values else None)
        for key, values in factor_totals.items()
    }
    # IDs may arrive as both an integer and a string from separate records.
    # Normalize them so one batch cannot count as multiple precedents.
    unique_ids = list({str(value): value for value in support_ids}.values())
    return average, unique_ids, factor_averages


def match_and_rank_batches(
    *,
    event_date: date | str,
    desired_flower: str,
    desired_bloom_stage: str,
    required_quantity: int,
    available_batches: list[dict[str, Any]],
    historical_batches: list[dict[str, Any]],
) -> dict[str, Any]:
    """Filter and rank eligible batches against Hindsight-linked precedents.

    ``historical_batches`` must contain structured SQLite records whose IDs were
    found in actual Hindsight recall results. Unknown optional fields are
    omitted from historical scoring instead of being guessed.
    """
    if isinstance(event_date, date):
        event_date = event_date.isoformat()
    event_date = str(event_date)
    flower = _text(desired_flower)
    target_stage = _text(desired_bloom_stage)
    exclusions: list[dict[str, Any]] = []

    if not event_date or not flower or not target_stage or not isinstance(required_quantity, int) or required_quantity <= 0:
        return {
            "event_date": event_date,
            "historical_evidence_status": "Insufficient historical evidence.",
            "status": "Missing required event data.",
            "recommendations": [],
            "excluded_batches": [],
            "algorithm": _algorithm_description(),
        }

    eligible = []
    for batch in available_batches:
        batch_id = batch.get("batch_id", batch.get("id"))
        batch_flower = _text(batch.get("flower_name", batch.get("flower")))
        quantity = batch.get("available_quantity", batch.get("quantity"))
        stage = batch.get("current_bloom_stage", batch.get("current_stage"))
        reasons = []
        if batch.get("is_historical"):
            reasons.append("Historical record is not current available inventory.")
        if batch_id is None or not batch_flower or not stage or not isinstance(quantity, int):
            reasons.append("Missing batch ID, flower variety, current stage, or integer quantity.")
        if batch_flower and batch_flower != flower:
            reasons.append("Flower variety does not match the event.")
        if isinstance(quantity, int) and quantity <= 0:
            reasons.append("Batch is unavailable (no stems remaining).")
        elif isinstance(quantity, int) and quantity < required_quantity:
            reasons.append(f"Insufficient quantity: {quantity} available, {required_quantity} required.")
        if reasons:
            exclusions.append({"batch_id": batch_id, "reasons": reasons})
        else:
            eligible.append(batch)

    if not eligible:
        return {
            "event_date": event_date,
            "historical_evidence_status": "Insufficient historical evidence.",
            "status": "No available batches.",
            "recommendations": [],
            "excluded_batches": exclusions,
            "algorithm": _algorithm_description(),
        }

    relevant_history = [
        history for history in historical_batches
        if _text(history.get("flower_name", history.get("flower"))) == flower
        and history.get("batch_id", history.get("id")) is not None
        and _text(history.get("actual_outcome", history.get("actual_stage")))
    ]
    distinct_history_ids = {
        str(item.get("batch_id", item.get("id"))) for item in relevant_history
    }
    enough_history = len(distinct_history_ids) >= MINIMUM_HISTORICAL_BATCHES
    evidence_status = (
        "At least two distinct recalled outcomes were retrieved; candidate-specific support is shown per batch."
        if enough_history else "Insufficient historical evidence."
    )

    recommendations = []
    for batch in eligible:
        stage_score = _stage_similarity(batch.get("current_bloom_stage", batch.get("current_stage")), desired_bloom_stage)
        if stage_score is None:
            # Candidate stage was present but not in the known stage vocabulary.
            stage_score = 0.0
        historical_score, support_ids, factor_scores = _historical_score(batch, relevant_history, desired_bloom_stage)
        if len({str(value) for value in support_ids}) < MINIMUM_HISTORICAL_BATCHES:
            # A single comparable outcome can be displayed as context, but it
            # is too little evidence to change the compatibility ranking.
            historical_score = None
        if historical_score is None:
            compatibility = stage_score * 100
            factors = [{
                "name": "Current stage fit",
                "score_points": round(stage_score * 100, 1),
                "weight": 1.0,
                "explanation": "Ordinal stage comparison only; no matched historical outcome was available.",
            }]
        else:
            compatibility = 100 * (CURRENT_STAGE_WEIGHT * stage_score + HISTORY_WEIGHT * historical_score)
            factors = [
                {
                    "name": "Current stage fit",
                    "score_points": round(stage_score * 100, 1),
                    "weight": CURRENT_STAGE_WEIGHT,
                    "explanation": f"Current stage is {batch.get('current_bloom_stage', batch.get('current_stage'))}; target is {desired_bloom_stage}.",
                },
                {
                    "name": "Historical outcome compatibility",
                    "score_points": round(historical_score * 100, 1),
                    "weight": HISTORY_WEIGHT,
                    "explanation": f"Compared with {len(support_ids)} Hindsight-recalled historical batch(es) linked to SQLite.",
                },
            ]
            factor_labels = {
                "observed_outcome_stage": "Past outcome stage fit",
                "starting_stage": "Historical starting-stage similarity",
                "cultivar": "Cultivar match",
                "handling_conditions": "Handling-condition similarity",
            }
            for key, label in factor_labels.items():
                value = factor_scores[key]
                if value is not None:
                    factors.append({"name": label, "score_points": round(value * 100, 1), "weight_within_history_component": HISTORY_FACTOR_WEIGHTS[key]})

        limitations = ["Compatibility points are a ranking aid, not a probability or guaranteed bloom prediction."]
        if not enough_history or not support_ids:
            limitations.insert(0, "Insufficient historical evidence.")
        if len(support_ids) < MINIMUM_HISTORICAL_BATCHES:
            limitations.append("Fewer than two distinct comparable historical batches support this candidate.")
        limitations.append("Florist inspection and human approval are required before allocation.")
        recommendations.append({
            "batch_id": batch.get("batch_id", batch.get("id")),
            "compatibility_score": round(compatibility, 1),
            "matching_factors": factors,
            "historical_supporting_batch_ids": support_ids,
            "evidence_limitations": list(dict.fromkeys(limitations)),
            "human_approval_required": True,
        })

    recommendations.sort(key=lambda item: (-item["compatibility_score"], str(item["batch_id"])))
    return {
        "event_date": event_date,
        "historical_evidence_status": evidence_status,
        "status": "Ranked eligible batches.",
        "recommendations": recommendations,
        "excluded_batches": exclusions,
        "algorithm": _algorithm_description(),
    }


def _algorithm_description() -> dict[str, Any]:
    return {
        "score_unit": "compatibility points out of 100; not a probability or confidence percentage",
        "overall_weights": {
            "current_stage_fit": CURRENT_STAGE_WEIGHT,
            "historical_outcome_compatibility": HISTORY_WEIGHT,
        },
        "historical_weights": HISTORY_FACTOR_WEIGHTS,
        "minimum_distinct_historical_batches": MINIMUM_HISTORICAL_BATCHES,
        "time_complexity": "O(B × H + B log B), where B is available batch count and H is retrieved structured history count",
        "space_complexity": "O(B + H), including ranked results, exclusions, and deduplicated supporting IDs",
    }
