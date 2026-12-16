from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Literal, Optional, Union
from pydantic import BaseModel, ConfigDict, Field


class PerspectiveContext(str, Enum):
    BUSINESS_CONSUMER = "BusinessConsumer"
    TECHNICAL_BUILDER = "TechnicalBuilder"
    GOVERNANCE_AUDITOR = "GovernanceAuditor"


class DomainType(str, Enum):
    TECHNICAL_ASSET = "TechnicalAsset"
    SEMANTIC_METRIC = "SemanticMetric"
    PROVENANCE_LINEAGE = "ProvenanceLineage"
    GOVERNANCE_POLICY = "GovernancePolicy"
    ACCOUNTABILITY_STEWARD = "AccountabilitySteward"


class VerificationState(str, Enum):
    VERIFIED_BY_LINEAGE = "verifiedByLineage"
    UNVERIFIED_EXCEPTION = "unverifiedException"
    DECLARED_DEPENDENCY = "declaredDependency"
    PROMISED = "promised"


class QuestionLens(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rawPrompt: str
    intentCategory: Optional[str] = None
    focusEntities: Optional[List[str]] = None


class SourceTier(str, Enum):
    TIER1_FILE = "Tier1_File"
    TIER2_CATALOG = "Tier2_Catalog"
    TIER3_NORMALIZED_HUB = "Tier3_NormalizedHub"


class TemporalCompleteness(str, Enum):
    BI_TEMPORAL = "bi_temporal"
    AS_OF_CONTENT_ONLY = "as_of_content_only"
    CURRENT_ONLY = "current_only"


class DisclosureMode(str, Enum):
    VERBOSE = "verbose"
    COUNT_ONLY = "count_only"
    OPAQUE_FILTERED = "opaque_filtered"


class SourceCapabilities(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sourceTier: SourceTier
    temporalCompleteness: TemporalCompleteness
    supportedDomains: List[str]
    supportedProfiles: Optional[List[str]] = None


class Constraints(BaseModel):
    # The schema allows additional, implementation-specific constraint keys.
    model_config = ConfigDict(extra="allow")
    maxHops: Optional[int] = Field(default=None, ge=1, le=8)
    budgetCeilingTokens: Optional[int] = Field(default=None, ge=1)
    disclosureMode: Optional[DisclosureMode] = None


class IncludedItem(BaseModel):
    model_config = ConfigDict(extra="allow")
    id: str
    version: Optional[Union[int, str]] = None
    state: Literal[
        "measured", "confirmed_fact", "not_established", "not_published", "nothing_found"
    ]
    rung: Optional[str] = None


class ExcludedItem(BaseModel):
    model_config = ConfigDict(extra="allow")
    id: Optional[str] = None
    reason: Literal["excluded_by_policy", "dropped_by_budget", "not_published"]
    disclosure: Optional[DisclosureMode] = None
    count: Optional[int] = Field(default=None, ge=1)


class HonestyManifest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    included: Optional[List[IncludedItem]] = None
    excluded: Optional[List[ExcludedItem]] = None


class GovernanceAttestation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    algorithm: Literal["Ed25519", "RS256", "ES256"]
    issuer: str
    signature: str
    keyId: Optional[str] = None


class AnchorNode(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    type: str
    domain: DomainType
    name: Optional[str] = None
    description: Optional[str] = None
    facets: Dict[str, Any]


class GraphEntity(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    type: str
    domain: DomainType
    name: Optional[str] = None
    description: Optional[str] = None
    hopDistance: int = Field(ge=1, le=8)
    facets: Dict[str, Any]


class GraphRelationship(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sourceId: str
    targetId: str
    predicate: str
    verificationState: VerificationState
    confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    annotations: Optional[Dict[str, str]] = None


class ProxyContinuationMarker(BaseModel):
    model_config = ConfigDict(extra="forbid")
    edgePredicate: str
    boundaryEntityId: str
    targetStubId: str
    targetStubType: Optional[str] = None
    resolutionUri: str
    reasonTruncated: Optional[
        Literal[
            "hop_budget_exceeded",
            "policy_boundary",
            "rate_limit",
            "external_authority",
            "source_scope_boundary",
        ]
    ] = None


class SubGraph(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rootAnchor: AnchorNode
    entities: List[GraphEntity]
    relationships: List[GraphRelationship]
    continuationMarkers: List[ProxyContinuationMarker] = Field(default_factory=list)


class CxpEnvelope(BaseModel):
    model_config = ConfigDict(extra="forbid")
    cxpVersion: Literal["0.1.0"] = "0.1.0"
    envelopeId: str
    timestamp: datetime
    asOfTime: datetime
    hubAsOf: Optional[datetime] = None
    version: Optional[str] = None
    supersedes: Optional[str] = None
    perspective: PerspectiveContext
    questionLens: Optional[QuestionLens] = None
    sourceCapabilities: Optional[SourceCapabilities] = None
    constraints: Optional[Constraints] = None
    manifest: Optional[HonestyManifest] = None
    attestation: Optional[GovernanceAttestation] = None
    subGraph: SubGraph


def apply_perspective_filter(envelope: CxpEnvelope) -> CxpEnvelope:
    """Pre-serialization projection filter enforcing perspective domain masks and ODRL redaction."""
    data = envelope.model_copy(deep=True)
    if data.perspective == PerspectiveContext.BUSINESS_CONSUMER:
        # Strip low-level physical connection details from technical assets for business consumers
        for ent in data.subGraph.entities:
            if ent.domain == DomainType.TECHNICAL_ASSET:
                ent.facets.pop("connectionString", None)
                ent.facets.pop("rawSql", None)
    return data
