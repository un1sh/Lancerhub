from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.endpoints import freelancer, webhooks, kyc, users, ads, categories, cloudinary, search
from app.core.config import settings
from datetime import datetime

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
)

origins = [
    "http://localhost:5173",
    "http://localhost:5000",
    "*"
]

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,  # Allow requests from these origins
    allow_credentials=True,
    allow_methods=["*"],  # Allow all HTTP methods
    allow_headers=["*"],  # Allow all headers
)

# Include routers
app.include_router(users.router, prefix="/users", tags=["users"])
app.include_router(freelancer.router, prefix="/freelancer", tags=["freelancer"]) 
app.include_router(ads.router, prefix="/ads", tags=["ads"])
app.include_router(webhooks.router, prefix="/api", tags=["webhooks"])
app.include_router(kyc.router, prefix="/kyc", tags=["kyc"])
app.include_router(categories.router, prefix="/api", tags=["categories"])
app.include_router(cloudinary.router, prefix="/api", tags=["cloudinary"])
app.include_router(search.router, prefix="/search", tags=["search"])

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