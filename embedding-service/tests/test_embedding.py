
import numpy as np

from urllib.error import HTTPError, URLError

from fastapi.testclient import TestClient

from app.main import create_app


class FakeModel:
    def encode(
        self,
        texts,
        normalize_embeddings=True,
        convert_to_numpy=True,
    ):
        return np.array([
            [0.1] * 384
            for _ in texts
        ])


class FakeEurekaClient:
    def __init__(self, document=None, error=None):
        self.started = False
        self.stopped = False
        self.document = document or {
            "id": "123",
            "title": "Test document",
            "description": "Test description",
            "text": "This is a test document.",
        }
        self.error = error
        self.service_calls = []

    async def start(self):
        self.started = True

    async def stop(self):
        self.stopped = True

    async def do_service(
        self,
        service_name,
        path,
        return_type="json",
        timeout=3,
    ):
        self.service_calls.append({
            "service_name": service_name,
            "path": path,
            "return_type": return_type,
            "timeout": timeout,
        })

        if self.error:
            raise self.error

        return self.document


def create_test_client(eureka=None):
    model = FakeModel()

    if eureka is None:
        eureka = FakeEurekaClient()

    app = create_app(
        model=model,
        eureka_client=eureka,
    )

    return app, eureka


def test_health_check():
    app, _ = create_test_client()

    with TestClient(app) as client:
        response = client.get("/health")

        assert response.status_code == 200
        assert response.json()["status"] == "healthy"
        assert response.json()["dimensions"] == 384


def test_generate_embeddings():
    app, _ = create_test_client()

    with TestClient(app) as client:
        response = client.post(
            "/embed",
            json={
                "texts": [
                    "The stock market increased today.",
                    "A football team won the championship.",
                ]
            },
        )

        assert response.status_code == 200

        data = response.json()

        assert len(data["embeddings"]) == 2
        assert len(data["embeddings"][0]) == 384
        assert len(data["embeddings"][1]) == 384
        assert data["dimensions"] == 384


def test_empty_text_returns_422():
    app, _ = create_test_client()

    with TestClient(app) as client:
        response = client.post(
            "/embed",
            json={"texts": [""]},
        )

        assert response.status_code == 422


def test_empty_text_list_returns_422():
    app, _ = create_test_client()

    with TestClient(app) as client:
        response = client.post(
            "/embed",
            json={"texts": []},
        )

        assert response.status_code == 422


def test_eureka_lifecycle():
    app, eureka = create_test_client()

    with TestClient(app):
        assert eureka.started is True

    assert eureka.stopped is True


def test_embed_document_success():
    app, eureka = create_test_client()

    with TestClient(app) as client:
        response = client.post("/embed-document/123")

        assert response.status_code == 200

        data = response.json()

        assert data["document_id"] == "123"
        assert len(data["embedding"]) == 384
        assert data["dimensions"] == 384

        assert eureka.service_calls[0]["service_name"] == "DOCUMENT-SERVICE"
        assert eureka.service_calls[0]["path"] == "/documents/123"


def test_embed_document_not_found():
    eureka = FakeEurekaClient(
        error=HTTPError(
            url=None,
            code=404,
            msg="Not Found",
            hdrs=None,
            fp=None,
        )
    )

    app, _ = create_test_client(eureka)

    with TestClient(app) as client:
        response = client.post("/embed-document/999")

        assert response.status_code == 404
        assert response.json()["detail"] == "Document not found"


def test_embed_document_service_unavailable():
    eureka = FakeEurekaClient(
        error=URLError("Connection refused")
    )

    app, _ = create_test_client(eureka)

    with TestClient(app) as client:
        response = client.post("/embed-document/123")

        assert response.status_code == 503
        assert response.json()["detail"] == "Document Service is unavailable"


def test_embed_document_service_error():
    eureka = FakeEurekaClient(
        error=HTTPError(
            url=None,
            code=500,
            msg="Internal Server Error",
            hdrs=None,
            fp=None,
        )
    )

    app, _ = create_test_client(eureka)

    with TestClient(app) as client:
        response = client.post("/embed-document/123")

        assert response.status_code == 502
        assert response.json()["detail"] == "Document Service returned an error"
