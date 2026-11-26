from pydantic import BaseModel, Field


class ValidationIssue(BaseModel):
    attribute: str = ""
    severity: str = "LOW"
    code: str = ""
    message: str = ""
    value: str | None = None
    expected: str | None = None


class ValidationResult(BaseModel):
    valid: bool = True
    issues: list[ValidationIssue] = Field(default_factory=list)

    @property
    def requires_review(self) -> bool:
        return any(
            issue.severity.upper() in {"HIGH", "MEDIUM"}
            for issue in self.issues
        )
