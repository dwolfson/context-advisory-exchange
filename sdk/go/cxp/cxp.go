// Package cxp provides idiomatic Go types, client interfaces, validation helpers,
// and perspective-based projection filters for the Context Exchange Protocol (CXP v0.1.0).
package cxp

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"time"
)

const SpecVersion = "0.1.0"

// PerspectiveContext defines the consumer role archetype governing sub-graph projection.
type PerspectiveContext string

const (
	PerspectiveBusinessConsumer PerspectiveContext = "BusinessConsumer"
	PerspectiveTechnicalBuilder PerspectiveContext = "TechnicalBuilder"
	PerspectiveGovernanceAuditor PerspectiveContext = "GovernanceAuditor"
)

// DomainType identifies the core starter context domain of a sub-graph node.
type DomainType string

const (
	DomainTechnicalAsset        DomainType = "TechnicalAsset"
	DomainSemanticMetric        DomainType = "SemanticMetric"
	DomainProvenanceLineage     DomainType = "ProvenanceLineage"
	DomainGovernancePolicy      DomainType = "GovernancePolicy"
	DomainAccountabilitySteward DomainType = "AccountabilitySteward"
)

// VerificationState indicates how an edge relationship was established or verified.
type VerificationState string

const (
	VerificationVerifiedByLineage   VerificationState = "verifiedByLineage"
	VerificationUnverifiedException VerificationState = "unverifiedException"
	VerificationDeclaredDependency  VerificationState = "declaredDependency"
	VerificationPromised            VerificationState = "promised"
)

// QuestionLens captures the user or agent inquiry driving sub-graph projection.
type QuestionLens struct {
	RawPrompt      string   `json:"rawPrompt"`
	IntentCategory string   `json:"intentCategory,omitempty"`
	FocusEntities  []string `json:"focusEntities,omitempty"`
}

// GovernanceAttestation carries optional cryptographic proof of sub-graph assembly.
type GovernanceAttestation struct {
	Algorithm string `json:"algorithm"`
	Issuer    string `json:"issuer"`
	Signature string `json:"signature"`
	KeyID     string `json:"keyId,omitempty"`
}

// AnchorNode represents the root conceptual entity (0-hop boundary) of a sub-graph.
type AnchorNode struct {
	ID          string                 `json:"id"`
	Type        string                 `json:"type"`
	Domain      DomainType             `json:"domain"`
	Name        string                 `json:"name,omitempty"`
	Description string                 `json:"description,omitempty"`
	Facets      map[string]interface{} `json:"facets"`
}

// GraphEntity represents a node linked within the allocated maxHops traversal budget.
type GraphEntity struct {
	ID          string                 `json:"id"`
	Type        string                 `json:"type"`
	Domain      DomainType             `json:"domain"`
	Name        string                 `json:"name,omitempty"`
	Description string                 `json:"description,omitempty"`
	HopDistance int                    `json:"hopDistance"`
	Facets      map[string]interface{} `json:"facets"`
}

// GraphRelationship represents a directed cross-domain or intra-domain edge.
type GraphRelationship struct {
	SourceID          string            `json:"sourceId"`
	TargetID          string            `json:"targetId"`
	Predicate         string            `json:"predicate"`
	VerificationState VerificationState `json:"verificationState"`
	Confidence        *float64          `json:"confidence,omitempty"`
	Annotations       map[string]string `json:"annotations,omitempty"`
}

// ProxyContinuationMarker provides a lazy-traversal pointer where a branch was truncated.
type ProxyContinuationMarker struct {
	EdgePredicate    string `json:"edgePredicate"`
	BoundaryEntityID string `json:"boundaryEntityId"`
	TargetStubID     string `json:"targetStubId"`
	TargetStubType   string `json:"targetStubType,omitempty"`
	ResolutionURI    string `json:"resolutionUri"`
	ReasonTruncated  string `json:"reasonTruncated,omitempty"`
}

// SubGraph encapsulates the root anchor, linked entities, relationships, and proxy markers.
type SubGraph struct {
	RootAnchor          AnchorNode                `json:"rootAnchor"`
	Entities            []GraphEntity             `json:"entities"`
	Relationships       []GraphRelationship       `json:"relationships"`
	ContinuationMarkers []ProxyContinuationMarker `json:"continuationMarkers,omitempty"`
}

// Envelope is the top-level CXP v0.1.0 wire payload.
type Envelope struct {
	CxpVersion   string                 `json:"cxpVersion"`
	EnvelopeID   string                 `json:"envelopeId"`
	Timestamp    time.Time              `json:"timestamp"`
	AsOfTime     time.Time              `json:"asOfTime"`
	Perspective  PerspectiveContext     `json:"perspective"`
	QuestionLens *QuestionLens          `json:"questionLens,omitempty"`
	Attestation  *GovernanceAttestation `json:"attestation,omitempty"`
	SubGraph     SubGraph               `json:"subGraph"`
}

// SubGraphRequest defines parameters for querying a perspective-filtered context sub-graph.
type SubGraphRequest struct {
	AnchorID     string             `json:"anchorId"`
	Perspective  PerspectiveContext `json:"perspective"`
	MaxHops      int                `json:"maxHops,omitempty"`
	AsOfTime     *time.Time         `json:"asOfTime,omitempty"`
	QuestionLens *QuestionLens      `json:"questionLens,omitempty"`
}

// ContinuationRequest defines parameters for lazily expanding a ProxyContinuationMarker.
type ContinuationRequest struct {
	ResolutionURI  string             `json:"resolutionUri"`
	Perspective    PerspectiveContext `json:"perspective"`
	AdditionalHops int                `json:"additionalHops,omitempty"`
}

// ContextClient defines the standard transport-agnostic Go client interface for CXP.
// Implementations can wrap MCP Resources/Tools, Google A2A Task Artifacts, HTTP gateways,
// or an ODPi Egeria CXP View Service endpoint.
type ContextClient interface {
	// GetContextSubGraph resolves a bounded, perspective-filtered sub-graph around an anchor entity.
	GetContextSubGraph(ctx context.Context, req SubGraphRequest) (*Envelope, error)

	// ContinueSubGraph lazily expands a truncated branch using a ProxyContinuationMarker URI.
	ContinueSubGraph(ctx context.Context, req ContinuationRequest) (*Envelope, error)
}

// UnmarshalAndValidate parses raw JSON bytes into a CXP Envelope and checks core invariants.
func UnmarshalAndValidate(data []byte) (*Envelope, error) {
	var env Envelope
	if err := json.Unmarshal(data, &env); err != nil {
		return nil, fmt.Errorf("cxp: failed to decode envelope JSON: %w", err)
	}
	if err := env.Validate(); err != nil {
		return nil, err
	}
	return &env, nil
}

// Validate verifies required CXP v0.1.0 envelope invariants.
func (e *Envelope) Validate() error {
	if e.CxpVersion != SpecVersion {
		return fmt.Errorf("cxp: unsupported cxpVersion %q (expected %q)", e.CxpVersion, SpecVersion)
	}
	if e.EnvelopeID == "" {
		return errors.New("cxp: envelopeId is required")
	}
	switch e.Perspective {
	case PerspectiveBusinessConsumer, PerspectiveTechnicalBuilder, PerspectiveGovernanceAuditor:
	default:
		return fmt.Errorf("cxp: invalid perspective %q", e.Perspective)
	}
	if e.SubGraph.RootAnchor.ID == "" {
		return errors.New("cxp: subGraph.rootAnchor.id is required")
	}
	for _, ent := range e.SubGraph.Entities {
		if ent.HopDistance < 1 || ent.HopDistance > 8 {
			return fmt.Errorf("cxp: entity %q hopDistance %d out of bounds [1..8]", ent.ID, ent.HopDistance)
		}
	}
	for _, rel := range e.SubGraph.Relationships {
		switch rel.VerificationState {
		case VerificationVerifiedByLineage, VerificationUnverifiedException, VerificationDeclaredDependency, VerificationPromised:
		default:
			return fmt.Errorf("cxp: invalid relationship verificationState %q", rel.VerificationState)
		}
	}
	return nil
}

// ApplyPerspectiveFilter enforces pre-serialization perspective redaction rules.
func ApplyPerspectiveFilter(env *Envelope) {
	if env == nil {
		return
	}
	if env.Perspective == PerspectiveBusinessConsumer {
		for i := range env.SubGraph.Entities {
			if env.SubGraph.Entities[i].Domain == DomainTechnicalAsset && env.SubGraph.Entities[i].Facets != nil {
				delete(env.SubGraph.Entities[i].Facets, "connectionString")
				delete(env.SubGraph.Entities[i].Facets, "rawSql")
			}
		}
	}
}

// UnverifiedExceptions returns all relationships flagged with verificationState == unverifiedException.
func (e *Envelope) UnverifiedExceptions() []GraphRelationship {
	var alerts []GraphRelationship
	for _, rel := range e.SubGraph.Relationships {
		if rel.VerificationState == VerificationUnverifiedException {
			alerts = append(alerts, rel)
		}
	}
	return alerts
}
