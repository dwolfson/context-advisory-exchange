# Worked Examples & Reference Clients (`/examples`)

This directory contains schema-validated CXP v0.2.0 payloads and runnable client examples demonstrating how perspectives, verification states, and continuation markers work in practice.

## Contents
* **`metric_trust_arr_audit.json`** — Worked `BusinessConsumer` sub-graph answering *"Why does Finance Q3 ARR differ from Sales Bookings?"*. Links an Apache Ossie metric anchor (`urn:cxp:metric:fin:arr`) to a Snowflake physical column (an ODCS property, `odcs.property.v3`), an Airflow/OpenLineage job (`openlineage.job.v2` with its latest run in `openlineage.run.v2`), a Financial Steward, an `unverifiedException` alert flagging a rogue SQL bypass, and a `ProxyContinuationMarker` for upstream CRM data.
* **Aggregated envelope:** [`conformance/fixtures/valid/ct17_identity_and_overlap.json`](../conformance/fixtures/valid/ct17_identity_and_overlap.json) shows what an aggregator returns (RFC 0005): a survivor with `alternateIds`, a `sameAs` link with its `assertion`, `overlaps` resolved and in conflict, and the `sources` it was built from.
* **[`go-client/`](go-client/README.md)** — Runnable Go CLI example implementing `cxp.ContextClient` to load, validate, filter, and inspect CXP envelopes.
