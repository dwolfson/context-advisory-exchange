# Zero-Dependency Language SDKs (`/sdk`)

Language SDKs provide strongly typed models, schema/invariant validators, and pre-serialization perspective redaction filters with **zero dependency on any specific metadata repository or catalog engine**.

## Available SDKs
* **[`python/`](python/README.md)** — Python 3.10+ SDK built on Pydantic v2 (`cxp_sdk`).
* **[`go/`](go/cxp/README.md)** — Idiomatic Go 1.22+ package (`github.com/odpi/context-exchange-protocol/sdk/go/cxp`) defining the `ContextClient` interface, envelope structs, invariant validation, and perspective filtering.
