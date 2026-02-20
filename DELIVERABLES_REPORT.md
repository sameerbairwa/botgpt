
# BOT GPT: Architecture & Design Report

## A) Architecture & Design

### 1. High-level Architecture Diagram

The architecture is designed for scalability and separation of concerns.

![System Architecture](system_architecture_diagram_1771526718437.png)

1.  **API Layer**: Powered by **FastAPI**. It handles authentication, request validation (Pydantic), and routing. It is stateless to allow easy horizontal scaling behind a Load Balancer.
2.  **Service Layer**: Encapsulates business logic. Major components:
    *   **Conversation Service**: Orchestrates chat flows, persists messages, and manages state.
    *   **RAG Engine**: Handles document ingestion, chunking, embedding generation using OpenAI, and vector retrieval.
    *   **LLM Integration/Engine**: Manages communication with OpenAI, context window truncation, and system prompt injection.
3.  **DB / Persistence Layer**:
    *   Relational DB (**PostgreSQL**) for structured data (Users, Conversations, Messages).
    *   Vector DB (**ChromaDB**/Pinecone) for semantic search over documents.
4.  **External Services**: OpenAI API (GPT-4o) for generation and embeddings.

### 2. Tech Stack Justification

*   **FastAPI + PostgreSQL + ChromaDB + OpenAI API**

| Component | Choice | Justification |
| :--- | :--- | :--- |
| **Framework** | **FastAPI** | High performance (async), auto-generated Swagger docs, strict typing with Pydantic ensures data integrity. |
| **Database** | **PostgreSQL** | Robust relational data integrity, JSONB support for flexible metadata, and excellent concurrency for chat history. |
| **Vector DB** | **ChromaDB** | Simple, embeddable vector store for RAG prototypes. Easy to migrate to **Pinecone** or **Qdrant** for production scale. |
| **LLM** | **OpenAI** | State-of-the-art reasoning capabilities essential for complex RAG tasks that open-source models (Llama 3 8B) might struggle with. |

---

## B) Data & Storage Design

### Database Choice
**Prototype Implementation**: **SQLite** (via SQLAlchemy)
*   **Why?**: Zero-configuration, file-based database ideal for rapid local development and testing as per the Case Study guidelines.

**Production Design Recommendation**: **PostgreSQL**
*   **Why?**: Relational integrity is critical for mapping `Users` -> `Conversations` -> `Messages`. NoSQL (MongoDB) offers flexibility but lacks the strict schema enforcement beneficial for enterprise chat logs. Postgres's reliability and ecosystem (pgvector for RAG, replication for scale) make it the industry standard for handling 1M+ users.

### Efficient History & Ordering
*   **Efficiency**: We use **Pagination** (limit/offset) for fetching conversation lists. For active chat context, we fetch only the last $N$ messages (e.g., last 20) indexed by time.
*   **Ordering**: The `Message` table includes a `timestamp` (or `created_at`) column indexed B-Tree. All queries strictly order by `timestamp ASC` to preserve the conversation flow.

### Schema Model

**Prototype Schema (Current Implementation):**

1.  **User**
    *   `id`: Integer (PK)
    *   `email`: String (Unique, Indexed)
    *   *Note*: Simple integer ID for SQLite compatibility.

2.  **Conversation**
    *   `id`: Integer (PK)
    *   `user_id`: Integer (FK -> Users.id)
    *   `mode`: String ('open', 'rag')
    *   `metadata_json`: JSON (Stores summaries, tags, etc.)
    *   `created_at`: DateTime

3.  **Message**
    *   `id`: Integer (PK)
    *   `conversation_id`: Integer (FK -> Conversations.id)
    *   `role`: String ('user', 'assistant')
    *   `content`: Text
    *   `timestamp`: DateTime (Indexed for time-based retrieval)

**Production Optimizations (Recommended):**
*   Use `UUID` for all primary keys to prevent enumeration attacks and allow easy data merging.
*   Add `token_count` to Messages for precise cost tracking.
*   Add `preferences` JSONB to Users for personalized system prompts.

---

## C) REST API Design

### POST /api/conversations
Starts a new chat session.
*   **Payload**: `{"user_email": "user@example.com", "mode": "open"}`
*   **Response**: `{"id": 101, "created_at": "2024-02-20...", "user_id": 5}`

### POST /api/conversations/{id}/messages
Sends a message to the bot.
*   **Payload**: `{"message": "Hello, how does this work?"}`
*   **Response**:
    ```json
    {
      "response": "I can help you with that...",
      "history_summary": "User asked about functionality..."
    }
    ```

### GET /api/conversations/{id}
Retrieves history.
*   **Pagination**: Supports `?limit=50&offset=0` to fetch history in chunks.
*   **Response**: List of Message objects `[{"role": "user", "content": "..."}]` sorted chronologically.

### Design Principles
*   **URL Structure**: Resource-oriented hierarchy (`/users/../conversations`, `/conversations/../messages`).


## D) LLM Context & Cost Management

### Context Construction
The context passed to the LLM is constructed dynamically:
`System Prompt` + `Vector Context (RAG only)` + `Conversation History (Last N)` + `User Query`.

### Exceeding Limits & Strategies
When history exceeds the model's context window (e.g., 128k tokens):
1.  **Sliding Window**: We only retain the last $K$ messages (e.g., 10) in the raw prompt.
2.  **Summarization (Implemented)**: Older messages are processed by a cheaper model (`gpt-4o-mini`) to generate a concise summary. This summary is injected as a `System Message` at the start, preserving long-term context without token bloat.
3.  **Cost Reduction**:
    *   **Tokenizer**: We count tokens *before* sending via `tiktoken`.
    *   **Caching**: (Future) Semantic caching of identical queries (Redis) to skip LLM calls entirely.

---

## E) Error Handling & Scalability

### Failure Points & Mitigation
| Failure Point | Impact | Mitigation Strategy |
| :--- | :--- | :--- |
| **LLM Timeout** | User waits indefinitely. | Set strict 30s timeout on API calls. Return "Service busy, please try again" gracefully. |
| **DB Write Failure** | Message lost. | Wrap DB ops in transactions. If commit fails, rollback and alert user. |
| **Token Limit** | Request rejected by OpenAI. | Pre-emptive truncation (sliding window) + proactive summarization. |

### Scalability (1M Users)
**Bottleneck**: The Database (PostgreSQL) and Vector Search (Chroma) will hit I/O limits.

**Scaling Strategy**:
1.  **Queue-Based Processing**: Move LLM generation to background workers (**Celery** + **Redis**). API acknowledges receipt (`202 Accepted`) and client polls or uses WebSockets for the reply.
2.  **Database Sharding**: Partition the `Messages` table by `conversation_id` or `user_id` to distribute write load.
3.  **Read Replicas**: Use 1 Primary DB for writes and 3+ Replicas for high-volume read operations (history fetching).
4.  **Distributed Vector DB**: Migrate from local Chroma to a distributed cluster (e.g., **Weaviate** or managed Pinecone).
