# QuickCart – System Architecture

## Project Overview

QuickCart is a PySpark-based data engineering pipeline
designed for distributed data processing, cleansing,
integration, analytics and quality assurance.

## Architecture Diagram

```mermaid
flowchart TD
    A[Raw CSV Datasets] --> B[PySpark Ingestion - M1]
    B --> C[Data Cleansing - M2]
    C --> D[Rejected Records]
    C --> E[Cleaned Parquet Data]
    E --> F[Multi-source Integration - M3]
    F --> G[Integrated Sales Data]
    G --> H[Partitioned Parquet - M6]
    G --> I[Advanced Transformations - M4]
    I --> J[Window Functions - M5]
    J --> K[Business Analytics]
    K --> L[Dashboard and Reporting]

    N[Incremental Data] --> O[Watermark Processing - A2]
    O --> P[Incremental Snapshot]

    E --> Q[QA and Reconciliation - M8]
    D --> Q
    G --> Q
    H --> Q
    K -.-> Q

    Q --> R[QA Testing Reports]

    S[Performance Optimisation - M7] -.-> F
    S -.-> I
    T[Repeatable Pipeline - M9] -.-> B

    style Q fill:#2563eb,color:#fff
    style R fill:#16a34a,color:#fff
```

## QA and Reconciliation

The QA module independently validates:

- Source, accepted and rejected record counts
- Duplicate business keys
- Revenue preservation
- Missing payments and deliveries
- Join inflation and record integrity
- Parquet schema and partition consistency
- Independent analytics calculations

## Testing Summary

- Dataset reconciliation: 5/5 passed
- Independent testing: 14/14 passed
- Final validation: 9/9 passed
- Analytics validation: 4/4 passed
- Total checks: 32
- Passed: 32
- Failed: 0

Direct comparison with published analytics outputs
and final dashboard validation remain pending.