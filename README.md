# Generador de contenido para redes sociales — API REST (FastAPI + SQLite + SQLModel + LangChain)

Este proyecto implementa una **API REST** para **crear, listar, actualizar, eliminar y generar** contenidos para redes sociales.

- **Interfaz de prueba:** Swagger/OpenAPI en `http://127.0.0.1:8000/docs`
- **Persistencia:** SQLite local (`database.sqlite3`) usando **SQLModel**
- **IA:** endpoint de generación con **LangChain + OpenAI** forzando **salida JSON estructurada**

> Nota importante (seguridad): la API key **NO** está en el código. Se lee desde `secrets.json` y ese archivo debe estar excluido de Git.

---

## Arquitectura

El backend vive en **un solo archivo**: `main.py`.

**Capas lógicas dentro de `main.py`:**

1. **Configuración general**
   - `database_url` (SQLite local)
   - `secrets_file_path` (carga de secretos desde `secrets.json`)
2. **Persistencia (SQLModel)**
   - `engine = create_engine(database_url)`
   - `create_database_tables()` crea tablas al iniciar
   - `get_database_session()` gestiona la sesión por request
3. **Modelo relacional**
   - `SocialMediaPost` (tabla principal)
4. **Schemas (Pydantic)**
   - Entrada: `SocialMediaPostCreateSchema`, `SocialMediaPostUpdateSchema`, `GenerateRequestSchema`
   - Salida: `SocialMediaPostSchema`, `SocialMediaPostsSchema`
5. **API (FastAPI)**
   - CRUD: `/api/contents` y `/api/contents/{id}`
   - IA: `/api/contents/generate`
6. **Manejo de errores**
   - Respuestas consistentes en formato JSON: `{ "error": "mensaje" }`

---

## Tecnologías usadas

- **FastAPI**: framework de API REST + Swagger
- **SQLite**: base de datos local (archivo `database.sqlite3`)
- **SQLModel**: ORM sobre SQLite (sin usar SQLAlchemy “directo” en la app)
- **Pydantic**: validación de datos (schemas de entrada/salida)
- **LangChain** (`langchain`, `langchain-openai`) + **OpenAI**: generación IA con salida JSON estricta
- **uv**: gestor de dependencias
- **FastAPI CLI**: ejecución con `fastapi dev main.py` (sin usar `uvicorn` directamente)

---

## Fases de construcción (resumen)

Este proyecto se construyó incrementalmente por fases:

1. **FASE 1 — FastAPI + Swagger**: servidor operativo + `/docs`.
2. **FASE 2 — SQLite + SQLModel**: engine, sesión, creación automática de tablas.
3. **FASE 3 — Modelos + Schemas Pydantic**: schemas obligatorios y validaciones mínimas.
4. **FASE 4 — CRUD**: endpoints exactos para crear/listar/consultar/actualizar/eliminar.
5. **FASE 5 — IA generate**: `/api/contents/generate` con OpenAI + JSON estructurado + persistencia.
6. **FASE 6 — Pulido final**: documentación, consistencia de errores y ejemplos de prueba.

Imágenes de referencia:

- Endpoints solicitados: ![Endpoints solicitados](images/Endpoints_Solicitados.jpg)
- Persistencia (SQLite): ![Proyecto y BD SQLite](images/Proyecto_y_BD_SQLITE.jpg)
- Ejemplo (GET contents): ![Endpoint GET contents](images/Endpoint_get_contents.jpg)
- IA (generate) 1: ![Endpoint IA generate 1](images/Endpoint_IA_Generate_1.jpg)
- IA (generate) 2: ![Endpoint IA generate 2](images/Endpoint_IA_Generate_2.jpg)

---

## Instalación de dependencias

Con `uv`:

```powershell
uv add "fastapi[standard]" sqlmodel langchain langchain-openai
```

---

## Configuración de OpenAI (sin variables de entorno)

Crear `secrets.json` en la raíz del proyecto con este formato:

```json
{
  "openai_api_key": "PEGA_AQUI_TU_API_KEY",
  "openai_model": "gpt-4.1-mini"
}
```

**Reglas:**

- No imprimir la API key en logs.
- `secrets.json` debe estar en `.gitignore`.

---

## Ejecutar la aplicación

```powershell
fastapi dev main.py
```

Luego abre Swagger:

- `http://127.0.0.1:8000/docs`

---

## Persistencia (SQLite + SQLModel)

La base de datos es un archivo local:

- `database.sqlite3`

La aplicación crea las tablas automáticamente al iniciar:

```python
def create_database_tables() -> None:
	SQLModel.metadata.create_all(engine)
```

La sesión se gestiona por request (abre/cierra correctamente):

```python
def get_database_session() -> Session:
	with Session(engine) as session:
		yield session
```

---

## Endpoints

**Formato estándar de errores**

Todas las respuestas de error usan:

```json
{ "error": "mensaje" }
```

### 1) `GET /api/contents` — Listar

**Qué hace:** devuelve todos los contenidos persistidos.

Fragmento (idea):

```python
@app.get("/api/contents", response_model=SocialMediaPostsSchema)
def list_social_media_posts(...):
	statement = select(SocialMediaPost).order_by(SocialMediaPost.id)
	items = list(database_session.exec(statement).all())
	return SocialMediaPostsSchema(items=[SocialMediaPostSchema.model_validate(item) for item in items])
```

### 2) `GET /api/contents/{id}` — Consultar por id

**Qué hace:** devuelve el contenido por id o 404 si no existe.

```python
@app.get("/api/contents/{id}", response_model=SocialMediaPostSchema)
def get_social_media_post_by_id(id: int, ...):
	social_media_post = get_social_media_post_or_404(database_session, id)
	return SocialMediaPostSchema.model_validate(social_media_post)
```

### 3) `POST /api/contents` — Crear

**Qué hace:** crea un registro en SQLite con validación Pydantic.

```python
@app.post("/api/contents", response_model=SocialMediaPostSchema, status_code=201)
def create_social_media_post(create_schema: SocialMediaPostCreateSchema, ...):
	social_media_post = SocialMediaPost(**create_schema.model_dump())
	database_session.add(social_media_post)
	database_session.commit()
	database_session.refresh(social_media_post)
	return SocialMediaPostSchema.model_validate(social_media_post)
```

### 4) `PUT /api/contents/{id}` — Actualizar (parcial)

**Qué hace:** actualiza campos enviados (opcionales) o devuelve 400 si no se envió nada.

```python
@app.put("/api/contents/{id}", response_model=SocialMediaPostSchema)
def update_social_media_post(id: int, update_schema: SocialMediaPostUpdateSchema, ...):
	update_data = update_schema.model_dump(exclude_unset=True)
	if not update_data:
		raise StarletteHttpException(status_code=400, detail="datos inválidos")
```

### 5) `DELETE /api/contents/{id}` — Eliminar

**Qué hace:** elimina un registro y devuelve **204 sin body**.

```python
@app.delete("/api/contents/{id}", status_code=204)
def delete_social_media_post(id: int, ...):
	social_media_post = get_social_media_post_or_404(database_session, id)
	database_session.delete(social_media_post)
	database_session.commit()
	return Response(status_code=204)
```

---

## Endpoint de IA (destacado)

### 6) `POST /api/contents/generate` — Generar con OpenAI (LangChain)

**Qué hace (flujo):**

1. Valida `prompt` (Pydantic)
2. Construye un prompt que exige **JSON exclusivamente** con campos exactos
3. Llama a OpenAI vía `ChatOpenAI`
4. Parsea JSON (`json.loads`)
5. Valida estructura con `SocialMediaPostCreateSchema`
6. Persiste en SQLite
7. Devuelve **201** con el registro creado

Fragmento (idea):

```python
@app.post("/api/contents/generate", response_model=SocialMediaPostSchema, status_code=201)
def generate_social_media_post(generate_request_schema: GenerateRequestSchema, ...):
	language_model_message = chat_openai_model.invoke(formatted_prompt)
	parsed_json = json.loads(str(language_model_message.content))
	validated_create_schema = SocialMediaPostCreateSchema.model_validate(parsed_json)
	social_media_post = SocialMediaPost(**validated_create_schema.model_dump())
```

Imágenes relacionadas:

- ![IA generate 1](images/Endpoint_IA_Generate_1.jpg)
- ![IA generate 2](images/Endpoint_IA_Generate_2.jpg)

---

## Cómo probar (Swagger)

1. Ejecuta: `fastapi dev main.py`
2. Abre: `http://127.0.0.1:8000/docs`
3. Orden recomendado:
   - `POST /api/contents` → crea un registro
   - `GET /api/contents` → verifica listado
   - `GET /api/contents/{id}` → consulta por id
   - `PUT /api/contents/{id}` → actualiza un campo
   - `DELETE /api/contents/{id}` → elimina (204)
   - `POST /api/contents/generate` → genera y persiste por IA

---

## Checklist (rúbrica 20/40/40)

- **20% Modelos y Base de Datos**: SQLite + SQLModel + creación de tablas + modelo `SocialMediaPost`.
- **40% CRUD**: endpoints exactos `/api/contents` y `/api/contents/{id}` funcionando en Swagger.
- **40% IA**: `/api/contents/generate` usando LangChain + OpenAI, salida JSON validada y persistida.
