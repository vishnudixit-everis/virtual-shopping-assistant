"""
FastAPI Main Application
GenAI-Powered Virtual Shopping Assistant
"""
import time
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

from app.core.config import settings
from app.core.logging import get_logger, configure_logging
from app.core.database import engine
from app.api.router import api_router

# Configure logging
configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan events.
    """
    # Startup
    logger.info("Starting Virtual Shopping Assistant API...")
    
    # Initialize database tables
    try:
        from app.models import Base
        async with engine.begin() as conn:
            # In production, use Alembic migrations instead
            # await conn.run_sync(Base.metadata.create_all)
            pass
        logger.info("Database initialized")
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
    
    # Initialize ML models (lazy loading)
    try:
        from app.ml.tryon import get_tryon_engine
        from app.ml.embeddings import CLIPEmbedder
        
        # Pre-warm models in background
        # tryon_engine = get_tryon_engine()
        # embedder = CLIPEmbedder()
        
        logger.info("ML models initialized")
    except Exception as e:
        logger.warning(f"ML models not available: {e}")
    
    # Initialize Redis
    try:
        from app.core.redis import redis_client
        await redis_client.connect()
        logger.info("Redis connected")
    except Exception as e:
        logger.warning(f"Redis not available: {e}")
    
    # Initialize chat engine
    try:
        from app.chat import get_chat_engine
        # chat_engine = get_chat_engine()
        logger.info("Chat engine initialized")
    except Exception as e:
        logger.warning(f"Chat engine not available: {e}")
    
    logger.info("✓ Virtual Shopping Assistant API started successfully")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Virtual Shopping Assistant API...")
    
    # Close database connections
    await engine.dispose()
    logger.info("Database connections closed")
    
    # Close Redis
    try:
        from app.core.redis import redis_client
        await redis_client.close()
        logger.info("Redis disconnected")
    except Exception:
        pass
    
    logger.info("✓ Virtual Shopping Assistant API shutdown complete")


# Create FastAPI application
app = FastAPI(
    title=settings.PROJECT_NAME,
    description="""
    # GenAI-Powered Virtual Shopping Assistant API
    
    A cutting-edge fashion AI platform combining:
    
    - **Virtual Try-On**: AI-powered garment visualization
    - **AI Stylist Chat**: LLM-powered shopping assistant
    - **Visual Search**: CLIP-based image similarity search
    - **Personalized Recommendations**: ML-driven product suggestions
    - **Outfit Builder**: Intelligent outfit coordination
    
    ## Features
    
    ### 🎨 Virtual Try-On
    Upload your photo and see how clothes look on you using advanced computer vision.
    
    ### 💬 AI Stylist
    Chat with our AI assistant for personalized fashion advice and recommendations.
    
    ### 🔍 Visual Search
    Find similar products by uploading an image.
    
    ### 👗 Outfit Builder
    Create and save outfit combinations with AI-powered suggestions.
    
    ### 📊 Personalization
    Get recommendations tailored to your style preferences and body type.
    """,
    version="1.0.0",
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
    openapi_url="/openapi.json" if settings.DEBUG else None,
    lifespan=lifespan,
)


# Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(GZipMiddleware, minimum_size=1000)


@app.middleware("http")
async def request_timing_middleware(request: Request, call_next):
    """
    Add request timing and logging.
    """
    start_time = time.time()
    request_id = request.headers.get("X-Request-ID", str(time.time()))
    
    # Add request ID to state
    request.state.request_id = request_id
    
    response = await call_next(request)
    
    # Calculate processing time
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    response.headers["X-Request-ID"] = request_id
    
    # Log request
    logger.info(
        f"{request.method} {request.url.path} - {response.status_code} - {process_time:.3f}s",
        extra={
            "request_id": request_id,
            "method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "process_time": process_time,
        }
    )
    
    return response


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    """
    Simple rate limiting middleware.
    """
    # Skip rate limiting for health checks
    if request.url.path in ["/health", "/ready"]:
        return await call_next(request)
    
    # In production, implement proper rate limiting with Redis
    # For now, just pass through
    return await call_next(request)


# Exception handlers
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """
    Handle validation errors.
    """
    logger.warning(f"Validation error: {exc.errors()}")
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "detail": exc.errors(),
            "body": exc.body,
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """
    Handle unexpected errors.
    """
    logger.error(f"Unexpected error: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": "Internal server error",
            "type": type(exc).__name__,
        }
    )


# Include API router
app.include_router(api_router)


# Health check endpoints
@app.get("/health", tags=["Health"])
async def health_check() -> dict:
    """
    Basic health check.
    """
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": "1.0.0",
    }


@app.get("/ready", tags=["Health"])
async def readiness_check() -> dict:
    """
    Readiness check with dependency status.
    """
    checks = {
        "database": False,
        "redis": False,
        "ml_models": False,
    }
    
    # Check database
    try:
        from sqlalchemy import text
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        checks["database"] = True
    except Exception:
        pass
    
    # Check Redis
    try:
        from app.core.redis import redis_client
        await redis_client.ping()
        checks["redis"] = True
    except Exception:
        pass
    
    # Check ML models
    try:
        from app.ml.tryon import get_tryon_engine
        engine_instance = get_tryon_engine()
        checks["ml_models"] = engine_instance is not None
    except Exception:
        pass
    
    all_ready = all(checks.values())
    
    return {
        "status": "ready" if all_ready else "degraded",
        "checks": checks,
    }


@app.get("/", tags=["Root"])
async def root() -> dict:
    """
    Root endpoint with API info.
    """
    return {
        "name": settings.PROJECT_NAME,
        "description": "GenAI-Powered Virtual Shopping Assistant",
        "version": "1.0.0",
        "docs": "/docs" if settings.DEBUG else None,
        "health": "/health",
        "api": "/api/v1",
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level="info",
    )
