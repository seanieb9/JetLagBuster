from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import engine, Base
from .routers import flights_router, trips_router

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="JetLagBuster API",
    description="API for jet lag mitigation scheduling",
    version="1.0.0",
)

# Configure CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers with /api prefix to match Vercel deployment
app.include_router(flights_router, prefix="/api")
app.include_router(trips_router, prefix="/api")


@app.get("/")
async def root():
    return {
        "message": "Welcome to JetLagBuster API",
        "docs": "/docs",
        "version": "1.0.0",
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy"}
