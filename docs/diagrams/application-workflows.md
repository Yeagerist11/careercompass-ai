# Application workflows

## Core career journey

```mermaid
flowchart TD
    Start[Landing] --> Auth[Register / login]
    Auth --> Home[Dashboard]
    Home --> Upload{Profile source}
    Upload -->|Manual| Edit[Edit profile]
    Upload -->|PDF or DOCX| Extract[Validate and extract resume]
    Extract -->|Draft| Confirm[Review and confirm fields]
    Extract -->|Failure| Edit
    Confirm --> Edit
    Edit --> Job[Enter job description]
    Job --> Requirements[Review required / preferred skills]
    Requirements --> Match[Calculate explained compatibility]
    Match --> Gap[Inspect prioritized gaps]
    Gap --> Assess[Complete supported MCQ]
    Assess --> Evidence[Update skill evidence / profile revision]
    Evidence --> Match
    Gap --> Plan[Generate learning roadmap]
    Plan --> Progress[Complete tasks]
    Progress --> Home
    Gap --> Sim[Select hypothetical skills]
    Sim --> Compare[Compare current and hypothetical scores]
    Compare --> Plan
```

## Match and simulation execution

```mermaid
sequenceDiagram
    participant UI as React
    participant API as DRF
    participant S as Matching service
    participant DB as PostgreSQL
    participant ML as Shared scorer
    UI->>API: Authenticated match / simulate request
    API->>API: Validate session and ownership
    API->>S: Validated inputs
    S->>DB: Read profile and job revisions
    S->>ML: Immutable normalized snapshots
    ML-->>S: Scores, factors, gaps, configuration
    alt Persist real match
        S->>DB: Lock inputs and verify revisions
        S->>DB: Save match and gaps atomically
    else Simulate
        S->>ML: Same configuration + hypothetical overlay
        ML-->>S: Hypothetical factors and delta
        S->>DB: Check revisions without mutation
    end
    S-->>API: Structured result or conflict
    API-->>UI: JSON response
```

## Assessment and roadmap update

```mermaid
flowchart LR
    Bank[Reviewed assessment version] --> Attempt[Attempt with question order]
    Attempt --> Submit[Validate submitted answers]
    Submit --> Mark[Server-side grade]
    Mark --> Tx[Atomic result and skill evidence]
    Tx --> Version[Advance profile revision]
    Version --> Stale[Mark older matches stale on read]
    Stale --> New[Recalculate current match]
    New --> Plan[Generate or update roadmap]
    Plan --> Keep[Preserve completed tasks]
```
