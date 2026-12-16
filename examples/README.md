# Worked Examples & Reference Clients (`/examples`)

This directory contains schema-validated CXP v0.2.0 payloads and runnable client examples demonstrating how perspectives, verification states, and continuation markers work in practice.

## Contents
* **`metric_trust_arr_audit.json`** — Worked `BusinessConsumer` sub-graph answering *"Why does Finance Q3 ARR differ from Sales Bookings?"*. Links an Apache Ossie metric anchor (`urn:cxp:metric:fin:arr`) to a Snowflake physical column (`odcs.contract.v3`), an Airflow/OpenLineage job (`openlineage.job.v2`), a Financial Steward, an `unverifiedException` alert flagging a rogue SQL bypass, and a `ProxyContinuationMarker` for upstream CRM data.
* **[`go-client/`](go-client/README.md)** — Runnable Go CLI example implementing `cxp.ContextClient` to load, validate, filter, and inspect CXP envelopes.
