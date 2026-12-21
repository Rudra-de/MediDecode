from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    openai_api_key: str = ""
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.1-flash-lite"
    openai_model: str = "gpt-4o-mini"
    mongodb_url: str = "mongodb://localhost:27017"
    database_name: str = "ai_lab_report_db"
    jwt_secret_key: str = ""
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    frontend_url: str = "http://localhost:5173"
    backend_url: str = "http://localhost:8000"
    max_upload_mb: int = 10
    captcha_secret: str = ""


settings = Settings()
