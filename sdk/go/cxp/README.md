# CXP Go SDK & Client Interface (`sdk/go/cxp`)

Idiomatic Go types, validation logic, and the `ContextClient` interface for building CXP-compatible agents, MCP bridges, A2A workers, and metadata gateways.

## Core Interface
```go
type ContextClient interface {
    GetContextSubGraph(ctx context.Context, req SubGraphRequest) (*Envelope, error)
    ContinueSubGraph(ctx context.Context, req ContinuationRequest) (*Envelope, error)
}
```

## Key Features
* **Transport-Agnostic Interface:** Implement `ContextClient` over HTTP/REST, MCP stdio/SSE, Google A2A artifacts, or an any catalog service that serves CXP sub-graphs.
* **Built-In Invariant Validation:** `UnmarshalAndValidate` checks `cxpVersion`, `perspective`, hop bounds (`1..8`), and edge `verificationState` values.
* **Pre-Serialization Redaction:** `ApplyPerspectiveFilter` strips sensitive technical connection strings when projecting for `BusinessConsumer` callers.
