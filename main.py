"""Backend — API REST para generación y gestión de contenidos con IA.

FASE 6 — Pulido final (según agents.md)

Este archivo contiene TODO el backend (un solo archivo Python) y cumple:
- FastAPI con Swagger/OpenAPI en /docs.
- SQLite local (database.sqlite3).
- SQLModel como ORM.
- Schemas Pydantic para validación.
- CRUD completo de contenidos.
- Endpoint IA (LangChain + OpenAI) con salida JSON estructurada.

Restricciones globales (agents.md):
- Sin frontend, templates o HTML.
- Sin variables de entorno.
- Secretos fuera del código (secrets.json) y excluidos de Git.
- No usar uvicorn directamente; ejecución con: fastapi dev main.py
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime
import json
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, ConfigDict, field_validator
from sqlmodel import Field, Session, SQLModel, create_engine, select
from starlette.exceptions import HTTPException as StarletteHttpException

from langchain_core.prompts import PromptTemplate
from langchain_openai import ChatOpenAI


# ---------------------------------------------------------------------------
# Configuración general
# ---------------------------------------------------------------------------


database_url = "sqlite:///database.sqlite3"
secrets_file_path = Path("secrets.json")


# ---------------------------------------------------------------------------
# Manejo de errores (formato estándar)
# ---------------------------------------------------------------------------


standard_error_message_invalid_prompt = "prompt inválido"
standard_error_message_invalid_data = "datos inválidos"
standard_error_message_invalid_artificial_intelligence_output = "salida IA inválida"
standard_error_message_internal_error = "error interno"
standard_error_message_missing_secrets = "secrets.json no existe o está incompleto"


# ---------------------------------------------------------------------------
# Carga de secretos (FASE 5) — SIN variables de entorno
# ---------------------------------------------------------------------------


def load_secrets_from_file(secrets_file_path: Path) -> dict[str, str]:
    """Carga secretos desde un archivo JSON.

    Reglas FASE 5 (agents.md):
    - NO usar variables de entorno.
    - NO hardcodear API keys.
    - Si el archivo no existe o está incompleto, error claro.
    """

    if not secrets_file_path.exists():
        raise StarletteHttpException(
            status_code=500,
            detail=standard_error_message_missing_secrets,
        )

    try:
        secrets_data: Any = json.loads(secrets_file_path.read_text(encoding="utf-8"))
    except Exception as exception:  # noqa: BLE001
        raise StarletteHttpException(
            status_code=500,
            detail=standard_error_message_missing_secrets,
        ) from exception

    if not isinstance(secrets_data, dict):
        raise StarletteHttpException(
            status_code=500,
            detail=standard_error_message_missing_secrets,
        )

    openai_api_key = secrets_data.get("openai_api_key")
    openai_model = secrets_data.get("openai_model")

    if not openai_api_key or not openai_model:
        raise StarletteHttpException(
            status_code=500,
            detail=standard_error_message_missing_secrets,
        )

    return {"openai_api_key": str(openai_api_key), "openai_model": str(openai_model)}


# ---------------------------------------------------------------------------
# Configuración de base de datos (SQLite + SQLModel)
# ---------------------------------------------------------------------------

engine = create_engine(database_url)


def create_database_tables() -> None:
    """Crea las tablas en SQLite si no existen."""

    SQLModel.metadata.create_all(engine)


def get_database_session() -> Session:
    """Dependencia de FastAPI: crea una sesión SQLModel y la cierra al finalizar."""

    with Session(engine) as session:
        yield session


# ---------------------------------------------------------------------------
# Modelos SQLModel (FASE 2)
# ---------------------------------------------------------------------------


class SocialMediaPost(SQLModel, table=True):
    """Modelo relacional para un contenido de redes sociales."""

    id: int | None = Field(default=None, primary_key=True)
    platform: str
    title: str
    tone: str
    content: str
    hashtags: str | None = None
    link: str | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


# ---------------------------------------------------------------------------
# Schemas Pydantic
# ---------------------------------------------------------------------------


class SocialMediaPostSchema(BaseModel):
    """Schema de salida para un post completo."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    platform: str
    title: str
    tone: str
    content: str
    hashtags: str | None = None
    link: str | None = None
    created_at: datetime


class SocialMediaPostsSchema(BaseModel):
    """Schema de salida para lista de posts."""

    items: list[SocialMediaPostSchema]


class SocialMediaPostCreateSchema(BaseModel):
    """Schema de entrada para creación de posts.

    Valida que los campos obligatorios no estén vacíos.
    """

    platform: str
    title: str
    tone: str
    content: str
    hashtags: str | None = None
    link: str | None = None

    @field_validator("platform", "title", "tone", "content")
    @classmethod
    def validate_required_text_is_not_empty(cls, value: str) -> str:
        cleaned_value = value.strip()
        if not cleaned_value:
            raise ValueError("field must not be empty")
        return cleaned_value


class SocialMediaPostUpdateSchema(BaseModel):
    """Schema de entrada para actualización parcial.

    Todos los campos son opcionales; si se envían, no pueden ser vacíos.
    """

    platform: str | None = None
    title: str | None = None
    tone: str | None = None
    content: str | None = None
    hashtags: str | None = None
    link: str | None = None

    @field_validator("platform", "title", "tone", "content", "hashtags", "link")
    @classmethod
    def validate_optional_text_is_not_empty(cls, value: str | None) -> str | None:
        if value is None:
            return None

        cleaned_value = value.strip()
        if not cleaned_value:
            raise ValueError("field must not be empty")
        return cleaned_value


class GenerateRequestSchema(BaseModel):
    """Schema de entrada para solicitud de generación por IA."""

    prompt: str

    @field_validator("prompt")
    @classmethod
    def validate_prompt_is_not_empty(cls, value: str) -> str:
        cleaned_value = value.strip()
        if not cleaned_value:
            raise ValueError("prompt must not be empty")
        return cleaned_value


# ---------------------------------------------------------------------------
# Utilidades y helpers
# ---------------------------------------------------------------------------


def get_openai_secrets(app_instance: FastAPI) -> dict[str, str]:
    """Obtiene secretos desde app.state o los carga desde secrets.json."""

    cached_secrets = getattr(app_instance.state, "openai_secrets", None)
    if isinstance(cached_secrets, dict) and cached_secrets.get("openai_api_key") and cached_secrets.get(
        "openai_model"
    ):
        return cached_secrets

    loaded_secrets = load_secrets_from_file(secrets_file_path)
    app_instance.state.openai_secrets = loaded_secrets
    return loaded_secrets


def get_social_media_post_or_404(database_session: Session, social_media_post_id: int) -> SocialMediaPost:
    """Obtiene un post por id o lanza 404."""

    social_media_post = database_session.get(SocialMediaPost, social_media_post_id)
    if social_media_post is None:
        raise StarletteHttpException(status_code=404, detail="registro no encontrado")
    return social_media_post


# ---------------------------------------------------------------------------
# Inicialización FastAPI
# ---------------------------------------------------------------------------


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Ciclo de vida de la aplicación.

    Crea la base de datos y tablas al iniciar.
    """

    create_database_tables()
    yield


app = FastAPI(
    title="API REST — Generador de contenidos para redes sociales",
    version="0.5.0",
    description=(
        "API con CRUD + generación IA (LangChain + OpenAI) y persistencia en SQLite. "
        "Swagger/OpenAPI disponible en /docs."
    ),
    lifespan=lifespan,
)


# ---------------------------------------------------------------------------
# Manejo de errores (formato estándar)
# ---------------------------------------------------------------------------


@app.exception_handler(StarletteHttpException)
async def http_exception_handler(request: Request, exception: StarletteHttpException) -> JSONResponse:
    """Convierte errores HTTP al formato estándar {"error": "mensaje"}."""

    _ = request

    return JSONResponse(status_code=exception.status_code, content={"error": str(exception.detail)})


@app.exception_handler(RequestValidationError)
async def request_validation_exception_handler(request: Request, _: RequestValidationError) -> JSONResponse:
    """Convierte errores de validación a 400 con el formato estándar."""

    if request.url.path == "/api/contents/generate":
        return JSONResponse(status_code=400, content={"error": standard_error_message_invalid_prompt})

    return JSONResponse(status_code=400, content={"error": standard_error_message_invalid_data})


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, _: Exception) -> JSONResponse:
    """Maneja errores inesperados con 500 y formato estándar."""

    _ = request
    return JSONResponse(status_code=500, content={"error": standard_error_message_internal_error})


# ---------------------------------------------------------------------------
# Endpoints CRUD (FASE 4) — RUTAS EXACTAS
# ---------------------------------------------------------------------------


@app.get("/api/contents", response_model=SocialMediaPostsSchema)
def list_social_media_posts(database_session: Session = Depends(get_database_session)) -> SocialMediaPostsSchema:
    """Lista todos los contenidos."""

    statement = select(SocialMediaPost).order_by(SocialMediaPost.id)
    items = list(database_session.exec(statement).all())
    return SocialMediaPostsSchema(items=[SocialMediaPostSchema.model_validate(item) for item in items])


@app.get("/api/contents/{id}", response_model=SocialMediaPostSchema)
def get_social_media_post_by_id(
    id: int, database_session: Session = Depends(get_database_session)
) -> SocialMediaPostSchema:
    """Obtiene un contenido por id."""

    social_media_post = get_social_media_post_or_404(database_session, id)
    return SocialMediaPostSchema.model_validate(social_media_post)


@app.post("/api/contents", response_model=SocialMediaPostSchema, status_code=201)
def create_social_media_post(
    create_schema: SocialMediaPostCreateSchema,
    database_session: Session = Depends(get_database_session),
) -> SocialMediaPostSchema:
    """Crea un contenido."""

    social_media_post = SocialMediaPost(**create_schema.model_dump())
    database_session.add(social_media_post)
    database_session.commit()
    database_session.refresh(social_media_post)
    return SocialMediaPostSchema.model_validate(social_media_post)


@app.put("/api/contents/{id}", response_model=SocialMediaPostSchema)
def update_social_media_post(
    id: int,
    update_schema: SocialMediaPostUpdateSchema,
    database_session: Session = Depends(get_database_session),
) -> SocialMediaPostSchema:
    """Actualiza un contenido por id (parcial)."""

    social_media_post = get_social_media_post_or_404(database_session, id)
    update_data = update_schema.model_dump(exclude_unset=True)
    if not update_data:
        raise StarletteHttpException(status_code=400, detail=standard_error_message_invalid_data)

    for field_name, field_value in update_data.items():
        if field_value is None:
            continue
        setattr(social_media_post, field_name, field_value)

    database_session.add(social_media_post)
    database_session.commit()
    database_session.refresh(social_media_post)
    return SocialMediaPostSchema.model_validate(social_media_post)


@app.delete("/api/contents/{id}", status_code=204)
def delete_social_media_post(
    id: int, database_session: Session = Depends(get_database_session)
) -> Response:
    """Elimina un contenido por id."""

    social_media_post = get_social_media_post_or_404(database_session, id)
    database_session.delete(social_media_post)
    database_session.commit()
    return Response(status_code=204)


# ---------------------------------------------------------------------------
# Endpoint IA (FASE 5) — RUTA EXACTA
# ---------------------------------------------------------------------------


@app.post("/api/contents/generate", response_model=SocialMediaPostSchema, status_code=201)
def generate_social_media_post(
    generate_request_schema: GenerateRequestSchema,
    database_session: Session = Depends(get_database_session),
) -> SocialMediaPostSchema:
    """Genera un contenido con IA, lo valida, lo persiste y lo retorna."""

    openai_secrets = get_openai_secrets(app)
    openai_api_key = openai_secrets["openai_api_key"]
    openai_model = openai_secrets["openai_model"]

    prompt_template = PromptTemplate(
        input_variables=["user_prompt"],
        template=(
            "Eres un generador de contenidos para redes sociales.\n"
            "Responde EXCLUSIVAMENTE en JSON válido.\n"
            "NO agregues texto adicional, NO agregues markdown, NO uses backticks.\n"
            "Usa EXACTAMENTE estos campos (en cualquier orden):\n"
            "platform, title, tone, content, hashtags, link\n\n"
            "Reglas:\n"
            "- platform: string (ej: linkedin, instagram, x)\n"
            "- title: string\n"
            "- tone: string (ej: profesional, casual)\n"
            "- content: string (contenido completo)\n"
            "- hashtags: string o null\n"
            "- link: string o null\n\n"
            "Prompt del usuario:\n"
            "{user_prompt}"
        ),
    )

    formatted_prompt = prompt_template.format(user_prompt=generate_request_schema.prompt)

    chat_openai_model = ChatOpenAI(
        api_key=openai_api_key,
        model=openai_model,
        temperature=0,
    )

    try:
        language_model_message = chat_openai_model.invoke(formatted_prompt)
        raw_output_text = str(getattr(language_model_message, "content", ""))
    except Exception as exception:  # noqa: BLE001
        raise StarletteHttpException(status_code=500, detail=standard_error_message_internal_error) from exception

    try:
        parsed_json = json.loads(raw_output_text)
    except Exception as exception:  # noqa: BLE001
        raise StarletteHttpException(
            status_code=502,
            detail=standard_error_message_invalid_artificial_intelligence_output,
        ) from exception

    if not isinstance(parsed_json, dict):
        raise StarletteHttpException(status_code=502, detail=standard_error_message_invalid_artificial_intelligence_output)

    try:
        validated_create_schema = SocialMediaPostCreateSchema.model_validate(parsed_json)
    except Exception as exception:  # noqa: BLE001
        raise StarletteHttpException(
            status_code=502,
            detail=standard_error_message_invalid_artificial_intelligence_output,
        ) from exception

    social_media_post = SocialMediaPost(**validated_create_schema.model_dump())
    database_session.add(social_media_post)
    database_session.commit()
    database_session.refresh(social_media_post)

    return SocialMediaPostSchema.model_validate(social_media_post)


# ---------------------------------------------------------------------------
# Bloque de ejecución (agents.md)
# ---------------------------------------------------------------------------


if __name__ == "__main__":
    raise SystemExit("Ejecuta la aplicación con: fastapi dev main.py")


# ---------------------------------------------------------------------------
# Ejemplos de uso (curl) (agents.md)
# ---------------------------------------------------------------------------

# Nota: Estos ejemplos asumen que el servidor está corriendo en:
# http://127.0.0.1:8000

# 1) POST /api/contents (crear)
# curl -X POST "http://127.0.0.1:8000/api/contents" \
#   -H "Content-Type: application/json" \
#   -d "{\"platform\":\"linkedin\",\"title\":\"Titulo\",\"tone\":\"profesional\",\"content\":\"Contenido\",\"hashtags\":\"#tag1 #tag2\",\"link\":\"https://example.com\"}"

# 2) GET /api/contents (listar)
# curl -X GET "http://127.0.0.1:8000/api/contents"

# 3) GET /api/contents/{id} (obtener por id)
# curl -X GET "http://127.0.0.1:8000/api/contents/1"

# 4) PUT /api/contents/{id} (actualizar parcial)
# curl -X PUT "http://127.0.0.1:8000/api/contents/1" \
#   -H "Content-Type: application/json" \
#   -d "{\"title\":\"Titulo actualizado\"}"

# 5) DELETE /api/contents/{id} (eliminar)
# curl -X DELETE "http://127.0.0.1:8000/api/contents/1" -i

# 6) POST /api/contents/generate (generación IA)
# curl -X POST "http://127.0.0.1:8000/api/contents/generate" \
#   -H "Content-Type: application/json" \
#   -d "{\"prompt\":\"Crea un post para LinkedIn anunciando un curso, tono profesional, con hashtags y link\"}"
