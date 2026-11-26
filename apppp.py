import json
import time
from pathlib import Path

import streamlit as st

from ai.enricher import enrich_product
from ai.validator import validate_product as ai_validate_product
from database.exporter import csv_bytes, json_bytes, xlsx_bytes, pdf_bytes
from database.product_store import load_products, save_products
from ingestion.source_manager import parse_file
from intelligence.completeness import (
    calculate_product_completeness,
    missing_attributes,
)
from intelligence.enrichment_engine import apply_enrichment
from intelligence.product_merger import merge_into_catalog
from intelligence.validation_engine import validate_product
from pipeline.product_pipeline import process_source
from config.catalog_rules import required_attributes_for


# ============================================================
# PAGE CONFIG
# ============================================================

st.set_page_config(
    page_title="INDUSIQ | Industrial Product Intelligence",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# PREMIUM HACKATHON UI
# ============================================================

st.markdown(
    """
<style>
/* ---------- Global ---------- */
[data-testid="stAppViewContainer"] {
    background:
        radial-gradient(circle at 82% 8%, rgba(76, 111, 255, 0.10), transparent 28%),
        radial-gradient(circle at 18% 18%, rgba(0, 210, 180, 0.06), transparent 25%),
        #090b10;
}

[data-testid="stHeader"] {
    background: rgba(9, 11, 16, 0.88);
}

.block-container {
    max-width: 1500px;
    padding-top: 2.2rem;
    padding-bottom: 4rem;
}

h1, h2, h3 {
    letter-spacing: -0.025em;
}

p, li, label {
    color: #d7dbe5;
}

/* ---------- Sidebar ---------- */
section[data-testid="stSidebar"] {
    background:
        linear-gradient(180deg, #151821 0%, #101219 100%);
    border-right: 1px solid rgba(255,255,255,0.08);
}

section[data-testid="stSidebar"] .block-container {
    padding-top: 2rem;
}

.sidebar-brand {
    padding: 8px 4px 20px 4px;
}

.sidebar-brand .logo {
    font-size: 2.4rem;
    line-height: 1;
}

.sidebar-brand .name {
    font-size: 1.45rem;
    font-weight: 800;
    letter-spacing: 0.08em;
    margin-top: 8px;
}

.sidebar-brand .tag {
    color: #8e96a8;
    font-size: 0.78rem;
    margin-top: 4px;
}

/* ---------- Hero ---------- */
.hero {
    padding: 30px 34px;
    border-radius: 24px;
    border: 1px solid rgba(255,255,255,0.08);
    background:
        linear-gradient(135deg, rgba(31,38,56,0.96), rgba(14,17,25,0.94));
    box-shadow: 0 20px 60px rgba(0,0,0,0.28);
    margin-bottom: 24px;
}

.hero-kicker {
    color: #6ee7d4;
    font-weight: 700;
    font-size: 0.82rem;
    letter-spacing: 0.12em;
    text-transform: uppercase;
}

.hero-title {
    font-size: clamp(2.2rem, 5vw, 4.1rem);
    line-height: 0.98;
    font-weight: 850;
    margin: 10px 0 16px;
}

.hero-subtitle {
    color: #aeb6c8;
    max-width: 880px;
    font-size: 1.05rem;
    line-height: 1.65;
}

.hero-pill {
    display: inline-block;
    padding: 7px 11px;
    border-radius: 999px;
    background: rgba(255,255,255,0.07);
    border: 1px solid rgba(255,255,255,0.09);
    color: #dce2ed;
    margin: 4px 5px 0 0;
    font-size: 0.78rem;
}

/* ---------- KPI cards ---------- */
.kpi-card {
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 18px;
    padding: 18px 20px;
    min-height: 112px;
    background: linear-gradient(145deg, #171a23, #11141b);
}

.kpi-label {
    color: #8f98aa;
    font-size: 0.78rem;
    text-transform: uppercase;
    letter-spacing: 0.08em;
}

.kpi-value {
    font-size: 1.95rem;
    font-weight: 800;
    margin-top: 5px;
}

.kpi-caption {
    color: #737d91;
    font-size: 0.75rem;
    margin-top: 3px;
}

/* ---------- Feature cards ---------- */
.feature-card {
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 18px;
    padding: 20px;
    background: rgba(20,23,31,0.78);
    height: 100%;
}

.feature-icon {
    font-size: 1.7rem;
}

.feature-title {
    font-weight: 750;
    margin-top: 8px;
}

.feature-text {
    color: #9099ab;
    font-size: 0.86rem;
    line-height: 1.5;
}

/* ---------- Trust / status ---------- */
.status-verified {
    display: inline-block;
    padding: 5px 10px;
    border-radius: 999px;
    background: rgba(31, 210, 151, 0.12);
    color: #58e0b3;
    border: 1px solid rgba(31,210,151,0.20);
    font-size: 0.74rem;
    font-weight: 700;
}

.status-review {
    display: inline-block;
    padding: 5px 10px;
    border-radius: 999px;
    background: rgba(255, 184, 77, 0.12);
    color: #ffc56d;
    border: 1px solid rgba(255,184,77,0.20);
    font-size: 0.74rem;
    font-weight: 700;
}

.status-conflict {
    display: inline-block;
    padding: 5px 10px;
    border-radius: 999px;
    background: rgba(255, 91, 91, 0.12);
    color: #ff8585;
    border: 1px solid rgba(255,91,91,0.20);
    font-size: 0.74rem;
    font-weight: 700;
}

.section-title {
    font-size: 1.45rem;
    font-weight: 780;
    margin-top: 14px;
    margin-bottom: 5px;
}

.section-caption {
    color: #7f899b;
    margin-bottom: 18px;
}

/* ---------- Upload zone ---------- */
.upload-card {
    border: 1px dashed rgba(110,231,212,0.32);
    border-radius: 22px;
    padding: 28px;
    background: linear-gradient(
        145deg,
        rgba(34,48,55,0.42),
        rgba(18,22,29,0.7)
    );
}

.route-chip {
    padding: 8px 11px;
    border-radius: 10px;
    background: rgba(255,255,255,0.045);
    border: 1px solid rgba(255,255,255,0.07);
    margin-bottom: 8px;
    font-size: 0.79rem;
}

/* ---------- Evidence ---------- */
.evidence-box {
    border-left: 3px solid #56d9c2;
    padding: 12px 16px;
    margin: 8px 0;
    background: rgba(255,255,255,0.025);
    border-radius: 0 12px 12px 0;
}

.conflict-box {
    border: 1px solid rgba(255,91,91,0.25);
    border-radius: 16px;
    padding: 18px;
    background: rgba(90,30,35,0.16);
}

/* ---------- Footer ---------- */
.demo-footer {
    margin-top: 45px;
    padding-top: 18px;
    border-top: 1px solid rgba(255,255,255,0.07);
    color: #667084;
    font-size: 0.75rem;
}
</style>
""",
    unsafe_allow_html=True,
)


# ============================================================
# HELPERS
# ============================================================

STRUCTURED_EXTENSIONS = {
    ".csv",
    ".xlsx",
    ".json",
    ".xml",
    ".txt",
    ".md",
}

IMAGE_EXTENSIONS = {
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
}


def friendly_error(error):
    """Convert technical API errors into useful UI messages."""
    text = str(error)
    lower = text.lower()

    if "ollama is not installed" in lower or "python package is missing" in lower:
        return "Install the Ollama Python dependency with: pip install -r requirements.txt"

    if any(term in lower for term in ("connection refused", "failed to connect", "could not connect")):
        return (
            "Ollama is not responding. Open the Ollama desktop app and retry. "
            "Run `ollama list` in a terminal to confirm the model is installed."
        )

    if "not found" in lower and "model" in lower:
        return "The configured Ollama model is not installed. Run `ollama pull qwen3-vl:4b` or update OLLAMA_MODEL."

    if "validationresult" in lower:
        return (
            "Validation schema mismatch detected. "
            "INDUSIQ preserved the source batch, but this product needs "
            "a validation-engine compatibility check."
        )

    return text


def safe_attr(obj, name, default=None):
    """Safely read attributes from Pydantic models or plain objects."""
    try:
        return getattr(obj, name, default)
    except Exception:
        return default


def safe_model_dump(obj):
    if hasattr(obj, "model_dump"):
        try:
            return obj.model_dump()
        except Exception:
            pass

    if hasattr(obj, "dict"):
        try:
            return obj.dict()
        except Exception:
            pass

    return obj


def validation_flags(result):
    """
    Compatibility layer for different ValidationResult versions.

    Older versions of the project may expose only `valid`, while newer
    versions expose `requires_review` and `issues`.
    """
    valid = bool(safe_attr(result, "valid", True))
    requires_review = bool(safe_attr(result, "requires_review", False))

    raw_issues = safe_attr(result, "issues", []) or []
    try:
        issues = [
            safe_model_dump(issue)
            for issue in raw_issues
        ]
    except Exception:
        issues = []

    if not isinstance(issues, list):
        issues = []

    if issues:
        # High/medium validation findings should not silently appear verified.
        requires_review = True

    return valid, requires_review, issues


def refresh_catalog(products):
    """Recalculate quality, validation and review state safely."""
    for product in products:
        try:
            product.completeness_score = calculate_product_completeness(product)
        except Exception:
            product.completeness_score = safe_attr(
                product, "completeness_score", 0.0
            )

        try:
            result = validate_product(product)
            valid, requires_review, issues = validation_flags(result)

            product.validation_status = (
                "VERIFIED"
                if valid and not requires_review
                else ("INVALID" if not valid else "REVIEW")
            )
            product.validation_issues = issues
        except Exception:
            # Do not destroy an otherwise usable catalog because the optional
            # validation layer has a schema/version mismatch.
            product.validation_status = safe_attr(
                product,
                "validation_status",
                "REVIEW",
            )
            product.validation_issues = safe_attr(
                product,
                "validation_issues",
                [],
            ) or []

        attributes = safe_attr(product, "attributes", []) or []

        product.conflict_count = sum(
            1
            for attribute in attributes
            if safe_attr(attribute, "conflict", None) is not None
        )

        existing_review = bool(
            safe_attr(product, "needs_review", False)
        )

        product.review_status = (
            "REVIEW"
            if product.conflict_count
            or existing_review
            or product.validation_status in {"REVIEW", "INVALID"}
            else "VERIFIED"
        )

    return products


def evidence_sources(product):
    sources = []
    for metadata in safe_attr(product, "source_metadata", []) or []:
        if metadata not in sources:
            sources.append(metadata)
    return sources


def product_status(product):
    if safe_attr(product, "review_status", "") == "VERIFIED":
        return "VERIFIED"

    if safe_attr(product, "conflict_count", 0):
        return "CONFLICT"

    if safe_attr(product, "needs_review", False):
        return "REVIEW"

    if safe_attr(product, "validation_status", "") in {"REVIEW", "INVALID"}:
        return "REVIEW"

    return "VERIFIED"


def status_badge(status):
    if status == "VERIFIED":
        return '<span class="status-verified">✓ VERIFIED</span>'
    if status == "CONFLICT":
        return '<span class="status-conflict">⚠ CONFLICT</span>'
    return '<span class="status-review">◐ NEEDS REVIEW</span>'


def metric_card(label, value, caption=""):
    return f"""
    <div class="kpi-card">
        <div class="kpi-label">{label}</div>
        <div class="kpi-value">{value}</div>
        <div class="kpi-caption">{caption}</div>
    </div>
    """


def render_attribute(attribute):
    status = str(
        safe_attr(attribute, "status", "UNKNOWN")
    )

    confidence_value = safe_attr(attribute, "confidence", 0.0) or 0.0
    try:
        confidence = f"{float(confidence_value) * 100:.1f}%"
    except Exception:
        confidence = "—"

    value = safe_attr(attribute, "value", None)
    normalized = safe_attr(attribute, "normalized_value", None)
    unit = safe_attr(attribute, "unit", None)
    decision_reason = safe_attr(attribute, "decision_reason", None)
    conflict = safe_attr(attribute, "conflict", None)
    evidence_items = safe_attr(attribute, "evidence", []) or []

    st.write(f"**Value:** {value or 'Unknown'}")

    if normalized is not None:
        st.caption(
            f"Normalized value: {normalized}"
            + (f" {unit}" if unit else "")
        )

    st.write(f"**Status:** `{status}`")
    st.write(f"**Confidence:** {confidence}")

    if decision_reason:
        st.info(f"**Decision:** {decision_reason}")

    if conflict:
        candidates = safe_attr(conflict, "candidates", []) or []

        st.markdown(
            f"""
            <div class="conflict-box">
                <b>⚠ Conflict detected</b><br>
                {len(candidates)} source observations disagree.
            </div>
            """,
            unsafe_allow_html=True,
        )

        selected_value = safe_attr(
            conflict, "selected_value", value
        )
        reason = safe_attr(conflict, "reason", "No reason recorded.")

        st.write(f"**Selected value:** {selected_value}")
        st.write(f"**Reconciliation reason:** {reason}")

        st.write("**Competing source values**")

        for candidate in candidates:
            candidate_value = safe_attr(candidate, "value", "Unknown")
            source_name = safe_attr(
                candidate, "source_name", "Unknown source"
            )
            authority = safe_attr(
                candidate, "authority", "unknown"
            )
            reliability = safe_attr(
                candidate, "source_reliability", 0.0
            ) or 0.0

            try:
                reliability_text = f"{float(reliability):.0%}"
            except Exception:
                reliability_text = "—"

            st.write(
                f"- **{candidate_value}** — {source_name} "
                f"({authority}, reliability {reliability_text})"
            )

    st.markdown("### Evidence")

    if not evidence_items:
        st.warning("No source evidence is available.")
        return

    for evidence in evidence_items:
        page = safe_attr(evidence, "page", None)
        location = safe_attr(evidence, "location", None)

        suffix = ""
        if page:
            suffix = f", page {page}"
        elif location:
            suffix = f", {location}"

        source_name = safe_attr(
            evidence, "source_name", "Unknown source"
        )
        text = (
            safe_attr(evidence, "text", None)
            or value
            or "No text captured"
        )
        method = safe_attr(
            evidence, "extraction_method", "unknown"
        )
        reliability = safe_attr(
            evidence, "source_reliability", 0.0
        ) or 0.0

        try:
            reliability_text = f"{float(reliability):.0%}"
        except Exception:
            reliability_text = "—"

        st.markdown(
            f"""
            <div class="evidence-box">
                <b>{source_name}{suffix}</b><br>
                {text}
                <div style="color:#70798b;font-size:0.72rem;margin-top:5px;">
                    method={method} · source reliability={reliability_text}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_product_summary(product):
    name = safe_attr(product, "product_name", "Unnamed product")
    model = (
        safe_attr(product, "model", None)
        or safe_attr(product, "sku", None)
        or "—"
    )

    completeness = safe_attr(product, "completeness_score", 0.0) or 0.0
    confidence = safe_attr(product, "overall_confidence", 0.0) or 0.0
    sources = safe_attr(product, "source_count", 0)
    conflicts = safe_attr(product, "conflict_count", 0)

    st.markdown(
        f"""
        <div class="hero" style="padding:22px 25px;">
            <div class="hero-kicker">PRODUCT INTELLIGENCE</div>
            <div style="font-size:1.8rem;font-weight:800;margin-top:7px;">
                {name}
            </div>
            <div style="color:#8993a6;margin-top:5px;">
                Model / SKU: {model}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.markdown(
        metric_card(
            "Completeness",
            f"{float(completeness):.1f}%",
            "Commerce schema coverage",
        ),
        unsafe_allow_html=True,
    )
    c2.markdown(
        metric_card(
            "Confidence",
            f"{float(confidence):.1%}",
            "Evidence-backed trust",
        ),
        unsafe_allow_html=True,
    )
    c3.markdown(
        metric_card(
            "Sources",
            sources,
            "Independent observations",
        ),
        unsafe_allow_html=True,
    )
    c4.markdown(
        metric_card(
            "Conflicts",
            conflicts,
            "Values requiring reconciliation",
        ),
        unsafe_allow_html=True,
    )


def commerce_readiness(product):
    completeness = safe_attr(product, "completeness_score", 0.0) or 0.0
    needs_review = bool(safe_attr(product, "needs_review", False))
    conflicts = int(safe_attr(product, "conflict_count", 0) or 0)

    return (
        float(completeness) >= 90
        and not needs_review
        and conflicts == 0
    )


def render_source_traceability(product):
    st.markdown("### 🔗 Source Traceability")
    st.caption(
        "Every unified product should retain provenance back to the "
        "original product source."
    )

    sources = evidence_sources(product)

    if not sources:
        st.info("No source metadata available.")
        return

    for source in sources:
        filename = source.get("filename", "Unknown")
        source_type = source.get("source_type", "unknown")
        authority = source.get("authority", "unknown")
        reliability = source.get("reliability", 0.0)

        st.markdown(
            f"""
            <div class="feature-card" style="margin-bottom:10px;">
                <b>📄 {filename}</b><br>
                <span style="color:#8d96a8;">
                    {source_type} · authority={authority} ·
                    reliability={float(reliability):.0%}
                </span>
            </div>
            """,
            unsafe_allow_html=True,
        )


# ============================================================
# SIDEBAR NAVIGATION
# ============================================================

st.sidebar.markdown(
    """
    <div class="sidebar-brand">
        <div class="logo">🏭</div>
        <div class="name">INDUSIQ</div>
        <div class="tag">Industrial Product Intelligence</div>
    </div>
    """,
    unsafe_allow_html=True,
)

page = st.sidebar.radio(
    "Navigate",
    [
        "Command Center",
        "Upload & Analyze",
        "Catalog Dashboard",
        "Product Intelligence",
        "Needs Review",
        "Commerce Export",
    ],
)

st.sidebar.divider()

try:
    sidebar_products = load_products()
except Exception:
    sidebar_products = []

sidebar_reviews = sum(
    1
    for p in sidebar_products
    if safe_attr(p, "review_status", "") != "VERIFIED"
    and (
        safe_attr(p, "needs_review", False)
        or safe_attr(p, "conflict_count", 0)
        or safe_attr(p, "validation_status", "")
        in {"REVIEW", "INVALID"}
    )
)

sidebar_conflicts = sum(
    int(safe_attr(p, "conflict_count", 0) or 0)
    for p in sidebar_products
    if safe_attr(p, "review_status", "") != "VERIFIED"
)

st.sidebar.metric("Unified products", len(sidebar_products))
st.sidebar.metric("Needs review", sidebar_reviews)

if sidebar_conflicts:
    st.sidebar.warning(
        f"{sidebar_conflicts} unresolved conflict(s)"
    )
else:
    st.sidebar.success("No unresolved conflicts")

st.sidebar.caption(
    "Evidence-backed • explainable • commerce-ready"
)


# ============================================================
# GLOBAL HEADER
# ============================================================

st.markdown(
    """
    <div class="hero">
        <div class="hero-kicker">AI-POWERED PRODUCT INTELLIGENCE</div>
        <div class="hero-title">
            From fragmented product data<br>
            to trusted commerce intelligence.
        </div>
        <div class="hero-subtitle">
            INDUSIQ ingests industrial product information from multiple
            formats, reconciles conflicting values, validates technical
            attributes, preserves evidence and produces commerce-ready
            catalog records.
        </div>
        <div style="margin-top:16px;">
            <span class="hero-pill">📥 Multi-format ingestion</span>
            <span class="hero-pill">🧠 Ollama local AI</span>
            <span class="hero-pill">⚖ Conflict reconciliation</span>
            <span class="hero-pill">🔗 Evidence traceability</span>
            <span class="hero-pill">📦 Commerce export</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# PAGE: COMMAND CENTER
# ============================================================

if page == "Command Center":
    products = sidebar_products

    st.markdown("## 🎯 Command Center")
    st.caption(
        "A judge-friendly overview of what INDUSIQ has learned, "
        "what it trusts and what still needs human attention."
    )

    if products:
        total_products = len(products)
        total_sources = sum(
            int(safe_attr(p, "source_count", 0) or 0)
            for p in products
        )
        total_attributes = sum(
            len(safe_attr(p, "attributes", []) or [])
            for p in products
        )
        enriched = sum(
            int(safe_attr(p, "ai_enriched_field_count", 0) or 0)
            for p in products
        )
        conflicts = sum(
            int(safe_attr(p, "conflict_count", 0) or 0)
            for p in products
           if safe_attr(p, "review_status", "") != "VERIFIED"
        )
        reviews = sum(
            1 for p in products
            if safe_attr(p, "needs_review", False)
        )

        avg_complete = sum(
            float(safe_attr(p, "completeness_score", 0.0) or 0.0)
            for p in products
        ) / total_products

        avg_conf = sum(
            float(safe_attr(p, "overall_confidence", 0.0) or 0.0)
            for p in products
        ) / total_products

        kpis = st.columns(6)

        values = [
            ("Products", total_products, "Unified records"),
            ("Sources", total_sources, "Evidence inputs"),
            ("Completeness", f"{avg_complete:.1f}%", "Average catalog coverage"),
            ("Confidence", f"{avg_conf:.1%}", "Average trust score"),
            ("Conflicts", conflicts, "Detected disagreements"),
            ("Review", reviews, "Human attention"),
        ]

        for column, (label, value, caption) in zip(kpis, values):
            column.markdown(
                metric_card(label, value, caption),
                unsafe_allow_html=True,
            )

        st.markdown("## 🔄 Intelligence Pipeline")

        stages = st.columns(5)

        pipeline_cards = [
            ("📥", "INGEST", "Any product source"),
            ("🧹", "NORMALIZE", "Units & schemas"),
            ("⚖️", "RECONCILE", "Cross-source matching"),
            ("✓", "VALIDATE", "Rules + evidence"),
            ("📦", "EXPORT", "Commerce-ready"),
        ]

        for col, (icon, title, text) in zip(stages, pipeline_cards):
            col.markdown(
                f"""
                <div class="feature-card">
                    <div class="feature-icon">{icon}</div>
                    <div class="feature-title">{title}</div>
                    <div class="feature-text">{text}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown("## ⚡ Attention Center")

        review_products = [
           p for p in products
           if safe_attr(p, "review_status", "") != "VERIFIED"
           and (
           safe_attr(p, "needs_review", False)
           or safe_attr(p, "conflict_count", 0)
           )
        ]

        if review_products:
            for product in review_products[:5]:
                name = safe_attr(
                    product, "product_name", "Unnamed product"
                )
                conflicts_for_product = int(
                    safe_attr(product, "conflict_count", 0) or 0
                )
                completeness = float(
                    safe_attr(product, "completeness_score", 0.0)
                    or 0.0
                )

                st.warning(
                    f"**{name}** · "
                    f"{conflicts_for_product} conflict(s) · "
                    f"{completeness:.1f}% complete"
                )
        else:
            st.success(
                "✓ No products currently require human attention."
            )

        ready_count = sum(
            1 for p in products if commerce_readiness(p)
        )

        st.markdown("## 📦 Commerce Readiness")

        readiness = ready_count / total_products if total_products else 0

        st.progress(
            min(max(readiness, 0.0), 1.0),
            text=(
                f"{ready_count}/{total_products} products are currently "
                "commerce-ready."
            ),
        )

        st.info(
            "Commerce-ready = ≥90% completeness + no unresolved conflicts "
            "+ no active review state."
        )

    else:
        st.markdown(
            """
            <div class="upload-card">
                <div style="font-size:2.4rem;">🚀</div>
                <h2>Build your first trusted catalog</h2>
                <p style="color:#8f98aa;">
                    Upload CSV, XLSX, JSON, XML, TXT, PDF, DOCX or product
                    images. INDUSIQ will turn the sources into unified
                    product intelligence.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if st.button(
            "📥 Go to Upload & Analyze",
            type="primary",
            use_container_width=False,
        ):
            st.info("Select 'Upload & Analyze' from the sidebar.")


# ============================================================
# PAGE: UPLOAD
# ============================================================

elif page == "Upload & Analyze":
    st.markdown("## 📥 Upload & Analyze")
    st.caption(
        "Upload structured or unstructured industrial product information. "
        "INDUSIQ normalizes structured data first, then selectively uses Ollama "
        "to enrich evidence-supported missing required fields."
    )

    st.markdown(
        """
        <div class="upload-card">
            <div style="font-size:2.2rem;">📦</div>
            <h2 style="margin:6px 0;">Ingest anything.</h2>
            <p style="color:#8e97a9;">
                Bring fragmented supplier, catalog and technical data into
                one evidence-backed product intelligence layer.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    authority_labels = {
        "Unknown / mixed": "unknown",
        "Manufacturer technical": "manufacturer_technical",
        "Manufacturer website": "manufacturer_website",
        "Official catalog": "official_catalog",
        "Internal database": "internal_database",
        "Supplier": "supplier",
        "Distributor": "distributor",
        "Third party": "third_party",
    }

    authority_label = st.selectbox(
        "Source authority for this upload batch",
        list(authority_labels),
    )

    uploaded_files = st.file_uploader(
        "Upload product sources",
        type=[
            "pdf",
            "docx",
            "csv",
            "xlsx",
            "json",
            "xml",
            "txt",
            "md",
            "jpg",
            "jpeg",
            "png",
            "webp",
        ],
        accept_multiple_files=True,
        help="You can upload multiple source formats in one batch.",
    )

    use_ai = st.checkbox(
        "Enable Ollama AI enrichment + unstructured extraction",
        value=True,
        help=(
            "Structured files are parsed deterministically first. Ollama is then "
            "used selectively for missing required fields when source evidence "
            "can support enrichment."
        ),
    )

    if uploaded_files:
        st.success(f"{len(uploaded_files)} source(s) ready.")

        route_columns = st.columns(
            min(max(len(uploaded_files), 1), 4)
        )

        for index, file in enumerate(uploaded_files):
            suffix = Path(file.name).suffix.lower()

            if suffix in STRUCTURED_EXTENSIONS:
                mode = "DETERMINISTIC"
                icon = "⚡"
            elif suffix in IMAGE_EXTENSIONS:
                mode = "OLLAMA VISION"
                icon = "👁️"
            else:
                mode = "OLLAMA AI"
                icon = "🧠"

            route_columns[index % len(route_columns)].markdown(
                f"""
                <div class="route-chip">
                    {icon} <b>{file.name}</b><br>
                    <span style="color:#788295;">{mode}</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

        if st.button(
            "🚀 Analyze Product Data",
            type="primary",
            use_container_width=True,
        ):
            all_products = load_products()
            progress = st.progress(0)
            successes = 0
            failures = []
            total_ai_enriched = 0

            for index, uploaded_file in enumerate(uploaded_files):
                upload_path = Path("data/uploads")
                upload_path.mkdir(parents=True, exist_ok=True)

                # Avoid collisions while retaining readable filenames.
                file_path = upload_path / uploaded_file.name
                file_path.write_bytes(
                    uploaded_file.getbuffer()
                )

                try:
                    with st.spinner(
                        f"Processing {uploaded_file.name}..."
                    ):
                        source = parse_file(str(file_path))

                        # Keep the parser contract unchanged and set the
                        # authority at the UI/pipeline boundary.
                        from schemas.source import SourceAuthority

                        source.authority = SourceAuthority(
                            authority_labels[authority_label]
                        )

                        products_from_source = process_source(
                            source,
                            file_path=str(file_path),
                            use_ai=use_ai,
                        )

                        all_products = merge_into_catalog(
                            all_products,
                            products_from_source,
                        )

                    st.success(
                        f"✓ {uploaded_file.name}: "
                        f"{len(products_from_source)} product(s) detected."
                    )
                    successes += 1

                except Exception as error:
                    message = friendly_error(error)
                    failures.append(
                        {
                            "filename": uploaded_file.name,
                            "error": message,
                        }
                    )

                    st.error(
                        f"✗ {uploaded_file.name}: {message}"
                    )

                progress.progress(
                    (index + 1) / len(uploaded_files)
                )

                time.sleep(0.15)

            all_products = refresh_catalog(all_products)
            save_products(all_products)
            st.session_state["catalog_updated"] = True


            st.success(
                f"Catalog now contains **{len(all_products)} unified "
                "product(s)**."
            )

            st.write(
                f"Processed successfully: "
                f"**{successes}/{len(uploaded_files)}**"
            )

            if failures:
                st.warning(
                    "Some sources failed independently. "
                    "The rest of the batch was preserved."
                )

                with st.expander("View failed sources"):
                    for failure in failures:
                        st.write(
                            f"**{failure['filename']}** — "
                            f"{failure['error']}"
                        )

            st.rerun()
# ============================================================
# PAGE: CATALOG DASHBOARD
# ============================================================

elif page == "Catalog Dashboard":
    products = load_products()

    st.markdown("## 📊 Catalog Intelligence")
    st.caption(
        "See how much product information INDUSIQ has unified, enriched "
        "and validated."
    )

    if not products:
        st.info("No products analyzed yet.")
    else:
        total_products = len(products)
        total_sources = sum(
            int(safe_attr(p, "source_count", 0) or 0)
            for p in products
        )
        total_attributes = sum(
            len(safe_attr(p, "attributes", []) or [])
            for p in products
        )
        enriched = sum(
            int(safe_attr(p, "ai_enriched_field_count", 0) or 0)
            for p in products
        )
        conflicts = sum(
            int(safe_attr(p, "conflict_count", 0) or 0)
            for p in products
        )
        reviews = sum(
            1
            for p in products
            if safe_attr(p, "needs_review", False)
        )

        avg_complete = sum(
            float(
                safe_attr(p, "completeness_score", 0.0)
                or 0.0
            )
            for p in products
        ) / total_products

        avg_conf = sum(
            float(
                safe_attr(p, "overall_confidence", 0.0)
                or 0.0
            )
            for p in products
        ) / total_products

        cols = st.columns(7)

        metrics = [
            ("Products", total_products, "Unified"),
            ("Sources", total_sources, "Provenance"),
            ("Attributes", total_attributes, "Technical"),
            ("Enriched", enriched, "AI candidates"),
            ("Conflicts", conflicts, "Reconciliation"),
            ("Review", reviews, "Human attention"),
            ("Trust", f"{avg_conf:.0%}", "Average confidence"),
        ]

        for col, (label, value, caption) in zip(cols, metrics):
            col.markdown(
                metric_card(label, value, caption),
                unsafe_allow_html=True,
            )

        st.divider()

        search = st.text_input(
            "🔎 Search catalog",
            placeholder="Product name, SKU, model or category...",
        )

        filtered = products

        if search.strip():
            needle = search.strip().lower()

            filtered = [
                p for p in products
                if needle in str(
                    safe_attr(p, "product_name", "")
                ).lower()
                or needle in str(
                    safe_attr(p, "sku", "")
                ).lower()
                or needle in str(
                    safe_attr(p, "model", "")
                ).lower()
                or needle in str(
                    safe_attr(p, "category", "")
                ).lower()
            ]

        rows = []

        for product in filtered:
            status = product_status(product)

            rows.append(
                {
                    "Product": safe_attr(
                        product, "product_name", "—"
                    ),
                    "SKU": safe_attr(product, "sku", None) or "—",
                    "Model": safe_attr(product, "model", None) or "—",
                    "Category": safe_attr(
                        product, "category", None
                    ) or "—",
                    "Sources": safe_attr(
                        product, "source_count", 0
                    ),
                    "Completeness": (
                        f"{float(safe_attr(product, 'completeness_score', 0.0) or 0.0):.1f}%"
                    ),
                    "Confidence": (
                        f"{float(safe_attr(product, 'overall_confidence', 0.0) or 0.0):.1%}"
                    ),
                    "Conflicts": safe_attr(
                        product, "conflict_count", 0
                    ),
                    "Status": status,
                }
            )

        st.dataframe(
            rows,
            use_container_width=True,
            hide_index=True,
        )

        st.divider()

        st.markdown("## 📦 Commerce Readiness")

        ready = [
            p for p in products
            if commerce_readiness(p)
        ]

        readiness = len(ready) / len(products)

        st.progress(
            readiness,
            text=(
                f"{len(ready)}/{len(products)} products meet "
                "the default commerce-readiness threshold."
            ),
        )

        st.caption(
            "Default threshold: ≥90% complete, no unresolved conflicts, "
            "and no active review state."
        )

        c1, c2, c3, c4 = st.columns(4)

        with c1:
            st.download_button("⬇ JSON", data=json_bytes(products), file_name="INDUSIQ_catalog.json", mime="application/json", use_container_width=True)
        with c2:
            st.download_button("⬇ CSV", data=csv_bytes(products), file_name="INDUSIQ_catalog.csv", mime="text/csv", use_container_width=True)
        with c3:
            st.download_button("⬇ XLSX", data=xlsx_bytes(products), file_name="INDUSIQ_catalog.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)
        with c4:
            st.download_button("⬇ PDF", data=pdf_bytes(products), file_name="INDUSIQ_catalog.pdf", mime="application/pdf", use_container_width=True)


# ============================================================
# PAGE: PRODUCT INTELLIGENCE
# ============================================================

elif page == "Product Intelligence":
    products = load_products()

    st.markdown("## 🔍 Product Intelligence")
    st.caption(
        "Explore the evidence, confidence, conflicts and commerce schema "
        "behind a single unified product."
    )

    if not products:
        st.info("No products available.")
    else:
        selected = st.selectbox(
            "Select product",
            range(len(products)),
            format_func=lambda i: (
                f"{safe_attr(products[i], 'product_name', 'Unnamed')}"
                f" — "
                f"{safe_attr(products[i], 'model', None) or safe_attr(products[i], 'sku', None) or 'no model'}"
            ),
        )

        product = products[selected]

        render_product_summary(product)

        manufacturer = safe_attr(
            product, "manufacturer", None
        ) or "Unknown"
        sku = safe_attr(product, "sku", None) or "Unknown"
        model = safe_attr(product, "model", None) or "Unknown"
        category = safe_attr(product, "category", None) or "Unknown"

        c1, c2 = st.columns(2)

        with c1:
            st.markdown("### Product Identity")
            st.write(f"**Manufacturer:** {manufacturer}")
            st.write(f"**SKU:** {sku}")
            st.write(f"**Model:** {model}")
            st.write(f"**Category:** {category}")

        with c2:
            st.markdown("### Trust State")
            st.markdown(
                status_badge(product_status(product)),
                unsafe_allow_html=True,
            )

            if commerce_readiness(product):
                st.success(
                    "This product currently meets the default "
                    "commerce-readiness threshold."
                )
            else:
                st.warning(
                    "This product is not yet commerce-ready."
                )

        st.divider()

        required = required_attributes_for(category)

        attributes = safe_attr(product, "attributes", []) or []

        present = {
            safe_attr(attribute, "name", "")
            for attribute in attributes
            if safe_attr(attribute, "value", None)
            not in (None, "")
        }

        missing = [
            item for item in required
            if item not in present
        ]

        present_required = len(
            present & set(required)
        )

        st.markdown("### 🧾 Commerce Schema")

        st.progress(
            present_required / len(required)
            if required
            else 1.0,
            text=(
                f"{present_required}/{len(required)} required "
                "attributes present."
            ),
        )

        if missing:
            st.warning(
                "Missing required attributes: "
                + ", ".join(missing)
            )

            if st.button(
                "✨ AI Enrich Missing Fields",
                help=(
                    "Uses Ollama only for missing fields and does not "
                    "overwrite existing source-backed values."
                ),
            ):
                evidence_text = "\n".join(
                    safe_attr(evidence, "text", "")
                    for attribute in attributes
                    for evidence in (
                        safe_attr(attribute, "evidence", [])
                        or []
                    )
                    if safe_attr(evidence, "text", None)
                )

                try:
                    enrichment = enrich_product(
                        safe_model_dump(product),
                        missing,
                        evidence_text,
                    )

                    product = apply_enrichment(
                        product,
                        enrichment,
                    )

                    refresh_catalog([product])
                    save_products(products)

                    st.success(
                        f"AI enrichment completed. "
                        f"{len(enrichment)} candidate field(s) returned."
                    )

                    st.rerun()

                except Exception as error:
                    st.error(
                        "AI enrichment failed: "
                        + friendly_error(error)
                    )

        if st.button(
            "🧠 AI Validate This Product",
            help="Ask the configured local Ollama model to review the product.",
        ):
            try:
                result = ai_validate_product(
                    safe_model_dump(product)
                )

                st.session_state[
                    "ai_validation_result"
                ] = result

            except Exception as error:
                st.error(
                    "AI validation failed: "
                    + friendly_error(error)
                )

        if "ai_validation_result" in st.session_state:
            st.markdown("### 🤖 AI Validation Review")
            st.json(
                st.session_state["ai_validation_result"]
            )

        st.divider()

        st.markdown("## ⚙ Technical Attributes")

        if not attributes:
            st.info("No technical attributes were extracted.")
        else:
            for attribute in attributes:
                needs_review = bool(
                    safe_attr(attribute, "needs_review", False)
                )

                icon = "⚠️" if needs_review else "✓"

                name = safe_attr(
                    attribute, "name", "Unknown attribute"
                )
                value = safe_attr(
                    attribute, "value", None
                ) or "Unknown"

                confidence = safe_attr(
                    attribute, "confidence", 0.0
                ) or 0.0

                with st.expander(
                    f"{icon} {name} — {value} "
                    f"({float(confidence):.0%})"
                ):
                    render_attribute(attribute)

        st.divider()

        render_source_traceability(product)

        validation_issues = (
            safe_attr(product, "validation_issues", [])
            or []
        )

        if validation_issues:
            st.divider()
            st.markdown("### 🛡 Validation Findings")

            for issue in validation_issues:
                severity = str(
                    issue.get("severity", "LOW")
                ).upper()

                text = (
                    f"**{issue.get('attribute', '')}** — "
                    f"{issue.get('message', '')}"
                )

                if severity == "HIGH":
                    st.error(text)
                elif severity == "MEDIUM":
                    st.warning(text)
                else:
                    st.info(text)


# ============================================================
# PAGE: NEEDS REVIEW
# ============================================================

elif page == "Needs Review":
    products = load_products()

    st.markdown("## ⚠️ Human Review Queue")
    st.caption(
        "INDUSIQ intentionally exposes uncertainty instead of hiding it. "
        "Reviewers can inspect the evidence before approving a product."
    )

    review_products = [
    product
    for product in products
    if safe_attr(product, "review_status", "") != "VERIFIED"
    and (
        safe_attr(product, "needs_review", False)
        or safe_attr(product, "conflict_count", 0)
        or safe_attr(product, "validation_status", "")
        in {"REVIEW", "INVALID"}
    )
]

    if not review_products:
        st.success(
            "✓ No products currently require human review."
        )
    else:
        st.warning(
            f"{len(review_products)} product(s) require attention."
        )

        for index, product in enumerate(review_products):
            product_name = safe_attr(
                product, "product_name", "Unnamed product"
            )

            conflict_count = int(
                safe_attr(product, "conflict_count", 0) or 0
            )

            with st.expander(
                f"⚠ {product_name} — "
                f"{conflict_count} conflict(s)",
                expanded=index == 0,
            ):
                c1, c2, c3 = st.columns(3)

                c1.metric(
                    "Completeness",
                    f"{float(safe_attr(product, 'completeness_score', 0.0) or 0.0):.1f}%",
                )
                c2.metric(
                    "Confidence",
                    f"{float(safe_attr(product, 'overall_confidence', 0.0) or 0.0):.1%}",
                )
                c3.metric(
                    "Conflicts",
                    conflict_count,
                )

                review_reasons = (
                    safe_attr(product, "review_reasons", [])
                    or []
                )

                if review_reasons:
                    st.markdown("### Why this needs review")
                    for reason in review_reasons:
                        st.write(f"• {reason}")

                attributes = (
                    safe_attr(product, "attributes", [])
                    or []
                )

                for attribute in attributes:
                    if not safe_attr(
                        attribute, "needs_review", False
                    ):
                        continue

                    name = safe_attr(
                        attribute, "name", "Unknown"
                    )
                    value = safe_attr(
                        attribute, "value", None
                    ) or "Unknown"

                    st.markdown(
                        f"### ⚠ {name}: `{value}`"
                    )

                    conflict = safe_attr(
                        attribute, "conflict", None
                    )

                    if conflict:
                        st.markdown(
                            "**Competing source observations**"
                        )

                        for candidate in (
                            safe_attr(
                                conflict,
                                "candidates",
                                [],
                            )
                            or []
                        ):
                            st.write(
                                f"- **{safe_attr(candidate, 'value', 'Unknown')}** "
                                f"from **{safe_attr(candidate, 'source_name', 'Unknown')}** "
                                f"(reliability "
                                f"{float(safe_attr(candidate, 'source_reliability', 0.0) or 0.0):.0%})"
                            )

                        st.write(
                            "**Reconciliation:** "
                            + str(
                                safe_attr(
                                    conflict,
                                    "reason",
                                    "No reason recorded.",
                                )
                            )
                        )

                st.divider()

                button_cols = st.columns(2)

                with button_cols[0]:
                    if st.button(
                        "✓ Mark as verified",
                        key=f"verify_{safe_attr(product, 'product_id', index)}",
                        use_container_width=True,
                    ):
                        # --------------------------------------------------
                        # MANUAL APPROVAL
                        # --------------------------------------------------
                        # Changing only product.review_status is not enough:
                        # the underlying attribute conflicts can make
                        # needs_review/conflict_count become active again
                        # after the catalog is reloaded.
                        product.review_status = "VERIFIED"
                        product.review_reasons = []

                        # The reviewer explicitly approved this product.
                        product.validation_status = "VERIFIED"
                        product.validation_issues = []

                        # Resolve the active attribute-level conflicts while
                        # preserving all evidence and competing candidates.
                        attributes_to_verify = (
                            safe_attr(product, "attributes", []) or []
                        )

                        for attribute in attributes_to_verify:
                            if safe_attr(attribute, "conflict", None) is not None:
                                attribute.conflict = None

                            try:
                                attribute.status = "VERIFIED"
                            except Exception:
                                pass

                            try:
                                attribute.validation_status = "VERIFIED"
                            except Exception:
                                pass

                        # Recalculate the active conflict count.
                        product.conflict_count = sum(
                            1
                            for attribute in attributes_to_verify
                            if safe_attr(attribute, "conflict", None) is not None
                        )

                        # Explicit approval means there are no active
                        # review reasons left for this product.
                        product.review_status = "VERIFIED"
                        product.review_reasons = []

                        save_products(products)

                        st.success(
                            f"✓ {product_name} marked as verified and removed "
                            "from the active review/conflict queue."
                        )
                        st.rerun()

                with button_cols[1]:
                    st.info(
                        "Review the evidence above before approving."
                    )


# ============================================================
# PAGE: COMMERCE EXPORT
# ============================================================

elif page == "Commerce Export":
    products = load_products()

    st.markdown("## 📦 Commerce-Ready Export")
    st.caption(
        "Export the unified product catalog for downstream commerce, "
        "PIM, ERP, marketplace or internal workflows."
    )

    if not products:
        st.info("No products available for export.")
    else:
        ready = [
            p for p in products
            if commerce_readiness(p)
        ]

        review = [
            p for p in products
            if p not in ready
        ]

        c1, c2, c3 = st.columns(3)

        c1.markdown(
            metric_card(
                "Total",
                len(products),
                "Unified products",
            ),
            unsafe_allow_html=True,
        )

        c2.markdown(
            metric_card(
                "Commerce Ready",
                len(ready),
                "Meets quality threshold",
            ),
            unsafe_allow_html=True,
        )

        c3.markdown(
            metric_card(
                "Needs Attention",
                len(review),
                "Review before publishing",
            ),
            unsafe_allow_html=True,
        )

        st.divider()

        st.markdown("### 🚦 Publication Gate")

        if review:
            st.warning(
                f"{len(review)} product(s) are not currently "
                "recommended for automatic publication."
            )

            with st.expander("View products blocked from publication"):
                for product in review:
                    st.write(
                        f"• **{safe_attr(product, 'product_name', 'Unnamed')}** — "
                        f"{product_status(product)}"
                    )
        else:
            st.success(
                "✓ All products currently satisfy the publication gate."
            )

        st.divider()

        st.markdown("### Download Catalog")

        d1, d2, d3, d4 = st.columns(4)

        with d1:
            st.download_button(
                "⬇ Export JSON",
                data=json_bytes(products),
                file_name="INDUSIQ_commerce_catalog.json",
                mime="application/json",
                use_container_width=True,
            )

        with d2:
            st.download_button("⬇ Export CSV", data=csv_bytes(products), file_name="INDUSIQ_commerce_catalog.csv", mime="text/csv", use_container_width=True)
        with d3:
            st.download_button("⬇ Export XLSX", data=xlsx_bytes(products), file_name="INDUSIQ_commerce_catalog.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)
        with d4:
            st.download_button("⬇ Export PDF", data=pdf_bytes(products), file_name="INDUSIQ_commerce_catalog.pdf", mime="application/pdf", use_container_width=True)

        st.divider()

        st.markdown("### Example Commerce Record")

        example = ready[0] if ready else products[0]

        st.json(
            safe_model_dump(example)
        )

        st.markdown(
            """
            <div class="demo-footer">
                <b>INDUSIQ</b> · Evidence-backed industrial product
                intelligence · Extract → Normalize → Reconcile → Validate
                → Review → Export
            </div>
            """,
            unsafe_allow_html=True,
        )