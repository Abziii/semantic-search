
from contextlib import asynccontextmanager
from urllib.error import HTTPError, URLError
import os

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from sentence_transformers import SentenceTransformer
from py_eureka_client.eureka_client import EurekaClient


MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
EMBEDDING_DIMENSION = 384


class EmbedRequest(BaseModel):
    texts: list[str] = Field(min_length=1)


class EmbedResponse(BaseModel):
    embeddings: list[list[float]]
    model: str
    dimensions: int


class DocumentEmbeddingResponse(BaseModel):
    document_id: str
    embedding: list[float]
    model: str
    dimensions: int


def create_app(
    model=None,
    eureka_client=None,
) -> FastAPI:

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.model = model or SentenceTransformer(MODEL_NAME)

        client = eureka_client or EurekaClient(
            eureka_server=os.getenv(
                "EUREKA_SERVER_URL",
                "http://127.0.0.1:8761",
            ),
            eureka_context="/eureka",
            app_name=os.getenv(
                "SERVICE_NAME",
                "EMBEDDING-SERVICE",
            ),
            instance_ip=os.getenv("INSTANCE_IP", "127.0.0.1"),
            instance_host=os.getenv("INSTANCE_HOST", "localhost"),
            instance_port=int(os.getenv("SERVICE_PORT", "8001")),
            strict_service_error_policy=False,
        )

        app.state.eureka_client = client

        try:
            await client.start()
            yield
        finally:
            await client.stop()

    app = FastAPI(
        title="Embedding Service",
        description="Generates semantic text embeddings.",
        version="1.0.0",
        lifespan=lifespan,
    )

    @app.get("/health")
    def health_check():
        return {
            "status": "healthy",
            "service": "embedding-service",
            "model": MODEL_NAME,
            "dimensions": EMBEDDING_DIMENSION,
        }

    @app.post("/embed", response_model=EmbedResponse)
    def generate_embeddings(request: EmbedRequest):

        if any(not text.strip() for text in request.texts):
            raise HTTPException(
                status_code=422,
                detail="Texts cannot be empty",
            )

        try:
            embeddings = app.state.model.encode(
                request.texts,
                normalize_embeddings=True,
                convert_to_numpy=True,
            )

            return EmbedResponse(
                embeddings=embeddings.tolist(),
                model=MODEL_NAME,
                dimensions=EMBEDDING_DIMENSION,
            )

        except Exception as error:
            raise HTTPException(
                status_code=500,
                detail=f"Embedding generation failed: {error}",
            )

    @app.post(
        "/embed-document/{document_id}",
        response_model=DocumentEmbeddingResponse,
    )
    async def embed_document(document_id: str):

        try:
            document = await app.state.eureka_client.do_service(
                "DOCUMENT-SERVICE",
                f"/documents/{document_id}",
                return_type="json",
                timeout=10,
            )

        except HTTPError as error:
            if error.code == 404:
                raise HTTPException(
                    status_code=404,
                    detail="Document not found",
                )

            raise HTTPException(
                status_code=502,
                detail="Document Service returned an error",
            )

        except (URLError, TimeoutError) as error:
            import traceback

            print("=== EUREKA COMMUNICATION ERROR ===")
            print("Error type:", type(error))
            print("Error args:", error.args)
            print("Error reason:", getattr(error, "reason", None))
            traceback.print_exc()
            print("==================================")

            raise HTTPException(
                status_code=503,
                detail=f"Document Service is unavailable: {error!r}",
            )

        except Exception as error:
            raise HTTPException(
                status_code=502,
                detail=f"Communication with Document Service failed: {error}",
            )

        if not isinstance(document, dict) or not document.get("text"):
            raise HTTPException(
                status_code=502,
                detail="Document Service returned invalid document data",
            )

        try:
            embeddings = app.state.model.encode(
                [document["text"]],
                normalize_embeddings=True,
                convert_to_numpy=True,
            )

            return DocumentEmbeddingResponse(
                document_id=document_id,
                embedding=embeddings[0].tolist(),
                model=MODEL_NAME,
                dimensions=EMBEDDING_DIMENSION,
            )

        except Exception as error:
            raise HTTPException(
                status_code=500,
                detail=f"Embedding generation failed: {error}",
            )

    return app


app = create_app()
