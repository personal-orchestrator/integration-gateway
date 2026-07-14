from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    nats_url: str = "nats://localhost:4222"
    nats_todos_subject: str = "extractor.todos.created"
    google_token_path: str = "/var/lib/google/token.json"
    google_tasks_list_id: str = "@default"
    log_level: str = "INFO"
    
    model_config = SettingsConfigDict(env_file=".env.secrets", env_file_encoding="utf-8", extra="ignore")

settings = Settings()
