"""
Настройки приложения
С поддержкой всех стадий стартапа
"""

import os
from dotenv import load_dotenv
from typing import Dict, Any
import logging

load_dotenv()


class Settings:
    """Класс настроек с поддержкой всех стадий"""
    
    APP_NAME = "Startup Engine"
    APP_VERSION = "2.0.0"  # Обновляем версию
    
    # === РЕЖИМ РАБОТЫ ===
    DEBUG = os.getenv("DEBUG_MODE", "false").lower() == "true"
    DEMO_MODE = os.getenv("DEMO_MODE", "false").lower() == "true"
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    
    # === GIGACHAT API КРЕДЕНЦИАЛЫ ===
    GIGACHAT_CLIENT_ID = os.getenv("GIGACHAT_CLIENT_ID", "")
    GIGACHAT_CLIENT_SECRET = os.getenv("GIGACHAT_CLIENT_SECRET", "")
    GIGACHAT_SCOPE = os.getenv("GIGACHAT_SCOPE", "GIGACHAT_API_PERS")
    GIGACHAT_AUTH_URL = os.getenv("GIGACHAT_AUTH_URL", "https://ngw.devices.sberbank.ru:9443/api/v2/oauth")
    GIGACHAT_BASE_URL = os.getenv("GIGACHAT_BASE_URL", "https://gigachat.devices.sberbank.ru/api/v1")
    
    # === НАСТРОЙКИ БАЗЫ ДАННЫХ ===
    DB_PATH = os.getenv("DB_PATH", "database/saas_finance.db")
    DATA_DIR = "data/storage"
    
    # === НАСТРОЙКИ STREAMLIT ===
    STREAMLIT_SERVER_PORT = int(os.getenv("STREAMLIT_SERVER_PORT", "8501"))
    STREAMLIT_SERVER_HEADLESS = os.getenv("STREAMLIT_SERVER_HEADLESS", "true").lower() == "true"
    
    # === НАСТРОЙКИ ЭКСПОРТА ===
    EXPORT_PATH = os.getenv("EXPORT_PATH", "exports/")
    MAX_EXPORT_FILES = int(os.getenv("MAX_EXPORT_FILES", "100"))
    
    # === БЕЗОПАСНОСТЬ ===
    SESSION_TIMEOUT = int(os.getenv("SESSION_TIMEOUT", "3600"))  # 1 час в секундах
    MAX_FILE_SIZE_MB = int(os.getenv("MAX_FILE_SIZE_MB", "10"))
    
    # === ПУТИ К ФАЙЛАМ ===
    REPORTS_PATH = os.getenv("REPORTS_PATH", "reports/")
    TEMPLATES_PATH = os.getenv("TEMPLATES_PATH", "templates/")
    UPLOADS_PATH = os.getenv("UPLOADS_PATH", "uploads/")
    
    # === НАСТРОЙКИ ДЛЯ РАЗНЫХ СТАДИЙ ===
    DEFAULT_STAGE = os.getenv("DEFAULT_STAGE", "pre_seed")
    
    # === ПОРОГОВЫЕ ЗНАЧЕНИЯ ПО УМОЛЧАНИЮ ===
    CRITICAL_RUNWAY_MONTHS = 6
    TARGET_CHURN_RATE = 0.05
    MAX_CAC_TO_LTV_RATIO = 0.3
    
    # === НАСТРОЙКИ УВЕДОМЛЕНИЙ ===
    ENABLE_EMAIL_NOTIFICATIONS = os.getenv("ENABLE_EMAIL_NOTIFICATIONS", "false").lower() == "true"
    NOTIFICATION_EMAIL = os.getenv("NOTIFICATION_EMAIL", "")
    
    @classmethod
    def is_gigachat_configured(cls) -> bool:
        """Проверка настроек GigaChat"""
        return bool(cls.GIGACHAT_CLIENT_ID and cls.GIGACHAT_CLIENT_SECRET)
    
    @classmethod
    def get_gigachat_config(cls) -> dict:
        """Получение конфигурации GigaChat"""
        config = {
            "client_id": "***" + cls.GIGACHAT_CLIENT_ID[-4:] if cls.GIGACHAT_CLIENT_ID else "",
            "client_secret": "***" + cls.GIGACHAT_CLIENT_SECRET[-4:] if cls.GIGACHAT_CLIENT_SECRET else "",
            "scope": cls.GIGACHAT_SCOPE,
            "auth_url": cls.GIGACHAT_AUTH_URL,
            "base_url": cls.GIGACHAT_BASE_URL,
            "configured": cls.is_gigachat_configured()
        }
        # Логируем конфигурацию (без секретов)
        logger = logging.getLogger(__name__)
        logger.info(f"GigaChat конфигурация: {config}")
        return config
    
    @classmethod
    def get_stage_thresholds(cls, stage: str) -> Dict[str, Any]:
        """Получение пороговых значений для конкретной стадии"""
        from .constants import STAGE_THRESHOLDS
        return STAGE_THRESHOLDS.get(stage, STAGE_THRESHOLDS["pre_seed"])
    
    @classmethod
    def get_recommended_metrics(cls, stage: str) -> list:
        """Получение рекомендуемых метрик для стадии"""
        from .constants import RECOMMENDED_METRICS
        return RECOMMENDED_METRICS.get(stage, RECOMMENDED_METRICS["pre_seed"])
    
    @classmethod
    def to_dict(cls) -> dict:
        """Конвертация настроек в словарь"""
        return {
            "app_name": cls.APP_NAME,
            "version": cls.APP_VERSION,
            "debug": cls.DEBUG,
            "demo_mode": cls.DEMO_MODE,
            "log_level": cls.LOG_LEVEL,
            "default_stage": cls.DEFAULT_STAGE,
            "gigachat_configured": cls.is_gigachat_configured()
        }