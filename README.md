# Document Service

## 1. Project Description

Document Service is a microservice developed as part of a larger Semantic Search application.

Its main responsibility is storing and retrieving text documents that will later be used by the semantic search system.

The service exposes a REST API using FastAPI and communicates through HTTP requests with JSON data.

In LAB2, the service was extended with persistent storage using SQLite and SQLAlchemy. Redis was introduced as a cache for document retrieval.

SQLite is the primary and persistent data store. Redis contains temporary copies of selected document data to reduce repeated database reads.

## 2. Service Responsibilities

Document Service is responsible for:

- Storing document records.
- Retrieving all stored documents.
- Retrieving a document by its unique ID.
- Creating new documents.
- Updating existing documents.
- Validating incoming document data.
- Preventing duplicate document identifiers.
- Preventing documents with identical normalized text.
- Persisting document data in SQLite.
- Caching selected document reads using Redis.

The service does not generate embeddings, perform similarity calculations, or execute searches. These responsibilities belong to other components of the Semantic Search application.

## 3. Document Data Model

Each document contains the following fields:

| Field | Type | Description |
|---|---|---|
| id | string | Unique document identifier and primary key |
| title | string | Document title |
| description | string | Short document description |
| text | string | Full document content |

Example document:

```json
{
  "id": "doc-001",
  "title": "Artificial Intelligence",
  "description": "Introduction to AI",
  "text": "Artificial intelligence is a field of computer science."
}
```

The document ID is provided by the client.

### 3.1 Pydantic and SQLAlchemy Models

The service separates API validation from database persistence.

- The Pydantic `Document` model defines the API data structure and validates incoming requests.
- The SQLAlchemy `DocumentDB` model represents the database table and its columns.

The `documents` table stores the document records. The `id` field is the primary key.

## 4. Microservice Architecture

The Semantic Search application follows a microservice-based architecture. Each service has a separate responsibility and exposes its functionality through a REST API.

### 4.1 Implemented Services

| Service | Responsibilities | Main data |
|---|---|---|
| Document Service | Stores, validates and retrieves documents | Document records |
| Embedding Service | Converts text into numerical vector representations | Generated embeddings |

The Document Service is the source of truth for document records.

The Embedding Service retrieves document text when needed, generates embeddings and returns numerical vectors. It does not store documents or persist generated embeddings.

### 4.2 Service-to-Service Communication

The services communicate using REST over HTTP with JSON.

| Caller | Target | Operation | Purpose |
|---|---|---|---|
| Embedding Service | Document Service | GET /documents/{document_id} | Retrieve document text for embedding generation |

The communication uses Eureka service discovery. The Embedding Service addresses the Document Service by its logical service name (`DOCUMENT-SERVICE`) instead of relying on a hardcoded service URL.

The implemented integration is available through:

```http
POST /embed-document/{document_id}
```

The Embedding Service retrieves the requested document, extracts its text, generates an embedding and returns the vector representation.

### 4.3 Document Service Architecture

The Document Service uses the following components:

- FastAPI handles HTTP requests and responses.
- Pydantic validates API data.
- DocumentRepository handles database operations.
- SQLAlchemy provides ORM functionality and database sessions.
- SQLite stores persistent document records.
- DocumentCache handles cache operations.
- Redis stores cached document data.
- py-eureka-client registers the service with Eureka.

### 4.4 Embedding Service Architecture

The Embedding Service uses the following components:

- FastAPI exposes the embedding API.
- Sentence Transformers loads and executes the embedding model.
- `all-MiniLM-L6-v2` generates 384-dimensional vectors.
- py-eureka-client registers the service with Eureka.
- Eureka service discovery locates the Document Service.

The embedding model is loaded during application startup and reused for subsequent requests.

### 4.5 Service Discovery

Eureka acts as a service registry.

Both services register themselves with Eureka:

| Service | Logical name | Port |
|---|---|---|
| Document Service | DOCUMENT-SERVICE | 8000 |
| Embedding Service | EMBEDDING-SERVICE | 8001 |

The Embedding Service uses Eureka to locate the Document Service when processing a document by its identifier.

### 4.6 Implemented Communication Flow

```mermaid
sequenceDiagram
    participant Client
    participant Embedding as Embedding Service
    participant Eureka
    participant Document as Document Service

    Client->>Embedding: POST /embed-document/{id}
    Embedding->>Eureka: Locate DOCUMENT-SERVICE
    Eureka-->>Embedding: Service instance information
    Embedding->>Document: GET /documents/{id}
    Document-->>Embedding: Document JSON
    Embedding->>Embedding: Generate 384-dimensional embedding
    Embedding-->>Client: Embedding response
```

### 4.7 Planned Architecture Extensions

The current implementation establishes the Document Service, Embedding Service and service discovery.

Further planned components include:

- Search Service for similarity search orchestration.
- Vector database integration using ChromaDB.
- API Gateway for a unified external API.

These components are not part of the currently implemented LAB3 integration.

## 5. API Documentation

The service exposes five endpoints.

| Method | Endpoint | Description | Success |
|---|---|---|---|
| GET | /health | Health check | 200 |
| GET | /documents | Retrieve all documents | 200 |
| GET | /documents/{document_id} | Retrieve one document | 200 |
| POST | /documents | Create a new document | 201 |
| PATCH | /documents/{document_id} | Update an existing document | 200 |

### 5.1 GET /health

Checks whether the service is running.

Example response:

```json
{
  "status": "healthy",
  "service": "document-service"
}
```

Status code: `200 OK`.

### 5.2 GET /documents

Returns all stored documents.

Example response:

```json
[
  {
    "id": "doc-001",
    "title": "Artificial Intelligence",
    "description": "Introduction to AI",
    "text": "Artificial intelligence is a field of computer science."
  }
]
```

If no documents exist, the service returns an empty list:

```json
[]
```

Status code: `200 OK`.

### 5.3 GET /documents/{document_id}

Returns a document with the specified identifier.

Example request:

```http
GET /documents/doc-001
```

A successful request returns the document with status `200 OK`.

This endpoint uses Redis caching.

The response includes an `X-Cache` header:

| Header | Meaning |
|---|---|
| MISS | Document was not found in Redis and was retrieved from SQLite |
| HIT | Document was found in Redis |
| BYPASS | Redis was unavailable and the application retrieved data directly from SQLite |

If the document does not exist, the service returns:

```json
{
  "detail": "Document with ID 'doc-999' not found"
}
```

Status code: `404 Not Found`.

### 5.4 POST /documents

Creates a new document.

Example request:

```http
POST /documents
Content-Type: application/json
```

Request body:

```json
{
  "id": "doc-001",
  "title": "Artificial Intelligence",
  "description": "Introduction to AI",
  "text": "Artificial intelligence is a field of computer science."
}
```

Successful response returns the created document.

Status code: `201 Created`.

If the document ID already exists or another document has identical normalized text, the service returns `409 Conflict`.

### 5.5 PATCH /documents/{document_id}

Updates selected fields of an existing document.

The request can contain one or more fields:

- title
- description
- text

Example request:

```http
PATCH /documents/doc-001
Content-Type: application/json
```

Request body:

```json
{
  "title": "Updated Artificial Intelligence"
}
```

The service updates the document in SQLite and invalidates its Redis cache entry after the database transaction has been committed.

A successful request returns the updated document.

Status code: `200 OK`.

If the document does not exist, the service returns `404 Not Found`.

Invalid update data returns `422 Unprocessable Entity`. An update that would create duplicate normalized text returns `409 Conflict`.

## 6. Business Rules and Validation

The service implements business rules inherited from LAB1.

### 6.1 Unique Document Identifiers

Each document must have a unique identifier.

An attempt to create another document with an existing ID results in `409 Conflict`.

The database also enforces uniqueness through the primary key constraint.

### 6.2 Duplicate Content Prevention

The service does not allow two documents with identical normalized text.

Text normalization:

- Ignores letter case.
- Removes leading and trailing whitespace.
- Replaces sequences of whitespace characters with a single space.

Example:

```text
"Hello WORLD"
"hello world"
"  hello   world  "
```

These values are treated as identical content.

The same business rule is checked when creating a document and when updating its text.

### 6.3 Invalid Requests

Incoming document data is validated using Pydantic.

Invalid data is rejected before it can be persisted.

The service uses HTTP `422 Unprocessable Entity` for validation errors.

Rejected operations must not leave partially written or inconsistent document data.

## 7. Persistent Storage

### 7.1 SQLite

LAB2 replaces the in-memory dictionary used in LAB1 with persistent SQLite storage.

SQLite stores the document records in a local database file.

Default database URL:

```text
sqlite:///./document-service/app.db
```

The database schema is initialized when the application starts.

The database is the authoritative source of document data. Redis is not used as the primary storage system.

### 7.2 SQLAlchemy

SQLAlchemy is used as the Object-Relational Mapping (ORM) layer.

The main database components are:

| Component | Responsibility |
|---|---|
| Base | Declarative base for ORM models |
| Engine | Manages database connections |
| Session | Manages database operations and transactions |
| Session factory | Creates independent database sessions |
| DocumentDB | Represents the documents table |
| DocumentRepository | Encapsulates document database operations |

Each database operation uses its own session.

Successful write operations are committed to SQLite. If a database operation fails, the transaction can be rolled back.

The database session is closed after the operation.

### 7.3 Persistence After Restart

Unlike the in-memory dictionary used in LAB1, SQLite stores data in a file.

Therefore, restarting the Uvicorn process does not remove previously saved documents.

This behavior was verified manually by:

1. Creating a document.
2. Stopping the Uvicorn process.
3. Starting the application again with the same database configuration.
4. Retrieving the previously created document.

The document remained available after restart.

## 8. Redis Cache

### 8.1 Purpose of Cache

Redis is used to reduce repeated database reads for frequently requested documents.

Only the detail endpoint is cached:

```http
GET /documents/{document_id}
```

The cache stores a JSON representation of the document.

SQLite remains the authoritative source of document data.

### 8.2 Cache-Aside Strategy

The service uses the Cache-Aside pattern.

The read operation follows these steps:

1. The application checks Redis for the requested document.
2. If the document exists in Redis, the cached value is returned.
3. If the document is missing, the application retrieves it from SQLite.
4. The retrieved document is stored in Redis.
5. Subsequent requests can use the cached value.

```mermaid
flowchart TD
    Start[GET document]
    CacheCheck{Document in Redis?}
    ReturnCache[Return cached document - HIT]
    Database[Retrieve document from SQLite]
    StoreCache[Store document in Redis]
    ReturnDB[Return document - MISS]

    Start --> CacheCheck
    CacheCheck -->|Yes| ReturnCache
    CacheCheck -->|No| Database
    Database --> StoreCache
    StoreCache --> ReturnDB
```

### 8.3 Cache Key

Each document uses a cache key based on its ID.

Key format:

```text
lab2:document-service:document:{document_id}
```

Example:

```text
lab2:document-service:document:doc-001
```

### 8.4 Time To Live (TTL)

Cached documents have a limited lifetime.

The default TTL is 60 seconds.

After expiration, Redis removes the cached entry. The next read is therefore handled as a cache miss and retrieves the current document from SQLite.

TTL prevents cached data from remaining indefinitely.

### 8.5 Cache Invalidation

When a document is successfully updated, the service first commits the change to SQLite and then attempts to invalidate the corresponding Redis key.

This order ensures that the database remains the primary source of truth.

After successful invalidation:

1. The next GET request returns `MISS`.
2. The application retrieves the updated document from SQLite.
3. The new document representation is stored in Redis.
4. Subsequent requests return `HIT` with the updated data.

### 8.6 Redis Failure Handling

Redis is an optional performance component and must not prevent access to persistent document data.

When Redis is unavailable:

- GET requests bypass the cache and retrieve documents from SQLite.
- POST requests can still save documents to SQLite.
- PATCH requests can still update documents in SQLite.
- Redis errors must not roll back an already committed database transaction.

The application catches Redis-related errors and continues using SQLite.

### 8.7 Cache Consistency Limitations

Redis contains a temporary copy of data stored in SQLite.

If cache invalidation fails after a successful database commit, an old cached value could remain available until its TTL expires or the cache entry is removed.

This means that cache invalidation is best-effort when Redis is unavailable.

The TTL limits how long such stale data can remain in Redis.

When Redis cannot be accessed, the application bypasses it and reads directly from SQLite.

## 9. Configuration and Running the Application

### 9.1 Technologies

| Technology | Purpose |
|---|---|
| Python | Programming language |
| FastAPI | REST API framework |
| Pydantic | Request validation and data models |
| SQLAlchemy | ORM and database access |
| SQLite | Persistent document storage |
| Redis | Cache for document retrieval |
| redis-py | Python Redis client |
| Sentence Transformers | Loading and executing the embedding model |
| all-MiniLM-L6-v2 | Text embedding model generating 384-dimensional vectors |
| py-eureka-client | Registering services and discovering other services |
| Eureka | Service registry and discovery |
| Docker | Running Redis and Eureka locally |
| Uvicorn | ASGI server used to run FastAPI applications |
| HTTPX | HTTP client used in automated tests |
| pytest | Automated testing framework |

### 9.2 Dependencies

The project uses separate requirements files for each microservice.

Install Document Service dependencies:

```powershell
.\\.venv\\Scripts\\python.exe -m pip install -r .\\document-service\\requirements.txt
```

Install Embedding Service dependencies:

```powershell
.\\.venv\\Scripts\\python.exe -m pip install -r .\\embedding-service\\requirements.txt
```

The Embedding Service requires Sentence Transformers and its machine learning dependencies. The embedding model is downloaded automatically when the application loads it for the first time.

### 9.3 Starting Redis

The Document Service uses Redis 7 as its cache.

Create and start the Redis container for the first time:

```powershell
docker run --name lab2-redis -p 127.0.0.1:6379:6379 -d redis:7-alpine
```

If the container already exists, start it:

```powershell
docker start lab2-redis
```

Check whether Redis is running:

```powershell
docker ps
```

Test the Redis connection:

```powershell
docker exec lab2-redis redis-cli ping
```

The expected response is:

```text
PONG
```

### 9.4 Starting Eureka

Eureka provides service registration and discovery for the microservices.

The LAB3 support files are located in:

```text
aa/lab3-support/lab3-support
```

Start Eureka using Docker Compose:

```powershell
Set-Location .\\aa\\lab3-support\\lab3-support
docker compose up -d
```

The Eureka dashboard is available at:

```text
http://localhost:8761
```

After starting both microservices, their registered instances should be visible in the Eureka dashboard.

To stop Eureka:

```powershell
docker compose down
```

### 9.5 Running Document Service

Run the Document Service from the repository root:

```powershell
$env:EUREKA_SERVER_URL="http://127.0.0.1:8761"
$env:SERVICE_NAME="DOCUMENT-SERVICE"
$env:SERVICE_PORT="8000"

.\\.venv\\Scripts\\python.exe -m uvicorn app.main:app --app-dir .\\document-service --host 127.0.0.1 --port 8000 --reload
```

The service is available at:

```text
http://127.0.0.1:8000
```

Interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

### 9.6 Running Embedding Service

Run the Embedding Service in a separate terminal from the repository root:

```powershell
$env:EUREKA_SERVER_URL="http://127.0.0.1:8761"
$env:SERVICE_NAME="EMBEDDING-SERVICE"
$env:SERVICE_PORT="8001"

.\\.venv\\Scripts\\python.exe -m uvicorn app.main:app --app-dir .\\embedding-service --host 127.0.0.1 --port 8001 --reload
```

During application startup, the Sentence Transformers model is loaded.

The service is available at:

```text
http://127.0.0.1:8001
```

Interactive API documentation:

```text
http://127.0.0.1:8001/docs
```

### 9.7 Service Configuration

The microservices use environment variables to configure their Eureka connection and registration.

| Variable | Purpose | Default value |
|---|---|---|
| EUREKA_SERVER_URL | Eureka server address | http://127.0.0.1:8761 |
| SERVICE_NAME | Logical service name | Service-specific name |
| SERVICE_PORT | Service registration port | Service-specific port |
| INSTANCE_IP | Registered instance IP address | 127.0.0.1 |
| INSTANCE_HOST | Registered instance hostname | localhost |

The services register themselves during application startup and unregister when the application shuts down.

### 9.8 Running Automated Tests

The Document Service tests can be executed with:

```powershell
.\\.venv\\Scripts\\python.exe -m pytest .\\document-service\\tests -v
```

The Embedding Service tests can be executed with:

```powershell
.\\.venv\\Scripts\\python.exe -m pytest .\\embedding-service\\tests -v
```

The tests verify API behavior, input validation, service lifecycle, embedding generation and service-to-service communication using test doubles.

The integration endpoint is tested independently using a fake Eureka client. Manual integration testing is also performed with the actual Eureka server and both running microservices.