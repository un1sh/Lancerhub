from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "LancerHub API"
    VERSION: str = "1.0.0"
    
    # Database settings
    POSTGRES_SERVER: str
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_DB: str
    POSTGRES_PORT: str
    
    # Clerk settings
    CLERK_SECRET_KEY: str | None = None
    CLERK_PUBLISHABLE_KEY: str | None = None
    
    # Add the signing secret key field
    CLERK_WEBHOOK_SECRET: str

    # Cloudinary settings
    CLOUDINARY_CLOUD_NAME: str
    CLOUDINARY_API_KEY: str
    CLOUDINARY_API_SECRET: str
    CLOUDINARY_URL: str

    # Stripe settings
    STRIPE_SECRET_KEY: str
    STRIPE_PUBLISHABLE_KEY: str | None = None
    
    class Config:
        env_file = ".env"

settings = Settings()
