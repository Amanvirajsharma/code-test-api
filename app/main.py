"""FastAPI main application."""

import os
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager

from .routers import tests_router
from .compiler import compiler
from .schemas import HealthResponse, CompilerInfoResponse


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    # Startup
    print("🚀 Starting Code Test API...")
    print(f"📦 Compiler Info: {compiler.get_info()}")
    yield
    # Shutdown
    print("👋 Shutting down...")
    compiler.cleanup()


# Create FastAPI app
app = FastAPI(
    title="Code Test API",
    description="""
## Code Testing API for Code Editors

This API allows you to:
- ✅ Execute Python, C++, and C code
- ✅ Run test cases against code
- ✅ Validate code syntax
- ✅ Get execution results with timing

### Supported Languages
- **Python** - Version 3.x
- **C++** - C++17 standard (requires g++)
- **C** - C11 standard (requires gcc)
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Include routers
app.include_router(tests_router)


# Root endpoint
@app.get("/", tags=["Info"])
async def root():
    """API information."""
    return {
        "name": "Code Test API",
        "version": "1.0.0",
        "description": "API for testing Python and C++ code",
        "docs": "/docs",
        "redoc": "/redoc",
        "endpoints": {
            "health": "/api/health",
            "run_tests": "POST /api/run",
            "run_single": "POST /api/run/single",
            "execute": "POST /api/execute",
            "validate": "POST /api/validate",
            "languages": "GET /api/languages"
        }
    }


@app.get("/api/health", response_model=HealthResponse, tags=["Info"])
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "version": "1.0.0",
        "compiler": compiler.get_info()
    }


@app.get("/api/compiler-info", response_model=CompilerInfoResponse, tags=["Info"])
async def compiler_info():
    """Get compiler information."""
    return compiler.get_info()


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Handle all unhandled exceptions."""
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": str(exc)
        }
    )


# For running directly
if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run("app.main:app", host="0.0.0.0", port=port, reload=True)