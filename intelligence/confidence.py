def calculate_confidence(
    source_reliability: float,
    evidence_count: int,
    conflict: bool = False,
    inferred: bool = False,
    validation_ok: bool = True,
) -> float:
    score = float(source_reliability)

    if evidence_count >= 2:
        score += 0.05
    if evidence_count >= 3:
        score += 0.03
    if conflict:
        score -= 0.15
    if inferred:
        score -= 0.20
    if not validation_ok:
        score -= 0.15

    return round(max(0.0, min(1.0, score)), 3)
