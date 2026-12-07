package main

import (
	"context"
	"fmt"
	"log"
	"os"

	"github.com/odpi/context-exchange-protocol/sdk/go/cxp"
)

// FileBackedContextClient is a lightweight reference implementation of cxp.ContextClient
// that loads CXP envelopes from local fixture files (useful for offline agent testing).
type FileBackedContextClient struct {
	FixturePath string
}

func (c *FileBackedContextClient) GetContextSubGraph(ctx context.Context, req cxp.SubGraphRequest) (*cxp.Envelope, error) {
	raw, err := os.ReadFile(c.FixturePath)
	if err != nil {
		return nil, err
	}
	env, err := cxp.UnmarshalAndValidate(raw)
	if err != nil {
		return nil, err
	}
	if req.Perspective != "" {
		env.Perspective = req.Perspective
	}
	cxp.ApplyPerspectiveFilter(env)
	return env, nil
}

func (c *FileBackedContextClient) ContinueSubGraph(ctx context.Context, req cxp.ContinuationRequest) (*cxp.Envelope, error) {
	return nil, fmt.Errorf("lazy continuation for URI %q not wired in offline file client", req.ResolutionURI)
}

func main() {
	fixture := "../../examples/metric_trust_arr_audit.json"
	if len(os.Args) > 1 {
		fixture = os.Args[1]
	}

	var client cxp.ContextClient = &FileBackedContextClient{FixturePath: fixture}

	env, err := client.GetContextSubGraph(context.Background(), cxp.SubGraphRequest{
		AnchorID:    "urn:cxp:metric:fin:arr",
		Perspective: cxp.PerspectiveBusinessConsumer,
		MaxHops:     3,
	})
	if err != nil {
		log.Fatalf("Failed to resolve context sub-graph: %v", err)
	}

	fmt.Printf("Loaded CXP Envelope: %s (version %s)\n", env.EnvelopeID, env.CxpVersion)
	fmt.Printf("Perspective: %s | Root Anchor: %s (%s)\n", env.Perspective, env.SubGraph.RootAnchor.Name, env.SubGraph.RootAnchor.ID)
	fmt.Printf("Entities: %d | Relationships: %d | Continuation Markers: %d\n",
		len(env.SubGraph.Entities), len(env.SubGraph.Relationships), len(env.SubGraph.ContinuationMarkers))

	if exceptions := env.UnverifiedExceptions(); len(exceptions) > 0 {
		fmt.Println("\n[!] Detected Lineage / Governance Exceptions:")
		for _, ex := range exceptions {
			fmt.Printf("  - %s --[%s]--> %s (%s)\n", ex.SourceID, ex.Predicate, ex.TargetID, ex.Annotations["alert"])
		}
	}

	if len(env.SubGraph.ContinuationMarkers) > 0 {
		fmt.Println("\n[>] Lazy Continuation Markers Available:")
		for _, m := range env.SubGraph.ContinuationMarkers {
			fmt.Printf("  - Predicate: %s | Target Stub: %s | URI: %s\n", m.EdgePredicate, m.TargetStubID, m.ResolutionURI)
		}
	}
}
