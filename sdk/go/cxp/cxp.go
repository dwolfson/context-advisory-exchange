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
	PerspectiveBusinessConsumer  PerspectiveContext = "BusinessConsumer"
	PerspectiveTechnicalBuilder  PerspectiveContext = "TechnicalBuilder"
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

// SourceCapabilities declares what the producing source can guarantee.
type SourceCapabilities struct {
	SourceTier           string   `json:"sourceTier"`
	TemporalCompleteness string   `json:"temporalCompleteness"`
	SupportedDomains     []string `json:"supportedDomains"`
	SupportedProfiles    []string `json:"supportedProfiles,omitempty"`
}

// Source tiers.
const (
	SourceTier1File          = "Tier1_File"
	SourceTier2Catalog       = "Tier2_Catalog"
	SourceTier3NormalizedHub = "Tier3_NormalizedHub"
)

// Temporal completeness values.
const (
	TemporalBiTemporal      = "bi_temporal"
	TemporalAsOfContentOnly = "as_of_content_only"
	TemporalCurrentOnly     = "current_only"
)

// DisclosureMode controls how excluded items are reported in the honesty manifest.
type DisclosureMode string

const (
	DisclosureVerbose        DisclosureMode = "verbose"
	DisclosureCountOnly      DisclosureMode = "count_only"
	DisclosureOpaqueFiltered DisclosureMode = "opaque_filtered"
)

// Constraints bound the sub-graph. The schema allows implementation-specific keys,
// which are preserved in Extensions and written back on marshal.
type Constraints struct {
	MaxHops             int                        `json:"maxHops,omitempty"`
	BudgetCeilingTokens int                        `json:"budgetCeilingTokens,omitempty"`
	DisclosureMode      DisclosureMode             `json:"disclosureMode,omitempty"`
	Extensions          map[string]json.RawMessage `json:"-"`
}

var constraintKnownKeys = map[string]bool{"maxHops": true, "budgetCeilingTokens": true, "disclosureMode": true}

// UnmarshalJSON decodes known constraint fields and keeps any others in Extensions.
func (c *Constraints) UnmarshalJSON(data []byte) error {
	type plain Constraints
	var p plain
	if err := json.Unmarshal(data, &p); err != nil {
		return err
	}
	var all map[string]json.RawMessage
	if err := json.Unmarshal(data, &all); err != nil {
		return err
	}
	for k, v := range all {
		if !constraintKnownKeys[k] {
			if p.Extensions == nil {
				p.Extensions = map[string]json.RawMessage{}
			}
			p.Extensions[k] = v
		}
	}
	*c = Constraints(p)
	return nil
}

// MarshalJSON writes known constraint fields plus any Extensions.
func (c Constraints) MarshalJSON() ([]byte, error) {
	type plain Constraints
	base, err := json.Marshal(plain(c))
	if err != nil || len(c.Extensions) == 0 {
		return base, err
	}
	var all map[string]json.RawMessage
	if err := json.Unmarshal(base, &all); err != nil {
		return nil, err
	}
	for k, v := range c.Extensions {
		if !constraintKnownKeys[k] {
			all[k] = v
		}
	}
	return json.Marshal(all)
}

// IncludedItem records an item that made it into the sub-graph and its epistemic state.
type IncludedItem struct {
	ID      string          `json:"id"`
	Version json.RawMessage `json:"version,omitempty"` // integer or string
	State   string          `json:"state"`
	Rung    string          `json:"rung,omitempty"`
}

// ExcludedItem records an item (or a count of items) left out, and why.
type ExcludedItem struct {
	ID         string         `json:"id,omitempty"`
	Reason     string         `json:"reason"`
	Disclosure DisclosureMode `json:"disclosure,omitempty"`
	Count      int            `json:"count,omitempty"`
}

// HonestyManifest states what was included and what was excluded from the sub-graph.
type HonestyManifest struct {
	Included []IncludedItem `json:"included,omitempty"`
	Excluded []ExcludedItem `json:"excluded,omitempty"`
}

// MarshalJSON keeps the difference between an absent list (nil) and an explicitly
// empty one ([]). An empty excluded list is meaningful under opaque_filtered disclosure.
func (m HonestyManifest) MarshalJSON() ([]byte, error) {
	out := map[string]interface{}{}
	if m.Included != nil {
		out["included"] = m.Included
	}
	if m.Excluded != nil {
		out["excluded"] = m.Excluded
	}
	return json.Marshal(out)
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

// Reasons a branch was truncated with a ProxyContinuationMarker.
const (
	ReasonHopBudgetExceeded   = "hop_budget_exceeded"
	ReasonPolicyBoundary      = "policy_boundary"
	ReasonRateLimit           = "rate_limit"
	ReasonExternalAuthority   = "external_authority"
	ReasonSourceScopeBoundary = "source_scope_boundary"
)

// SubGraph encapsulates the root anchor, linked entities, relationships, and proxy markers.
type SubGraph struct {
	RootAnchor          AnchorNode                `json:"rootAnchor"`
	Entities            []GraphEntity             `json:"entities"`
	Relationships       []GraphRelationship       `json:"relationships"`
	ContinuationMarkers []ProxyContinuationMarker `json:"continuationMarkers,omitempty"`
}

// MarshalJSON always writes entities and relationships (required by the schema, as []
// when empty) and writes continuationMarkers whenever it was set, even if empty.
func (g SubGraph) MarshalJSON() ([]byte, error) {
	entities, relationships := g.Entities, g.Relationships
	if entities == nil {
		entities = []GraphEntity{}
	}
	if relationships == nil {
		relationships = []GraphRelationship{}
	}
	out := map[string]interface{}{
		"rootAnchor":    g.RootAnchor,
		"entities":      entities,
		"relationships": relationships,
	}
	if g.ContinuationMarkers != nil {
		out["continuationMarkers"] = g.ContinuationMarkers
	}
	return json.Marshal(out)
}

// Envelope is the top-level CXP v0.1.0 wire payload.
type Envelope struct {
	CxpVersion         string                 `json:"cxpVersion"`
	EnvelopeID         string                 `json:"envelopeId"`
	Timestamp          time.Time              `json:"timestamp"`
	AsOfTime           time.Time              `json:"asOfTime"`
	HubAsOf            *time.Time             `json:"hubAsOf,omitempty"`
	Version            string                 `json:"version,omitempty"`
	Supersedes         string                 `json:"supersedes,omitempty"`
	Perspective        PerspectiveContext     `json:"perspective"`
	QuestionLens       *QuestionLens          `json:"questionLens,omitempty"`
	SourceCapabilities *SourceCapabilities    `json:"sourceCapabilities,omitempty"`
	Constraints        *Constraints           `json:"constraints,omitempty"`
	Manifest           *HonestyManifest       `json:"manifest,omitempty"`
	Attestation        *GovernanceAttestation `json:"attestation,omitempty"`
	SubGraph           SubGraph               `json:"subGraph"`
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
// Implementations can wrap MCP Resources/Tools, A2A Task Artifacts, HTTP gateways,
// or any catalog or metadata service that serves CXP sub-graphs.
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
