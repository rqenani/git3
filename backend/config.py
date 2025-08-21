from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    APP_NAME: str = "RememberX"
    SECRET_KEY: str = "change_me"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 30
    BACKEND_CORS_ORIGINS: str = "*"
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    OAUTH_REDIRECT_URI: str = "http://localhost:8000/auth/google/callback"
    FRONTEND_URL: str = "http://localhost:8000"
    DATABASE_URL: str = "sqlite:///./rememberx.db"

    class Config:
        env_file = ".env"

settings = Settings()
