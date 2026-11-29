# Semantic Search — Microservices

## 1. Project Description

Semantic Search is a microservice-based application designed to process text documents and generate numerical vector representations for future semantic search operations.

The project is developed incrementally through laboratory stages (LAB1–LAB4). Each stage extends the existing implementation while preserving the responsibilities of individual services.

The current implementation includes:

- Document Service — document storage, validation and retrieval.
- Embedding Service — text embedding generation.
- Eureka Server — service registration and discovery.
- API Gateway — a unified entry point for external HTTP requests.
- SQLite — persistent document storage.
- Redis — document retrieval cache.

The services communicate using REST over HTTP with JSON data.

## 2. Service Responsibilities

### 2.1 Document Service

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

The service does not generate embeddings or perform similarity calculations.

### 2.2 Embedding Service

Embedding Service is responsible for:

- Accepting text input.
- Generating numerical vector representations.
- Loading and executing the Sentence Transformers model.
- Retrieving documents from Document Service when requested by document ID.
- Returning generated embeddings.

The service uses `sentence-transformers/all-MiniLM-L6-v2`, which generates 384-dimensional vectors.

It does not own or persist document records.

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
| Eureka Server | Service registration and discovery | Service instances |
| API Gateway | Routes external requests to microservices | Routing configuration |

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

Both microservices register themselves with Eureka:

| Service | Logical name | Port |
|---|---|---|
| Document Service | DOCUMENT-SERVICE | 8000 |
| Embedding Service | EMBEDDING-SERVICE | 8001 |

The Embedding Service uses Eureka to locate the Document Service when processing a document by its identifier.

The API Gateway also uses Eureka to locate service instances through logical service names.

### 4.6 Implemented Communication Flow

```mermaid
sequenceDiagram
    participant Client
    participant Gateway as API Gateway
    participant Eureka
    participant Embedding as Embedding Service
    participant Document as Document Service
    participant Redis
    participant SQLite

    Client->>Gateway: POST /api/embed-document/{id}
    Gateway->>Eureka: Locate EMBEDDING-SERVICE
    Eureka-->>Gateway: Service instance
    Gateway->>Embedding: POST /embed-document/{id}
    Embedding->>Eureka: Locate DOCUMENT-SERVICE
    Eureka-->>Embedding: Service instance
    Embedding->>Document: GET /documents/{id}
    Document->>Redis: Check document cache
    Redis-->>Document: Cached data or cache miss
    Document->>SQLite: Retrieve document if needed
    SQLite-->>Document: Document record
    Document-->>Embedding: Document JSON
    Embedding->>Embedding: Generate 384-dimensional embedding
    Embedding-->>Gateway: Embedding response
    Gateway-->>Client: HTTP response
```

### 4.7 Planned Architecture Extensions

The current implementation establishes the Document Service, Embedding Service, service discovery and API Gateway.

Further planned components include:

- Search Service for similarity search orchestration.
- Vector database integration using ChromaDB.

These components are not part of the currently implemented LAB4 Gateway integration.

## 5. API Documentation

### 5.1 Document Service Endpoints

| Method | Endpoint | Description | Success |
|---|---|---|---|
| GET | /health | Health check | 200 |
| GET | /documents | Retrieve all documents | 200 |
| GET | /documents/{document_id} | Retrieve one document | 200 |
| POST | /documents | Create a new document | 201 |
| PATCH | /documents/{document_id} | Update an existing document | 200 |

#### GET /health

Checks whether the service is running.

Example response:

```json
{
  "status": "healthy",
  "service": "document-service"
}
```

#### GET /documents

Returns all stored documents. If no documents exist, the service returns an empty list.

#### GET /documents/{document_id}

Returns a document with the specified identifier.

This endpoint uses Redis caching. The response includes an `X-Cache` header:

| Header | Meaning |
|---|---|
| MISS | Document was not found in Redis and was retrieved from SQLite |
| HIT | Document was found in Redis |
| BYPASS | Redis was unavailable and the application retrieved data directly from SQLite |

If the document does not exist, the service returns `404 Not Found`.

#### POST /documents

Creates a new document.

Successful response: `201 Created`.

If the document ID already exists or another document has identical normalized text, the service returns `409 Conflict`.

#### PATCH /documents/{document_id}

Updates selected fields of an existing document:

- title
- description
- text

The service updates the document in SQLite and invalidates its Redis cache entry after the database transaction has been committed.

Successful response: `200 OK`.

A missing document returns `404 Not Found`. Invalid update data returns `422 Unprocessable Entity`. An update that would create duplicate normalized text returns `409 Conflict`.

### 5.2 Embedding Service Endpoints

The Embedding Service exposes the following operations:

| Method | Endpoint | Description |
|---|---|---|
| GET | /health | Health check |
| POST | /embed | Generate embeddings for supplied texts |
| POST | /embed-document/{document_id} | Retrieve a document and generate its embedding |

The `/embed` endpoint accepts a JSON body containing a list of texts:

```json
{
  "texts": [
    "Semantic search uses vector representations of text."
  ]
}
```

The generated vectors have 384 dimensions.

The `/embed-document/{document_id}` endpoint retrieves the document from Document Service using Eureka before generating its embedding.

If Document Service cannot be reached, the Embedding Service returns a controlled `503 Service Unavailable` response.

## 6. Business Rules and Validation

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

The same business rule is checked when creating a document and when updating its text.

### 6.3 Invalid Requests

Incoming document data is validated using Pydantic.

Invalid data is rejected before it can be persisted.

The service uses HTTP `422 Unprocessable Entity` for validation errors.

Rejected operations must not leave partially written or inconsistent document data.

## 7. Persistent Storage

### 7.1 SQLite

LAB2 replaces the in-memory dictionary used in LAB1 with persistent SQLite storage.

SQLite stores document records in a local database file.

Default database URL:

```text
sqlite:///./document-service/app.db
```

The database is the authoritative source of document data. Redis is not used as the primary storage system.

### 7.2 SQLAlchemy

SQLAlchemy is used as the Object-Relational Mapping (ORM) layer.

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

### 7.3 Persistence After Restart

SQLite stores data in a file. Restarting the Uvicorn process does not remove previously saved documents.

This behavior was verified by creating a document, stopping the service, starting it again with the same database configuration and retrieving the previously saved document.

## 8. Redis Cache

### 8.1 Purpose of Cache

Redis reduces repeated database reads for frequently requested documents.

Only the detail endpoint is cached:

```http
GET /documents/{document_id}
```

SQLite remains the authoritative source of document data.

### 8.2 Cache-Aside Strategy

The service uses the Cache-Aside pattern:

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

### 8.4 Time To Live (TTL)

Cached documents have a limited lifetime.

The default TTL is 60 seconds.

After expiration, Redis removes the cached entry. The next read is handled as a cache miss and retrieves the current document from SQLite.

### 8.5 Cache Invalidation

When a document is successfully updated, the service first commits the change to SQLite and then attempts to invalidate the corresponding Redis key.

After successful invalidation, the next GET request returns `MISS`, retrieves the updated document from SQLite and stores the new representation in Redis.

Subsequent requests return `HIT`.

### 8.6 Redis Failure Handling

Redis is an optional performance component and must not prevent access to persistent document data.

When Redis is unavailable:

- GET requests bypass the cache and retrieve documents from SQLite.
- POST requests can still save documents to SQLite.
- PATCH requests can still update documents in SQLite.
- Redis errors must not roll back an already committed database transaction.

### 8.7 Cache Consistency Limitations

If cache invalidation fails after a successful database commit, an old cached value could remain available until its TTL expires or the cache entry is removed.

This means that cache invalidation is best-effort when Redis is unavailable.

The TTL limits how long such stale data can remain in Redis.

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
| Java | Gateway programming language |
| Spring Boot | Gateway application framework |
| Spring Cloud Gateway Server WebFlux | Reactive API Gateway |
| Maven | Gateway build and dependency management |

### 9.2 Dependencies

The project uses separate requirements files for each microservice.

Install Document Service dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install -r .\document-service\requirements.txt
```

Install Embedding Service dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install -r .\embedding-service\requirements.txt
```

The Embedding Service requires Sentence Transformers and its machine learning dependencies. The embedding model is downloaded automatically when the application loads it for the first time.

The Gateway dependencies are managed through Maven in `gateway\gateway`.

### 9.3 Starting Redis

The Document Service uses Redis as its cache.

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

The LAB3 support files are located in:

```text
aa/lab3-support/lab3-support
```

Start Eureka using Docker Compose:

```powershell
Set-Location .\aa\lab3-support\lab3-support
docker compose up -d eureka
```

The Eureka dashboard is available at:

```text
http://localhost:8761
```

After starting both microservices, their registered instances should be visible in the Eureka dashboard.

### 9.5 Running Document Service

Open a separate PowerShell terminal from the repository root:

```powershell
Set-Location C:\Users\abzim\Desktop\studia\sem\semantic-search

$env:PYTHONPATH = "$PWD\document-service"

.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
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

Open another PowerShell terminal from the repository root:

```powershell
Set-Location C:\Users\abzim\Desktop\studia\sem\semantic-search

$env:PYTHONPATH = "$PWD\embedding-service"

.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001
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

### 9.7 Running API Gateway

Open another PowerShell terminal:

```powershell
Set-Location C:\Users\abzim\Desktop\studia\sem\semantic-search\gateway\gateway

mvn spring-boot:run
```

The Gateway is available at:

```text
http://127.0.0.1:8080
```

The Gateway uses Eureka to locate the registered microservices.

### 9.8 Service Configuration

The microservices use environment variables to configure their Eureka connection and registration.

| Variable | Purpose | Default value |
|---|---|---|
| EUREKA_SERVER_URL | Eureka server address | http://127.0.0.1:8761 |
| SERVICE_NAME | Logical service name | Service-specific name |
| SERVICE_PORT | Service registration port | Service-specific port |
| INSTANCE_IP | Registered instance IP address | 127.0.0.1 |
| INSTANCE_HOST | Registered instance hostname | localhost |

The services register themselves during application startup.

### 9.9 Stopping the Application

Stop the locally running Uvicorn and Maven processes using `Ctrl+C` in their respective terminals.

Stop Redis:

```powershell
docker stop lab2-redis
```

Stop Eureka from its support directory:

```powershell
Set-Location C:\Users\abzim\Desktop\studia\sem\semantic-search\aa\lab3-support\lab3-support

docker compose down
```

The Gateway and microservices can be stopped independently.

### 9.10 Running Automated Tests

Document Service tests:

```powershell
$env:PYTHONPATH = "$PWD\document-service"
.\.venv\Scripts\python.exe -m pytest .\document-service\tests -v
```

Embedding Service tests:

```powershell
$env:PYTHONPATH = "$PWD\embedding-service"
.\.venv\Scripts\python.exe -m pytest .\embedding-service\tests -v
```

The two service test suites are run separately because both services use a Python package named `app`.

The integration tests require the relevant services, Eureka, Redis and Gateway to be running.

Run Gateway integration tests:

```powershell
.\.venv\Scripts\python.exe -m pytest .\tests\integration\test_gateway_integration.py -v
```

The project also contains a combined test script:

```powershell
.\run_all_tests.bat
```

The verified test results were:

| Test suite | Tests | Result |
|---|---:|---|
| Document Service | 8 | Passed |
| Embedding Service | 9 | Passed |
| Gateway integration | 4 | Passed |
| Total | 21 | Passed |

The integration tests use HTTPX to send real HTTP requests to the running Gateway.

They verify document retrieval, embedding generation, document creation and update, and validation errors.

---

# 10. LAB4 — API Gateway and Failure Testing

## 10.1 Objective

LAB4 introduces Spring Cloud Gateway as a single entry point for external client requests.

Instead of accessing each microservice directly, clients can use the Gateway on port `8080`.

The Gateway forwards requests to the appropriate service using Eureka service discovery.

The implementation uses:

- Spring Boot.
- Spring Cloud Gateway Server WebFlux.
- Eureka Client.
- FastAPI microservices.
- HTTPX and pytest for integration tests.

The Gateway performs routing and request forwarding. Business logic, validation, persistence and embedding generation remain inside the microservices.

## 10.2 Updated Architecture

```mermaid
flowchart TD
    Client[External Client]
    Gateway[API Gateway - 8080]
    Eureka[Eureka Server - 8761]

    Document[Document Service - 8000]
    Embedding[Embedding Service - 8001]

    SQLite[(SQLite Database)]
    Redis[(Redis Cache - 6379)]

    Client --> Gateway
    Gateway <--> Eureka

    Gateway --> Document
    Gateway --> Embedding

    Document <--> SQLite
    Document <--> Redis

    Embedding --> Eureka
    Embedding --> Document
```

The Gateway uses Eureka to resolve logical service names. The Embedding Service independently uses Eureka when it needs to retrieve a document.

## 10.3 Gateway Routes

The Gateway exposes three explicit routes.

| Client method and path | Route ID | Destination URI | Path after StripPrefix | Data owner |
|---|---|---|---|---|
| GET, POST, PATCH `/api/documents/**` | documents-route | `lb://DOCUMENT-SERVICE` | `/documents/**` | Document Service |
| POST `/api/embed` | embedding-route | `lb://EMBEDDING-SERVICE` | `/embed` | Embedding Service |
| POST `/api/embed-document/**` | embed-document-route | `lb://EMBEDDING-SERVICE` | `/embed-document/**` | Embedding Service |

The routes use:

- `Path` predicates to match incoming requests.
- `StripPrefix` to remove the external `/api` prefix.
- `lb://` logical service names to enable Eureka-based load balancing.
- `AddResponseHeader` to add the `X-Gateway: lab4` response header.

The Gateway discovery locator is disabled. Only explicitly configured routes are exposed.

## 10.4 Internal Service Endpoints

The following endpoints remain accessible directly on the microservice ports and are not exposed as separate Gateway routes:

| Service | Endpoint | Reason |
|---|---|---|
| Document Service | GET `/health` | Direct service health check |
| Embedding Service | GET `/health` | Direct service health check |

The Gateway does not expose a general-purpose route to every endpoint discovered in Eureka.

The Embedding Service's `POST /embed-document/{document_id}` operation is available externally through the explicit `/api/embed-document/{document_id}` Gateway route. Its internal call to Document Service remains a separate service-to-service operation.

Direct service access is useful for diagnostics and for checking whether a service remains operational when the Gateway is stopped.

## 10.5 Gateway Headers

The Gateway adds the following response header to successfully matched and forwarded routes:

```http
X-Gateway: lab4
```

Document retrieval can also return the cache header generated by Document Service:

```http
X-Cache: MISS
```

or:

```http
X-Cache: HIT
```

The headers have different responsibilities:

| Header | Added by | Meaning |
|---|---|---|
| X-Gateway | API Gateway | Confirms that the request passed through a configured Gateway route |
| X-Cache | Document Service | Describes the Redis cache result |

A request that does not match any Gateway route does not receive the configured `X-Gateway` header.

When a downstream service is unavailable, the Gateway may return its own error response before the configured downstream response headers are added.

## 10.6 Timeout Configuration

The Gateway uses the following timeout settings:

| Setting | Value | Purpose |
|---|---:|---|
| connect-timeout | 5000 ms | Maximum time allowed to establish a connection to a downstream service |
| response-timeout | 10 seconds | Maximum time allowed for the downstream response |

The Embedding Service also uses a 10-second timeout for its service-to-service request to Document Service.

These limits prevent requests from waiting indefinitely when a downstream service is unavailable or unresponsive.

The Gateway response timeout and the internal Embedding Service timeout are configured to the same approximate duration. This means that in slow failure scenarios the Gateway may time out before the Embedding Service returns its own controlled error response.

## 10.7 Integration Tests

The Gateway integration tests use pytest and HTTPX.

Unlike isolated unit tests, these tests send real HTTP requests to the running Gateway.

The tests verify:

1. Document retrieval through the Gateway, including `X-Gateway` and cache headers.
2. Embedding generation through the Gateway and the expected 384-dimensional vector.
3. Document creation, update and retrieval through the Gateway.
4. Validation of invalid requests and the expected `422` response.

The document creation and update test uses unique data to avoid duplicate document conflicts between repeated test runs.

The integration test suite contains four tests.

## 10.8 Failure Experiments

Six experiments were performed to examine the behavior of the system when resources or services become unavailable.

### Experiment 1 — Requesting a non-existent document

Request:

```http
GET /api/documents/lab4-nonexistent-document
```

Observed result:

| Property | Result |
|---|---|
| HTTP status | 404 Not Found |
| X-Gateway | lab4 |
| Response source | Document Service |
| Response body | Document with the requested ID was not found |

The Gateway successfully matched the route and forwarded the request to Document Service.

The `404` response was generated by the microservice because the requested document did not exist.

This confirms that the Gateway preserves the downstream service's resource-not-found response.

### Experiment 2 — Requesting a non-existent Gateway route

Request:

```http
GET /internal-only
```

Observed result:

| Property | Result |
|---|---|
| HTTP status | 404 Not Found |
| X-Gateway | Not present |
| Response source | API Gateway |
| Response body | Gateway's default Not Found response |

The request did not match any explicitly configured route.

The Gateway returned its own `404` response. The missing `X-Gateway` header indicates that the request was not forwarded through a configured route.

### Experiment 3 — Stopping Embedding Service

Embedding Service was stopped while Document Service and Gateway remained running.

Request to the unavailable service:

```http
GET /api/embed/health
```

Observed result:

| Property | Result |
|---|---|
| HTTP status | 503 Service Unavailable |
| X-Gateway | Not present |
| Response source | Gateway |
| Result | Embedding Service could not be reached |

A separate request to Document Service was then performed:

```http
GET /api/documents/doc-001
```

Observed result:

| Property | Result |
|---|---|
| HTTP status | 200 OK |
| X-Gateway | lab4 |
| X-Cache | MISS |
| Result | Document Service remained available |

This experiment confirms that stopping one microservice does not automatically stop the other microservice.

The Gateway remained operational and continued forwarding requests to Document Service.

### Experiment 4 — Stopping Document Service

Document Service was stopped while Embedding Service and Gateway remained running.

A direct health check of Embedding Service returned:

```http
GET http://127.0.0.1:8001/health
```

Observed result:

```http
200 OK
```

This confirmed that Embedding Service was still running.

A request was then sent through the Gateway to the Embedding Service operation that requires Document Service:

```http
POST /api/embed-document/doc-001
```

Observed result:

| Property | Result |
|---|---|
| HTTP status | 503 Service Unavailable |
| X-Gateway | lab4 |
| Response body | `{"detail":"Document Service is unavailable"}` |
| Response source | Embedding Service |

The Embedding Service remained operational but could not complete the requested operation because its dependency was unavailable.

A direct Gateway request to the stopped Document Service:

```http
GET /api/documents/doc-001
```

returned:

| Property | Result |
|---|---|
| HTTP status | 500 Internal Server Error |
| X-Gateway | Not present |
| Response source | Gateway |

This experiment demonstrates the difference between a service's own health and its ability to complete operations that depend on another service.

### Experiment 5 — Restarting Document Service

Document Service was started again.

The Eureka dashboard showed the `DOCUMENT-SERVICE` instance with status `UP`.

The Gateway was not restarted.

The following request was performed:

```http
GET /api/documents/doc-001
```

Observed result:

| Property | Result |
|---|---|
| HTTP status | 200 OK |
| X-Gateway | lab4 |
| X-Cache | MISS |
| Result | Document retrieved successfully |

The Embedding Service integration was also tested again:

```http
POST /api/embed-document/doc-001
```

Observed result:

| Property | Result |
|---|---|
| HTTP status | 200 OK |
| X-Gateway | lab4 |
| Embedding dimensions | 384 |
| Result | Embedding generated successfully |

The Gateway recovered access to the restarted service without requiring a Gateway restart.

The exact elapsed time between service startup and successful Gateway recovery was not measured.

### Experiment 6 — Stopping API Gateway

The Gateway process was stopped.

A request to the Gateway address:

```http
GET http://127.0.0.1:8080/api/documents/doc-001
```

returned a connection error:

```text
curl: (7) Failed to connect to 127.0.0.1 port 8080
```

There was no HTTP response because the Gateway was not running.

The microservices were checked directly.

Document Service:

```http
GET http://127.0.0.1:8000/health
```

Observed result:

```http
200 OK
```

Embedding Service:

```http
GET http://127.0.0.1:8001/health
```

Observed result:

```http
200 OK
```

Both services remained operational even though the Gateway was unavailable.

This experiment shows that the Gateway is a single point of failure for requests that depend on the unified external entry point. Direct access to the microservices remains possible.

### 10.8.1 Summary of Failure Experiments

| Experiment | Scenario | Observed result | Main conclusion |
|---|---|---|---|
| 1 | Non-existent document | 404, X-Gateway present | Downstream service generated the error |
| 2 | Non-existent route | 404, X-Gateway absent | Gateway rejected the unmatched route |
| 3 | Embedding Service stopped | Embedding route 503; Document route 200 | Services can remain independently available |
| 4 | Document Service stopped | Direct Document route 500; dependent Embedding operation 503 | Service dependency failure is handled by Embedding Service |
| 5 | Document Service restarted | Gateway routes returned 200 without Gateway restart | Eureka-based service discovery recovered |
| 6 | Gateway stopped | Connection refused on 8080; direct service health checks returned 200 | Gateway is a single point of failure for routed access |

The experiments were conducted manually using HTTP requests and service health checks.

## 10.9 Official Documentation

The implementation used official framework documentation to configure routing, service discovery and HTTP communication.

### Source 1 — Spring Cloud Gateway Reference Documentation

Source:

https://docs.spring.io/spring-cloud-gateway/reference/

Technology: Spring Cloud Gateway Server WebFlux.

Problem addressed:

The project needed a unified HTTP entry point capable of routing incoming requests to independently running microservices.

Configuration used:

- Explicit route definitions.
- Path predicates.
- `StripPrefix` filters.
- `AddResponseHeader` filters.
- Logical service URIs using `lb://`.
- Connection and response timeouts.

Verification:

The routes were tested using HTTP requests to port `8080`. Successful responses contained the `X-Gateway: lab4` header. Requests to unmatched paths returned the Gateway's own `404` response.

### Source 2 — Spring Cloud Netflix Eureka Documentation

Source:

https://docs.spring.io/spring-cloud-netflix/reference/

Technology: Spring Cloud Netflix Eureka Client.

Problem addressed:

The Gateway and microservices needed to locate one another without depending on hardcoded service instance addresses.

Configuration used:

- Eureka Server at port `8761`.
- Logical service names `DOCUMENT-SERVICE` and `EMBEDDING-SERVICE`.
- Gateway routes using `lb://DOCUMENT-SERVICE` and `lb://EMBEDDING-SERVICE`.

Verification:

The registered instances were inspected in the Eureka dashboard. Stopping and restarting Document Service demonstrated that the Gateway could recover access after the service registered again.

### Source 3 — HTTPX Documentation

Source:

https://www.python-httpx.org/

Technology: HTTPX.

Problem addressed:

The project needed automated integration tests that send real HTTP requests to the running Gateway.

Configuration used:

- HTTPX client requests.
- pytest integration tests.
- Assertions for response status codes, response bodies and headers.

Verification:

Four integration tests were executed against the Gateway. All four passed.

The exact dependency versions used by the project are defined in the Maven and Python dependency files.

## 10.10 AI Tool Usage

ChatGPT was used as an assistance tool during development.

Its use included:

- Explaining framework configuration and error messages.
- Assisting with debugging and test implementation.
- Reviewing the Gateway routing configuration.
- Helping interpret the results of failure experiments.
- Assisting with README documentation.

The implementation was verified by running the services, executing automated tests and manually sending HTTP requests.

The failure experiment results documented in this README are based on observed responses from the running application.

## 10.11 Final LAB4 Result

LAB4 extended the existing microservice application with Spring Cloud Gateway.

The final implementation provides:

- A unified external API on port `8080`.
- Explicit routes to Document Service and Embedding Service.
- Eureka-based service discovery.
- Request forwarding using `lb://` service identifiers.
- Path transformation using `StripPrefix`.
- Gateway response identification using `X-Gateway`.
- Integration tests using pytest and HTTPX.
- Manual failure experiments covering unavailable routes, unavailable services, service recovery and Gateway failure.

The experiments confirmed that the microservices can operate independently, that the Gateway can recover access to a restarted service through Eureka, and that the Gateway itself is required for access through the unified external API.