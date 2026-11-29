
import uuid

import httpx
import pytest


GATEWAY_URL = "http://127.0.0.1:8080"


@pytest.fixture
def client():
    with httpx.Client(
        base_url=GATEWAY_URL,
        timeout=30.0,
        trust_env=False,
    ) as client:
        yield client


def test_get_document_through_gateway(client):
    document_id = "lab4-gateway-test-001"

    response = client.get(f"/api/documents/{document_id}")

    assert response.status_code == 200
    assert response.headers["X-Gateway"] == "lab4"
    assert response.headers["X-Cache"] in ("MISS", "HIT", "BYPASS")
    assert response.json()["id"] == document_id


def test_embedding_service_through_gateway(client):
    response = client.post(
        "/api/embed",
        json={"texts": ["Testing embedding through API Gateway"]},
    )

    assert response.status_code == 200
    assert response.headers["X-Gateway"] == "lab4"

    data = response.json()

    assert data["model"] == "sentence-transformers/all-MiniLM-L6-v2"
    assert data["dimensions"] == 384
    assert len(data["embeddings"]) == 1
    assert len(data["embeddings"][0]) == 384


def test_create_update_and_read_document(client):
    document_id = f"lab4-integration-{uuid.uuid4().hex}"

    create_response = client.post(
        "/api/documents",
        json={
            "id": document_id,
            "title": "Integration Test",
            "description": "Created through Gateway",
            "text": f"Testing document creation and update {uuid.uuid4().hex}.",
        },
    )

    assert create_response.status_code == 201
    assert create_response.headers["X-Gateway"] == "lab4"

    update_response = client.patch(
        f"/api/documents/{document_id}",
        json={"title": "Updated Integration Test"},
    )

    assert update_response.status_code == 200
    assert update_response.headers["X-Gateway"] == "lab4"

    read_response = client.get(f"/api/documents/{document_id}")

    assert read_response.status_code == 200
    assert read_response.headers["X-Gateway"] == "lab4"
    assert read_response.headers["X-Cache"] == "MISS"
    assert read_response.json()["title"] == "Updated Integration Test"


def test_validation_error_through_gateway(client):
    response = client.post(
        "/api/documents",
        json={
            "id": f"lab4-invalid-{uuid.uuid4().hex}",
            "title": "Invalid Document",
            "description": "Missing text field",
        },
    )

    assert response.status_code == 422
    assert response.headers["X-Gateway"] == "lab4"
