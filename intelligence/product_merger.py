from collections import defaultdict

from intelligence.completeness import (calculate_product_completeness, ensure_product_identity)
from intelligence.confidence import calculate_confidence
from intelligence.normalization import (
    clean_attribute_name,
    values_are_equivalent,
    normalize_value,
    infer_unit,
)
from intelligence.product_matching import match_products
from intelligence.source_reliability import get_source_reliability
from intelligence.validation_engine import validate_product
from schemas.evidence import EvidenceStatus
from schemas.product import AttributeCandidate, AttributeConflict


def _safe_dump(value):
    """Serialize Pydantic models and legacy dict validation issues safely."""
    if hasattr(value, "model_dump"):
        try:
            return value.model_dump()
        except Exception:
            pass

    if hasattr(value, "dict"):
        try:
            return value.dict()
        except Exception:
            pass

    if isinstance(value, dict):
        return value

    return {"message": str(value)}


def _candidate_from_attribute(attribute, fallback_source=None):
    evidence = attribute.evidence[0] if attribute.evidence else None
    return AttributeCandidate(
        value=str(attribute.value or ""),
        normalized_value=attribute.normalized_value,
        unit=attribute.unit,
        source_id=(
            evidence.source_id
            if evidence
            else (fallback_source or "")
        ),
        source_name=(
            evidence.source_name
            if evidence
            else ""
        ),
        authority=(
            evidence.authority
            if evidence
            else "unknown"
        ),
        source_reliability=(
            evidence.source_reliability
            if evidence
            else 0.65
        ),
        evidence_text=(
            evidence.text
            if evidence
            else str(attribute.value or "")
        ),
        confidence=attribute.confidence,
    )


def _ensure_candidates(attribute):
    if not attribute.candidates and attribute.value not in (None, ""):
        attribute.candidates = [
            _candidate_from_attribute(attribute)
        ]
    return attribute.candidates


def _select_candidate(candidates):
    if not candidates:
        return None, 0.0

    grouped = defaultdict(list)
    for candidate in candidates:
        key = candidate.normalized_value
        if key is None:
            key = str(candidate.value).strip().lower()
        grouped[str(key)].append(candidate)

    scored = []
    for key, items in grouped.items():
        support = sum(
            max(0.10, item.source_reliability)
            for item in items
        )
        quality = max(
            item.source_reliability
            for item in items
        )
        score = support + quality * 0.25 + min(len(items), 3) * 0.08
        scored.append((score, items))

    scored.sort(key=lambda item: item[0], reverse=True)
    winning_score, winning_items = scored[0]
    runner_up = scored[1][0] if len(scored) > 1 else 0.0

    selected = max(
        winning_items,
        key=lambda item: (
            item.source_reliability,
            item.confidence,
        ),
    )

    confidence = min(
        0.99,
        0.55 + 0.18 * selected.source_reliability
        + min(0.12, len(winning_items) * 0.04)
        + (0.08 if winning_score > runner_up * 1.25 else 0.0),
    )

    return selected, round(confidence, 3)


def _reconcile_attribute(existing_attribute, incoming_attribute):
    existing_candidates = _ensure_candidates(existing_attribute)
    incoming_candidates = _ensure_candidates(incoming_attribute)

    all_candidates = existing_candidates + incoming_candidates

    # Deduplicate identical source/value observations.
    dedup = {}
    for candidate in all_candidates:
        key = (
            candidate.source_id,
            candidate.value,
            candidate.normalized_value,
        )
        dedup[key] = candidate
    all_candidates = list(dedup.values())

    selected, confidence = _select_candidate(all_candidates)

    unique_groups = []
    for candidate in all_candidates:
        found = False
        for representative in unique_groups:
            if values_are_equivalent(
                representative.value,
                candidate.value,
                existing_attribute.name,
            ):
                found = True
                break
        if not found:
            unique_groups.append(candidate)

    has_conflict = len(unique_groups) > 1

    existing_attribute.candidates = all_candidates
    existing_attribute.value = selected.value if selected else existing_attribute.value
    existing_attribute.normalized_value = (
        selected.normalized_value if selected else existing_attribute.normalized_value
    )
    existing_attribute.unit = selected.unit if selected else existing_attribute.unit
    existing_attribute.confidence = confidence
    existing_attribute.decision_reason = (
        "Selected from source-weighted agreement."
        if selected
        else ""
    )

    if has_conflict:
        # If the winner has clear support, keep it but flag for review.
        competing = [
            candidate
            for candidate in all_candidates
            if not values_are_equivalent(
                candidate.value,
                selected.value if selected else "",
                existing_attribute.name,
            )
        ]
        existing_attribute.conflict = AttributeConflict(
            attribute=existing_attribute.name,
            selected_value=existing_attribute.value,
            candidates=all_candidates,
            status="CONFLICT",
            confidence=confidence,
            reason=(
                "Sources disagree. The selected value has the strongest "
                "source-weighted support, but human review is recommended."
            ),
            requires_manual_review=True,
        )
        existing_attribute.status = EvidenceStatus.CONFLICT
    else:
        existing_attribute.conflict = None
        if selected:
            existing_attribute.status = EvidenceStatus.VERIFIED
    return existing_attribute


def merge_attributes(existing, incoming):
    existing_map = {
        clean_attribute_name(attribute.name): attribute
        for attribute in existing.attributes
    }

    for incoming_attribute in incoming.attributes:
        key = clean_attribute_name(incoming_attribute.name)
        incoming_attribute.name = key

        if key not in existing_map:
            _ensure_candidates(incoming_attribute)
            existing.attributes.append(incoming_attribute)
            existing_map[key] = incoming_attribute
        else:
            current = existing_map[key]
            _reconcile_attribute(current, incoming_attribute)

    existing.conflict_count = sum(
        1 for attribute in existing.attributes
        if attribute.conflict is not None
    )
    return existing


def merge_product(existing, incoming):
    ensure_product_identity(existing)
    ensure_product_identity(incoming)
    match = match_products(existing, incoming)

    existing.source_metadata.extend(
        item for item in incoming.source_metadata
        if item not in existing.source_metadata
    )

    existing = merge_attributes(existing, incoming)

    if not existing.manufacturer and incoming.manufacturer:
        existing.manufacturer = incoming.manufacturer
    if not existing.model and incoming.model:
        existing.model = incoming.model
    if not existing.sku and incoming.sku:
        existing.sku = incoming.sku
    if (
        (not existing.category or existing.category == "Industrial Product")
        and incoming.category
    ):
        existing.category = incoming.category
    if not existing.description and incoming.description:
        existing.description = incoming.description

    for application in incoming.applications:
        if application not in existing.applications:
            existing.applications.append(application)
    for certification in incoming.certifications:
        if certification not in existing.certifications:
            existing.certifications.append(certification)

    existing.match_history.append(
        {
            "incoming_product_id": incoming.product_id,
            "confidence": match["confidence"],
            "reason": match["reason"],
            "signals": match["signals"],
        }
    )

    existing.completeness_score = calculate_product_completeness(existing)

    validation = validate_product(existing)
    existing.validation_status = (
        "VERIFIED"
        if validation.valid and not validation.requires_review
        else ("INVALID" if not validation.valid else "REVIEW")
    )
    existing.validation_issues = [
        _safe_dump(issue)
        for issue in (validation.issues or [])
    ]

    for attribute in existing.attributes:
        if attribute.conflict:
            attribute.validation_status = "REVIEW"

    confidences = [
        attribute.confidence
        for attribute in existing.attributes
        if attribute.value not in (None, "")
    ]
    existing.overall_confidence = (
        round(sum(confidences) / len(confidences), 3)
        if confidences
        else 0.0
    )

    existing.conflict_count = sum(
        1 for attribute in existing.attributes
        if attribute.conflict is not None
    )

    reasons = []
    if existing.conflict_count:
        reasons.append(
            f"{existing.conflict_count} attribute conflict(s)"
        )
    if validation.requires_review:
        reasons.append("validation review required")
    existing.review_reasons = reasons
    existing.review_status = "REVIEW" if reasons else "VERIFIED"

    return existing


def merge_into_catalog(catalog, new_products):
    for incoming in new_products:
        ensure_product_identity(incoming)
        matched_index = None
        best_match = None

        for index, existing in enumerate(catalog):
            result = match_products(existing, incoming)
            if result["matched"] and (
                best_match is None
                or result["confidence"] > best_match["confidence"]
            ):
                matched_index = index
                best_match = result

        if matched_index is not None:
            catalog[matched_index] = merge_product(
                catalog[matched_index],
                incoming,
            )
        else:
            # Initialize a new record as a validated catalog item.
            incoming.completeness_score = calculate_product_completeness(
                incoming
            )
            validation = validate_product(incoming)
            incoming.validation_status = (
                "VERIFIED"
                if validation.valid and not validation.requires_review
                else ("INVALID" if not validation.valid else "REVIEW")
            )
            incoming.validation_issues = [
                _safe_dump(issue)
                for issue in (validation.issues or [])
            ]
            incoming.conflict_count = 0
            incoming.review_status = (
                "REVIEW" if validation.requires_review else "VERIFIED"
            )
            incoming.review_reasons = (
                ["validation review required"]
                if validation.requires_review
                else []
            )
            catalog.append(incoming)

    return catalog