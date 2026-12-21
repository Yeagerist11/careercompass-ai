# System architecture

```mermaid
flowchart LR
    Person[Job seeker] --> React[React + TypeScript UI]
    React <-->|HTTPS / JSON / multipart| Gateway[Same-origin proxy]
    subgraph Backend[Single Django deployment]
        Gateway <--> API[DRF API v1 / Swagger]
        API --> Auth[Accounts / JWT / permissions]
        API --> Profile[Profiles / resumes]
        API --> Jobs[Jobs / skill taxonomy]
        API --> Match[Matching / gaps / simulator]
        API --> Assessment[Assessments]
        API --> Roadmap[Roadmaps]
        API --> Analytics[Analytics / applications]
        Profile --> NLP[Bounded extraction / preprocessing]
        Jobs --> NLP
        NLP --> Skills[Skill identification / normalization]
        Match --> Score[Shared compatibility engine]
        Embed[Local sentence embeddings] --> Score
        Skills --> Score
        Match --> Embed
        Assessment --> Profile
        Match --> Roadmap
        Roadmap -. optional advice .-> AI[Validated AI provider adapter]
        Auth --> DB[(PostgreSQL)]
        Profile --> DB
        Jobs --> DB
        Match --> DB
        Assessment --> DB
        Roadmap --> DB
        Analytics --> DB
        Profile --> Store[(Private file volume)]
    end
    AI -. opt-in .-> Provider[OpenAI or configured provider]
    Fixtures[Versioned synthetic fixtures] --> Eval[Offline ML evaluation]
    Eval -. same algorithms .-> Score
    Eval --> MLflow[(MLflow experiment store)]
    Git[GitHub Actions] --> Checks[Test / lint / build / evaluation smoke]
    Checks --> Images[Verified container images]
    Images -. approved deployment .-> Backend
    classDef client fill:#eff6ff,stroke:#2563eb,color:#172554
    classDef logic fill:#ecfdf5,stroke:#047857,color:#064e3b
    classDef store fill:#f1f5f9,stroke:#475569,color:#0f172a
    class Person,React,Gateway client
    class API,Auth,Profile,Jobs,Match,Assessment,Roadmap,Analytics,NLP,Skills,Score,Embed,AI logic
    class DB,Store,MLflow store
```

Solid arrows are application calls or data reads/writes. Dashed arrows designate optional integrations, offline reuse or approved deployment.
