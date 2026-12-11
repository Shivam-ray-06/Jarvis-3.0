from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

class Settings(BaseSettings):
    """Configuration settings for Jarvis 3.0 AI OS."""
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")
    
    # General
    APP_NAME: str = "Jarvis 3.0"
    USER_NAME: str = "Kriss"
    DEBUG: bool = False
    STREAM_OUTPUT: bool = True
    
    # LLM Settings
    # Provider: 'gemini', 'ollama', or 'openai' (also covers Groq, OpenRouter, vLLM, DeepSeek)
    LLM_PROVIDER: str = "gemini"
    PRIMARY_MODEL: str = "gemini-3.8-flash"
    FAST_MODEL: str = "gemini-3.8-flash"
    VISION_MODEL: str = "gemini-3.8-flash"
    
    # Gemini settings
    GEMINI_API_KEY: Optional[str] = None
    GOOGLE_API_KEY: Optional[str] = None
    
    # Ollama settings
    OLLAMA_HOST: str = "http://localhost:11434"
    
    # Cloud API settings (OpenAI / Groq / OpenRouter / DeepSeek)
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_BASE_URL: Optional[str] = None
    
    # Voice Settings
    TTS_ENABLED: bool = True
    TTS_ENGINE: str = "macos_say" # 'macos_say', 'openai', or 'none'
    TTS_VOICE: str = "Samantha" # e.g. Samantha, Daniel, Alex
    TTS_RATE: int = 190
    
    STT_ENGINE: str = "whisper_local" # 'whisper_local', 'whisper_api'
    WHISPER_MODEL: str = "base"
    
    # Memory Settings
    MEMORY_DIR: str = "./jarvis_memory"
    MAX_CONVERSATION_TURNS: int = 15

    # Docker Sandbox Settings
    DOCKER_SANDBOX_ENABLED: bool = True
    DOCKER_IMAGE: str = "python:3.11-slim"
    DOCKER_TIMEOUT: int = 30
    DOCKER_MEMORY_LIMIT: str = "512m"

    # Computer Use / Screen Grounding
    RETINA_SCALE: float = 2.0
    VISION_GROUNDING_MODEL: str = "llava"

    # Voice / Hands-Free Settings
    WAKE_WORD: str = "jarvis"
    VAD_ENABLED: bool = True
    VAD_ENERGY_THRESHOLD: float = 0.02
    AUTO_BARGE_IN: bool = True

    # Proactive Daemon Settings
    PROACTIVE_DAEMON_ENABLED: bool = True
    BRIEFING_TIME: str = "08:00"
    SENTINEL_CHECK_INTERVAL_SECONDS: int = 60
    BATTERY_ALERT_THRESHOLD: int = 20
    CPU_ALERT_THRESHOLD: int = 85

# Global settings singleton
settings = Settings()
