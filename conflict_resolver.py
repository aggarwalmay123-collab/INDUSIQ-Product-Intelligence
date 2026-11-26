from intelligence.normalization import values_are_equivalent, normalize_value
from intelligence.source_reliability import get_source_reliability
from schemas.source import SourceAuthority


def _reliability(authority):
    try:
        return get_source_reliability(SourceAuthority(str(authority)))
    except Exception:
        return 0.65


def resolve_conflict(
    attribute: str,
    values: list[dict],
    use_ai_fallback: bool = False,
) -> dict:
    """
    Deterministic-first conflict resolver.

    Unit-equivalent values are considered consistent. For genuine
    disagreements, source reliability and weighted support are used
    before an optional AI fallback.
    """
    prepared = []
    for item in values:
        raw = str(item.get("value", ""))
        authority = str(item.get("authority", "unknown"))
        prepared.append(
            {
                **item,
                "normalized_value": normalize_value(attribute, raw),
                "source_score": _reliability(authority),
            }
        )

    groups = []
    for item in prepared:
        placed = False
        for group in groups:
            if values_are_equivalent(
                group[0]["value"],
                item["value"],
                attribute,
            ):
                group.append(item)
                placed = True
                break
        if not placed:
            groups.append([item])

    if len(groups) <= 1:
        recommended = prepared[0]["value"] if prepared else None
        return {
            "status": "CONSISTENT",
            "recommended_value": recommended,
            "confidence": 0.97 if len(prepared) > 1 else 0.85,
            "reason": "All source values are equivalent after normalization.",
            "requires_manual_review": False,
            "supporting_sources": [
                item.get("source", item.get("source_name", ""))
                for item in prepared
            ],
            "conflicting_sources": [],
            "processed_values": prepared,
        }

    scored = []
    for group in groups:
        support = sum(item["source_score"] for item in group)
        best = max(item["source_score"] for item in group)
        scored.append((support + best * 0.25, group))

    scored.sort(key=lambda item: item[0], reverse=True)
    winner_score, winner_group = scored[0]
    runner_score = scored[1][0] if len(scored) > 1 else 0.0
    winner = max(
        winner_group,
        key=lambda item: item["source_score"],
    )

    clear_winner = winner_score >= runner_score * 1.35
    confidence = min(
        0.96,
        0.60 + winner_score * 0.18 + (0.10 if clear_winner else 0.0),
    )

    return {
        "status": "CONFLICT",
        "recommended_value": winner["value"],
        "confidence": round(confidence, 3),
        "reason": (
            "Selected the value with the strongest source-weighted "
            "support; manual review remains recommended because sources disagree."
        ),
        "requires_manual_review": True,
        "supporting_sources": [
            item.get("source", item.get("source_name", ""))
            for item in winner_group
        ],
        "conflicting_sources": [
            item.get("source", item.get("source_name", ""))
            for _, group in scored[1:]
            for item in group
        ],
        "processed_values": prepared,
    }
