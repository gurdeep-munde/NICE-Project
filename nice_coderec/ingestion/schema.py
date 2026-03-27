from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, model_validator


class CodeSystem(str, Enum):
    SNOMED_CT = "SNOMED_CT"
    OPCS4 = "OPCS4"
    EMIS_PROD = "EMIS_PROD"


class CodeType(str, Enum):
    DIAGNOSIS = "diagnosis"
    PROCEDURE = "procedure"
    MEDICATION = "medication"
    MEASUREMENT = "measurement"
    DEMOGRAPHIC = "demographic"


class ClinicalCode(BaseModel):
    # Core identity
    code_id: str = Field(description="The raw code value (e.g. SNOMED concept ID, OPCS code, EMIS product code)")
    code_system: CodeSystem
    code_type: CodeType

    # Description
    term: str = Field(description="Primary human-readable term for this code")
    alt_terms: list[str] = Field(default_factory=list, description="Synonyms or alternative descriptions")

    # Clinical grouping
    domain: Optional[str] = Field(default=None, description="Clinical domain, e.g. 'bmi', 't2dm', 'hypertension'")
    cluster_id: Optional[str] = Field(default=None, description="PCD Refset cluster ID, e.g. 'BMIOBESE_COD'")
    cluster_desc: Optional[str] = Field(default=None, description="Human-readable cluster description")
    ruleset: Optional[str] = Field(default=None, description="PCD service and ruleset string")

    # Provenance
    source: str = Field(description="Source dataset name: 'DAAR', 'OPCS', 'PCD_Refset', 'SNOMED_usage', 'QOF'")
    source_file: str = Field(description="Filename this record was parsed from")
    usage_count: Optional[int] = Field(default=None, description="Annual SNOMED usage count (from usage XLSX)")
    pcd_snapshot_date: Optional[str] = Field(default=None, description="PCD Refset snapshot date, e.g. 'Feb2026'")

    # Vector store
    embedding_text: str = Field(
        default="",
        description="Denormalised text used for BM25 and semantic embedding",
    )

    # FAISS index position (integer ID, set after KB build)
    faiss_id: Optional[int] = Field(default=None, description="Row index in the FAISS flat index")

    @model_validator(mode="after")
    def build_embedding_text(self) -> ClinicalCode:
        """Auto-build embedding_text if not explicitly provided."""
        if not self.embedding_text:
            parts = [self.term]
            if self.domain:
                parts.append(f"Domain: {self.domain}")
            if self.cluster_desc:
                parts.append(f"Cluster: {self.cluster_desc}")
            if self.ruleset:
                parts.append(f"Ruleset: {self.ruleset}")
            self.embedding_text = ". ".join(parts) + "."
        return self

    @property
    def vector_id(self) -> str:
        """Stable string ID: source::code_system::code_id (used in SQLite lookup)."""
        return f"{self.source}::{self.code_system.value}::{self.code_id}"

    def __repr__(self) -> str:
        return f"ClinicalCode({self.code_system.value}:{self.code_id} | {self.term[:50]})"
