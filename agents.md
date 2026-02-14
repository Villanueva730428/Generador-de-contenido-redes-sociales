# agents.md — Guía profesional y estricta para GitHub Copilot (VS Code + Windows)

## Actividad individual 3 — API REST para generación de contenidos con IA
### FastAPI + SQLite + SQLModel + Pydantic + LangChain

**Archivo de entrega final:** `m4_actividad_Guillermo_Ramirez.py`  
(**UN SOLO archivo `.py` con TODO el backend**)

---

## 0) Contexto general del proyecto
Este proyecto implementa una **API REST** para la **generación y gestión de contenidos para redes sociales usando IA**.

### Objetivo principal de aprendizaje
Practicar **salidas JSON estructuradas** con **LLMs usando LangChain** y **almacenar esos resultados en una base de datos relacional SQLite**.

### Restricciones explícitas
- **NO** existe frontend.
- **NO** HTML, **NO** Jinja, **NO** templates.
- El acceso y prueba del API se realiza **exclusivamente mediante Swagger OpenAPI** (`/docs`) integrado en FastAPI.
- Framework: **FastAPI**.
- Base de datos: **SQLite**.
- Persistencia: **SQLModel** (NO usar SQLAlchemy directamente).
- Validación: **Pydantic** (a través de SQLModel).
- Generación IA: **LangChain**.
- **NO usar variables de entorno**.
- Secretos en archivo separado **excluido de Git**.
- Cumplimiento **100% de la rúbrica académica**.

---

## 1) Reglas personales del autor (OBLIGATORIAS)
Copilot debe respetar SIEMPRE:

1. **Desarrollo incremental por fases**.
2. Al finalizar **cada fase**, Copilot debe:
   - Detenerse
   - Explicar brevemente qué se implementó
   - Indicar cómo se probó
   - Pedir confirmación explícita para continuar
3. Usar **snake_case** en TODAS las variables, funciones y nombres internos.
4. **Sin abreviaturas**: nombres largos y explícitos.
5. **Documentación excelente**:
   - Comentarios claros
   - Docstrings donde aplique
   - Priorizar claridad sobre “código elegante”
6. **Errores controlados y consistentes**.
7. **Nada de arquitectura innecesaria**: claridad > complejidad.

---

## 2) Rúbrica (cumplimiento obligatorio)

### Modelos y base de datos
- Modelo **SQLModel** `SocialMediaPost`
- Schemas:
  - `SocialMediaPostSchema`
  - `SocialMediaPostsSchema`
- Base de datos relacional SQLite

### Endpoints CRUD
- `GET /api/contents`
- `GET /api/contents/{id}`
- `POST /api/contents`
- `PUT /api/contents/{id}`
- `DELETE /api/contents/{id}`

### Endpoint IA
- `POST /api/contents/generate`
- Uso de IA con **salidas JSON estructuradas**
- Persistencia en base de datos

---

## 3) Arquitectura del proyecto

### 3.1 Archivos permitidos
**Entrega evaluable (obligatorio):**
- `m4_actividad_Guillermo_Ramirez.py`  
  → contiene FastAPI, SQLModel, schemas, endpoints y lógica IA

**Archivos auxiliares permitidos (NO evaluables):**
- `.gitignore`
- `secrets.json`
- `database.sqlite3`
- `pyproject.toml` (gestionado por uv)

> Regla clave: **todo el backend vive en UN SOLO archivo `.py`**.

---

## 4) Estructura interna obligatoria del archivo `.py`
Copilot debe respetar este orden:

1. Comentarios iniciales del proyecto
2. Imports
3. Configuración general
4. Carga de secretos
5. Configuración de base de datos (SQLite + SQLModel)
6. Modelos SQLModel
7. Schemas Pydantic
8. Utilidades y helpers
9. Inicialización FastAPI
10. Endpoints CRUD
11. Endpoint `/api/contents/generate`
12. Bloque de ejecución para FastAPI
13. Ejemplos de uso (curl) en comentarios

---

## 5) Manejo de secretos (SIN variables de entorno)

### 5.1 Archivo de secretos
Los secretos **NO deben estar en el código**.

Crear un archivo:
- `secrets.json`
- **Debe estar excluido de Git**

Ejemplo:
```json
{
  "openai_api_key": "PEGA_AQUI_TU_API_KEY",
  "openai_model": "gpt-4.1-mini"
}
Copilot debe:

-Leer este archivo al iniciar la aplicación
-Lanzar un error claro si no existe o está incompleto

## 6) Exclusión en Git
Copilot debe indicar crear .gitignore con al menos:

-secrets.json
-database.sqlite3
__pycache__/
.venv/

## 7) Base de datos SQLite (SQLModel)
Archivo local: database.sqlite3

URL:

sqlite:///database.sqlite3
Reglas:

-Usar SQLModel para modelos y sesiones
-Crear tablas automáticamente al iniciar:
-SQLModel.metadata.create_all(engine)

## 8) Modelo SQLModel — SocialMediaPost
Campos obligatorios:

-id (int, PK)
-platform (str)
-title (str)
-tone (str)
-content (str)
-hashtags (str, opcional)
-link (str, opcional)
-created_at (datetime)

Validaciones mínimas:

-Campos obligatorios no vacíos
-Longitud mínima razonable para content

## 9) Schemas Pydantic (OBLIGATORIOS)
Copilot debe crear:

### 9.1 SocialMediaPostSchema
-Representa un post completo
-Incluye id y created_at

### 9.2 SocialMediaPostsSchema
items: list[SocialMediaPostSchema]

### 9.3 Schemas de entrada

-SocialMediaPostCreateSchema
-SocialMediaPostUpdateSchema
-GenerateRequestSchema:
{ "prompt": "..." }

## 10) Endpoints REST (RUTAS EXACTAS)
CRUD
-GET /api/contents
-GET /api/contents/{id}
-POST /api/contents
-PUT /api/contents/{id}
-DELETE /api/contents/{id}
IA
-POST /api/contents/generate

##11) Generación IA con LangChain (NÚCLEO DEL PROYECTO)
Requisito clave
--La IA debe devolver EXCLUSIVAMENTE JSON estructurado.

Formato esperado:

{
  "platform": "linkedin",
  "title": "Título",
  "tone": "profesional",
  "content": "Contenido completo...",
  "hashtags": "#tag1 #tag2",
  "link": "https://example.com"
}
Reglas:

-Forzar respuesta solo JSON
-Parsear salida
-Validar con Pydantic
-Persistir en SQLite

Errores:

-400 → prompt inválido
-502 → salida IA inválida
-500 → error interno

12) Manejo de errores
Formato estándar:

{ "error": "mensaje" }
Códigos:

-200, 201, 204
-400, 404
-502, 500

## 13) Gestión de dependencias y ejecución (uv + FastAPI)
Instalación de dependencias
-Usar uv como gestor:

--uv add fastapi sqlmodel langchain
--Ejecución de la aplicación
--NO usar uvicorn directamente.

Ejecutar siempre con:

-fastapi dev m4_actividad_Guillermo_Ramirez.py
Abrir Swagger:

http://127.0.0.1:8000/docs

## 14) Desarrollo por fases (Copilot DEBE obedecer)

## FASE 1 — FastAPI + Swagger
-Crear app
-Verificar /docs
-DETENERSE y pedir confirmación

## FASE 2 — SQLite + SQLModel
-Engine, modelos, tablas
-DETENERSE y pedir confirmación

## FASE 3 — Modelos + Schemas
-SQLModel + Pydantic
-DETENERSE y pedir confirmación

## FASE 4 — CRUD
-Endpoints CRUD
-DETENERSE y pedir confirmación

## FASE 5 — IA Generate
-LangChain
-JSON estructurado
-Persistencia
-DETENERSE y pedir confirmación

## FASE 6 — Pulido final
-Comentarios
-Ejemplos curl
-Checklist final

## 15) Checklist final (ANTES DE ENTREGAR)
-FastAPI funcional
-Swagger /docs operativo
-SQLite creado
-SQLModel correcto
-Schemas obligatorios

CRUD completo

-/api/contents/generate funcional
-JSON estructurado validado
-Sin frontend
-Sin variables de entorno
-Secretos fuera de Git
-UN SOLO archivo .py

## Nota final
-Este agents.md es un contrato de trabajo para Copilot.
-Debe priorizar claridad, robustez y cumplimiento estricto de la rúbrica académica.