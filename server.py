from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.endpoints import webhooks, kyc, users, ads, freelancerprofiles
from app.core.config import settings
from datetime import datetime

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(users.router, prefix="/users", tags=["users"])
app.include_router(freelancerprofiles.router, prefix="/freelancerprofiles", tags=["freelancerprofiles"]) 
app.include_router(ads.router, prefix="/ads", tags=["ads"])
app.include_router(webhooks.router, prefix="/api", tags=["webhooks"])
app.include_router(kyc.router, prefix="/kyc", tags=["kyc"])


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION
    }

@app.get("/")
def root():
    return {"message": "Hello World"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="0.0.0.0", port=8000, reload=True)