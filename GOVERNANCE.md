# Governance Charter — Context Exchange Protocol (CXP)

## 1. Mission & Neutrality
The **Context Exchange Protocol (`odpi/context-exchange-protocol`)** is hosted under **ODPi / Linux Foundation AI & Data (LF AI & Data)** under the **Apache License, Version 2.0**.

CXP is strictly a **vendor-neutral, runtime-agnostic wire and graph specification**. It is intentionally decoupled from any single metadata repository, catalog product, or agent runtime so that semantic layer vendors, data contract engines, catalog providers, and AI agent frameworks can adopt and co-develop the specification on equal footing.

## 2. Multi-Ecosystem Interoperability Principles
1. **Transport Agnosticism:** CXP does not compete with MCP, Google A2A, or Dataspace Protocol (DSP); it defines structured sub-graph payloads carried within them.
2. **Domain Profile Reuse:** CXP embeds existing open standards (`ossie.metric.v1`, `odcs.contract.v3`, `openlineage.job.v2`, `odrl.policy.v2`) rather than reinventing domain schemas.
3. **Zero Runtime Lock-In:** Core schemas and SDKs must never require a specific backend catalog or database engine.

## 3. Roles & Decision Making
* **Technical Steering Committee (TSC) / Maintainers:** Responsible for specification coherence, schema versioning, and release approvals. Initial maintainers represent diverse ecosystems across metadata federation, semantic modeling, data contracts, and agent frameworks.
* **Consensus & RFC Process:**
  * Non-breaking documentation, examples, and SDK bug fixes require **1 maintainer approval**.
  * Schema changes, new domain profiles, or wire binding updates require a lightweight **RFC pull request** open for at least **5 business days** and **lazy consensus** (minimum 2 maintainer approvals, no unresolved blocking objections).

## 4. Versioning Policy
* **v0.x (MVP / Incubation):** Minor version bumps (`0.1.0` -> `0.2.0`) may introduce additive or breaking refinements based on early adopter feedback.
* **v1.0+:** Strict Semantic Versioning (`MAJOR.MINOR.PATCH`). Breaking changes to `cxp-envelope.schema.json` require a `MAJOR` version increment.

## 5. Contributions & IP Hygiene
All contributions are licensed under **Apache 2.0** and require a **Developer Certificate of Origin (DCO)** sign-off (`git commit -s`).
