# Memory Graph v1.0: Architecture & Operator Guide

This document provides a detailed technical overview of the Memory Graph Library v1.0, including system architecture, data models, and operational workflows.

## 1. System Architecture

The following diagram illustrates the high-level components and their interactions:

```mermaid
graph TD
    User([User Application]) --> API[FastAPI Gateway]
    API --> Pipeline[Pipeline Service]
    API --> Retrieval[Retrieval Service]
    API --> Ops[Operator Dashboard]
    
    subgraph Core Services
        Pipeline --> Embedding[Embedding Service]
        Pipeline --> Namespace[Namespace Service]
        Retrieval --> VectorSearch[Vector Search]
        Retrieval --> FulltextSearch[Fulltext Search]
    end
    
    subgraph Storage Layer
        VectorSearch --> Neo4j[(Neo4j 5.26)]
        FulltextSearch --> Neo4j
        Namespace --> Neo4j
    end
    
    subgraph Maintenance Layer
        Scheduler[Scheduler Service] --> Hygiene[Hygiene Service]
        Hygiene --> Decay[Decay Logic]
        Hygiene --> Retention[Retention Service]
        Hygiene --> Health[Metrics Service]
        Decay --> Neo4j
        Retention --> Neo4j
        Health --> Neo4j
    end
```

## 2. Data Model (Schema v1.0)

The memory system uses a hierarchical, multi-tenant graph structure tailored for AI memory.

```mermaid
erDiagram
    NAMESPACE ||--o{ PROJECT : "scopes"
    NAMESPACE ||--o{ EPISODE : "scopes"
    PROJECT ||--o{ EPISODE : "contains"
    
    EPISODE ||--|{ EVENT : "contains"
    EVENT ||--o| DECISION : "led_to"
    DECISION ||--o| OUTPUT : "produced"
    
    EPISODE ||--o{ FACT : "extracted"
    EPISODE ||--o{ INSIGHT : "extracted"
    EPISODE ||--o{ PREFERENCE : "extracted"
    
    FACT ||--o{ MEMORY_BLOCK : "stored_in"
    INSIGHT ||--o{ MEMORY_BLOCK : "stored_in"
    
    EPISODE {
        string summary
        float importance
        float stale_score
        datetime timestamp
    }
    
    EVENT {
        string type
        string summary
        datetime timestamp
    }
```

## 3. Memory Lifecycle

Memories progress through a lifecycle of ingestion, evaluation, and eventual archiving or deletion.

```mermaid
stateDiagram-v2
    [*] --> Ingested: Chat/Event Input
    Ingested --> Active: Salience Evaluation
    
    state Active {
        [*] --> Promoted: Frequent/Important
        Promoted --> Decaying: Time Passage
    }
    
    Decaying --> Stale: age > window
    Stale --> Archived: Retention Policy (Archive)
    Stale --> Deleted: Retention Policy (Delete)
    
    Archived --> [*]
    Deleted --> [*]
```

## 4. Retrieval Pipeline

V1.0 supports hybrid semantic retrieval, combining vector embeddings and fulltext indexing.

```mermaid
sequenceDiagram
    participant U as User/Agent
    participant R as Retrieval Service
    participant N as Neo4j
    
    U->>R: Query ("How to fix ETL?")
    R->>R: Generate Embedding (128d)
    
    par Vector Search
        R->>N: call db.index.vector.queryNodes
        N-->>R: Top K semantic matches
    and Fulltext Search
        R->>N: call db.index.fulltext.queryNodes
        N-->>R: Top K keyword matches
    end
    
    R->>R: Rerank & Merge (Reciprocal Rank Fusion)
    R-->>U: Final Results (Context Bundle)
```

## 5. Operations & Maintenance

### Management CLI
The V1.0 package includes a unified CLI for operators:
- `memory-graph-cli bootstrap`: Initialize schema and indexes.
- `memory-graph-cli maintenance run`: Trigger hygiene, decay, and retention.
- `memory-graph-cli bundle export`: Export namespace data to portable JSON.

### Health Dashboard
Operators can monitor graph health via the integrated dashboard:
- **Index Status**: Real-time state of semantic indexes.
- **Growth Metrics**: Node and relationship counts by namespace.
- **SLA Alerts**: Monitoring of review queues and automation job history.
