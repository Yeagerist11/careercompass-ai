# Entity relationship diagram

The diagram shows primary/foreign keys and principal relationships. Full fields, constraints, indexes, validation and deletion behavior are in [database-design.md](../database-design.md).

```mermaid
erDiagram
    USER ||--o| CANDIDATE_PROFILE : owns
    USER ||--o{ AUTH_SESSION : authenticates
    USER ||--o{ AUDIT_LOG : records
    CANDIDATE_PROFILE ||--o{ EDUCATION : includes
    CANDIDATE_PROFILE ||--o{ WORK_EXPERIENCE : includes
    CANDIDATE_PROFILE ||--o{ PROJECT : includes
    CANDIDATE_PROFILE ||--o{ CERTIFICATION : includes
    CANDIDATE_PROFILE ||--o{ RESUME : uploads
    CANDIDATE_PROFILE ||--o{ CANDIDATE_SKILL : claims
    CANDIDATE_PROFILE ||--o{ CANDIDATE_TARGET_ROLE : selects
    JOB_ROLE ||--o{ CANDIDATE_TARGET_ROLE : targets
    JOB_ROLE o|--o{ CANDIDATE_PROFILE : primary
    RESUME o|--o{ EDUCATION : provenance
    RESUME o|--o{ WORK_EXPERIENCE : provenance
    RESUME o|--o{ PROJECT : provenance
    RESUME o|--o{ CERTIFICATION : provenance
    RESUME o|--o{ CANDIDATE_SKILL : provenance
    SKILL o|--o{ SKILL : parent
    SKILL ||--o{ CANDIDATE_SKILL : identifies
    CANDIDATE_PROFILE ||--o{ JOB_DESCRIPTION : saves
    JOB_ROLE o|--o{ JOB_DESCRIPTION : categorizes
    JOB_DESCRIPTION ||--o{ JOB_REQUIRED_SKILL : requires
    SKILL ||--o{ JOB_REQUIRED_SKILL : identifies
    CANDIDATE_PROFILE ||--o{ MATCH_RESULT : receives
    JOB_DESCRIPTION ||--o{ MATCH_RESULT : compares
    MATCH_RESULT ||--o{ SKILL_GAP : explains
    SKILL ||--o{ SKILL_GAP : concerns
    JOB_REQUIRED_SKILL o|--o{ SKILL_GAP : snapshot_of
    SKILL ||--o{ ASSESSMENT : tests
    ASSESSMENT ||--o{ QUESTION : contains
    ASSESSMENT ||--o{ ASSESSMENT_ATTEMPT : version
    CANDIDATE_PROFILE ||--o{ ASSESSMENT_ATTEMPT : takes
    ASSESSMENT_ATTEMPT ||--o{ ASSESSMENT_ANSWER : submits
    QUESTION ||--o{ ASSESSMENT_ANSWER : answers
    ASSESSMENT_ATTEMPT o|--o{ CANDIDATE_SKILL : demonstrates
    CANDIDATE_PROFILE ||--o{ LEARNING_ROADMAP : owns
    JOB_DESCRIPTION ||--o{ LEARNING_ROADMAP : targets
    MATCH_RESULT o|--o{ LEARNING_ROADMAP : derives
    LEARNING_ROADMAP ||--o{ LEARNING_TASK : schedules
    SKILL ||--o{ LEARNING_TASK : develops
    CANDIDATE_PROFILE ||--o{ JOB_APPLICATION : tracks
    JOB_DESCRIPTION o|--o{ JOB_APPLICATION : relates

    USER {
        uuid id PK
        string email UK
    }
    AUTH_SESSION {
        uuid id PK
        uuid user_id FK
        string refresh_jti_hash UK
    }
    CANDIDATE_PROFILE {
        uuid id PK
        uuid user_id FK, UK
        uuid primary_role_id FK
        bigint revision
    }
    CANDIDATE_TARGET_ROLE {
        uuid id PK
        uuid profile_id FK
        uuid role_id FK
    }
    EDUCATION {
        uuid id PK
        uuid profile_id FK
        uuid source_resume_id FK
    }
    WORK_EXPERIENCE {
        uuid id PK
        uuid profile_id FK
        uuid source_resume_id FK
    }
    PROJECT {
        uuid id PK
        uuid profile_id FK
        uuid source_resume_id FK
    }
    CERTIFICATION {
        uuid id PK
        uuid profile_id FK
        uuid source_resume_id FK
    }
    RESUME {
        uuid id PK
        uuid profile_id FK
        string storage_key UK
        string status
    }
    SKILL {
        uuid id PK
        uuid parent_id FK
        string slug UK
    }
    CANDIDATE_SKILL {
        uuid id PK
        uuid profile_id FK
        uuid skill_id FK
        uuid resume_id FK
        uuid attempt_id FK
    }
    JOB_ROLE {
        uuid id PK
        string slug UK
    }
    JOB_DESCRIPTION {
        uuid id PK
        uuid profile_id FK
        uuid role_id FK
        bigint revision
    }
    JOB_REQUIRED_SKILL {
        uuid id PK
        uuid job_id FK
        uuid skill_id FK
        string priority
    }
    MATCH_RESULT {
        uuid id PK
        uuid profile_id FK
        uuid job_id FK
        bigint profile_revision
        bigint job_revision
        date as_of_month
        decimal score
    }
    SKILL_GAP {
        uuid id PK
        uuid match_id FK
        uuid skill_id FK
        uuid requirement_id FK
    }
    ASSESSMENT {
        uuid id PK
        uuid skill_id FK
        int version
    }
    QUESTION {
        uuid id PK
        uuid assessment_id FK
    }
    ASSESSMENT_ATTEMPT {
        uuid id PK
        uuid profile_id FK
        uuid assessment_id FK
    }
    ASSESSMENT_ANSWER {
        uuid id PK
        uuid attempt_id FK
        uuid question_id FK
    }
    LEARNING_ROADMAP {
        uuid id PK
        uuid profile_id FK
        uuid job_id FK
        uuid match_id FK
    }
    LEARNING_TASK {
        uuid id PK
        uuid roadmap_id FK
        uuid skill_id FK
    }
    JOB_APPLICATION {
        uuid id PK
        uuid profile_id FK
        uuid job_id FK
    }
    AUDIT_LOG {
        uuid id PK
        uuid user_id FK
        uuid request_id
    }
```
