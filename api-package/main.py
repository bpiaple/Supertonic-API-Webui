"""Supertonic TTS API - Main application entry point"""

from fastapi import FastAPI
from fastapi.concurrency import asynccontextmanager
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_redoc_html
from config import (
    API_TITLE,
    API_DESCRIPTION,
    API_VERSION,
    API_HOST,
    API_PORT,
    CORS_ORIGINS,
    CORS_CREDENTIALS,
    CORS_METHODS,
    CORS_HEADERS,
    CORS_EXPOSE_HEADERS,
    CORS_MAX_AGE,
)
from services import initialize_tts_engine
from routes import router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager to initialize TTS engine"""
    try:
        initialize_tts_engine()
    except Exception as e:
        print(f"✗ Failed to initialize TTS engine: {e}")
        raise
    yield
    # Cleanup if needed
    print("Shutting down Supertonic TTS API...")


# Initialize FastAPI app
app = FastAPI(
    title=API_TITLE,
    description=API_DESCRIPTION,
    version=API_VERSION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url=None,  # Disable default ReDoc to use custom one
    openapi_url="/openapi.json",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=CORS_CREDENTIALS,
    allow_methods=CORS_METHODS,
    allow_headers=CORS_HEADERS,
    expose_headers=CORS_EXPOSE_HEADERS,
    max_age=CORS_MAX_AGE,
)

# Include routers
app.include_router(router)


@app.get("/redoc", include_in_schema=False)
async def redoc_html():
    """Custom ReDoc documentation with stable CDN version"""
    return get_redoc_html(
        openapi_url=app.openapi_url or "/openapi.json",
        title=f"{app.title} - ReDoc",
        redoc_js_url="https://cdn.jsdelivr.net/npm/redoc@latest/bundles/redoc.standalone.js",
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=API_HOST, port=API_PORT)
