from pydantic import BaseModel, Field

from schemas.evidence import Evidence, EvidenceStatus


class AttributeCandidate(BaseModel):
    value: str
    normalized_value: str | None = None
    unit: str | None = None
    source_id: str = ""
    source_name: str = ""
    authority: str = "unknown"
    source_reliability: float = 0.30
    evidence_text: str = ""
    confidence: float = 0.0


class AttributeConflict(BaseModel):
    attribute: str
    selected_value: str | None = None
    candidates: list[AttributeCandidate] = Field(default_factory=list)
    status: str = "CONFLICT"
    confidence: float = 0.0
    reason: str = ""
    requires_manual_review: bool = True


class ProductAttribute(BaseModel):
    name: str
    value: str | None = None
    normalized_value: str | None = None
    unit: str | None = None
    status: EvidenceStatus = EvidenceStatus.UNKNOWN
    confidence: float = 0.0
    evidence: list[Evidence] = Field(default_factory=list)
    candidates: list[AttributeCandidate] = Field(default_factory=list)
    conflict: AttributeConflict | None = None
    validation_status: str = "NOT_CHECKED"
    validation_messages: list[str] = Field(default_factory=list)
    decision_reason: str = ""

    @property
    def needs_review(self) -> bool:
        return (
            self.status in {EvidenceStatus.REVIEW, EvidenceStatus.CONFLICT}
            or self.validation_status in {"REVIEW", "INVALID"}
            or (
                self.conflict is not None
                and self.conflict.requires_manual_review
            )
        )


class Product(BaseModel):
    product_id: str
    sku: str | None = None
    product_name: str
    manufacturer: str | None = None
    model: str | None = None
    category: str | None = None

    description: str | None = None
    applications: list[str] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)

    attributes: list[ProductAttribute] = Field(default_factory=list)

    source_metadata: list[dict] = Field(default_factory=list)

    completeness_score: float = 0.0
    overall_confidence: float = 0.0
    conflict_count: int = 0

    validation_status: str = "NOT_CHECKED"
    validation_issues: list[dict] = Field(default_factory=list)

    review_status: str = "VERIFIED"
    review_reasons: list[str] = Field(default_factory=list)

    enrichment: list[dict] = Field(default_factory=list)
    match_history: list[dict] = Field(default_factory=list)

    @property
    def source_count(self) -> int:
        return len(self.source_metadata)

    @property
    def enriched_field_count(self) -> int:
        return len(
            [
                item
                for item in self.enrichment
                if item.get("value") not in (None, "")
            ]
        )

    @property
    def ai_enriched_field_count(self) -> int:
        """Count only fields actually produced by the AI enrichment layer."""
        return len(
            [
                item
                for item in self.enrichment
                if item.get("value") not in (None, "")
                and item.get("status") == "AI_ENRICHED"
            ]
        )

    @property
    def needs_review(self) -> bool:
        return (
            self.review_status == "REVIEW"
            or self.conflict_count > 0
            or self.validation_status in {"REVIEW", "INVALID"}
        )