# Repository Boundary Decision — B3 Data Platform and QMSI V1

**Decision date:** 2026-12-13  
**Status:** Approved project boundary

## 1. Purpose

Keep historical market-data acquisition and QMSI model development in their respective repositories. Avoid duplicated pipelines, conflicting source-of-truth records, and accidental coupling between data collection and quantitative research.

## 2. Responsibilities

### Repository B3 — market-data source of truth

Repository: https://github.com/carlos-andrade/B3

Owns:
- research and documentation of B3 market-data sources;
- acquisition and storage of historical WIN data;
- source licensing/terms and provenance;
- raw-file preservation, checksums and manifests;
- parsing, semantic reconciliation and data-quality audits;
- historical coverage and correction of source records;
- publication of validated datasets and their schemas/contracts.

QMSI must not reproduce these acquisition workflows.

### Repository QMSI — quantitative model and research system

Repository: https://github.com/carlos-andrade/QMSI

Owns:
- canonical input contract / adapter for datasets supplied by B3;
- point-in-time event replay and decision-time controls;
- calendar/contract context required to interpret the supplied data;
- P/F/V/L/R feature channels and snapshot construction;
- quantum-inspired state representation and mathematical primitives;
- classical baselines using the same input information;
- market-state labeling, probabilistic prediction and calibration;
- walk-forward validation, ablation, robustness and financial evaluation;
- model diagnostics, explainability, visualization and runtime architecture.

QMSI may validate incoming data against its own event contract, but it does not become the owner of the B3 acquisition or historical-data repository.

## 3. Integration contract

The integration between repositories is a versioned data interface, not a duplicated acquisition pipeline.

For each dataset release, QMSI requires, as applicable:
- instrument and exact contract identity;
- event timestamp and timezone;
- receive/availability timestamp when operational replay is claimed;
- price, quantity and documented aggressor classification;
- event identity / sequence semantics;
- correction and cancellation semantics or an explicit statement that they are unavailable;
- session and segment context or a deterministic reference to the applicable calendar version;
- source identifier, schema version, dataset version, provenance and integrity manifest;
- explicit missingness and known limitations.

The QMSI adapter validates the supplied package and rejects or quarantines incompatible records. It must not silently infer missing identifiers, aggressor side, receive timestamps, event actions, or contract identity.

The exact physical exchange format (files, partitioning, serialization, naming and delivery method) remains subject to inspection of the B3 repository's published dataset contract. Do not invent a path or schema.

## 4. Data ownership and versioning

- B3 owns raw source artifacts and the authoritative history of its dataset releases.
- QMSI records the exact B3 dataset release/version and checksum used in each experiment.
- QMSI may create derived features, snapshots, labels and model datasets, each with its own version and provenance.
- Derived QMSI artifacts must retain a resolvable link to the originating B3 dataset version.
- Corrections to B3 data create a new source release; previous QMSI experiments remain reproducible against their original release.

## 5. Engineering consequences

1. Stop further investigation of WIN acquisition sources inside QMSI unless a specific model-interface or data-quality requirement makes it necessary.
2. Do not create a second WIN download, scraping, parsing, or historical reconstruction pipeline in QMSI.
3. Continue QMSI engineering using synthetic fixtures and interface-level tests where real data are not yet available.
4. When a B3 dataset release becomes available, run the QMSI adapter, integrity checks, point-in-time replay and channel audit against that release.
5. Keep empirical claims blocked until actual authorized data have passed these gates.

## 6. Immediate QMSI priority

The next model-development deliverable is the formal, versioned transformation from synchronized channel features to a complex state representation, alongside a classical baseline using exactly the same features and chronological splits.

No arbitrary channel weights, phase formulas, predictive probabilities or performance claims are approved by this boundary decision.
