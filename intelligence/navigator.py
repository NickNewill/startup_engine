"""
AI-навигатор на базе GigaChat
С поддержкой Client Secret авторизации, SSL сертификатов и развернутыми промтами
"""

import requests
import json
import logging
import base64
import urllib3
import uuid
import os
import re
import time
import ssl
from typing import Dict, List, Optional, Any, Union
from datetime import datetime, timedelta
from dataclasses import dataclass, field, asdict
from enum import Enum
from copy import deepcopy
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from config.settings import Settings

# ИМПОРТ НОВОГО ПАРСЕРА
try:
    from utils.gigachat_json_parser import parse_gigachat_json, DEFAULT_GIGACHAT_SCHEMA
    PARSER_AVAILABLE = True
except ImportError:
    PARSER_AVAILABLE = False
    # Заглушка для случаев, когда парсер еще не создан
    DEFAULT_GIGACHAT_SCHEMA = {
        "executive_summary": "",
        "key_findings": [],
        "recommendations": [],
        "financial_insights": {},
        "risk_assessment": [],
        "action_plan": []
    }
    
    def parse_gigachat_json(raw_text, limit=2000):
        """Заглушка для парсера"""
        return {
            "status": "fallback",
            "error": "Parser not available",
            "raw_text": raw_text[:limit] if raw_text else "",
            **deepcopy(DEFAULT_GIGACHAT_SCHEMA)
        }

# Отключаем warnings для тестового контура
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class Priority(str, Enum):
    """Приоритет рекомендации"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class AnalysisType(str, Enum):
    """Типы AI анализа"""
    FULL_BUSINESS_ANALYSIS = "full_business_analysis"
    FINANCIAL_HEALTH = "financial_health"
    GROWTH_RECOMMENDATIONS = "growth_recommendations"
    RISK_ANALYSIS = "risk_analysis"
    COMPETITIVE_ANALYSIS = "competitive_analysis"
    FORECAST_12M = "forecast_12m"
    PLAN_FACT_ANALYSIS = "plan_fact_analysis"
    CUSTOM_QUERY = "custom_query"


@dataclass
class Recommendation:
    """Структура рекомендации"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    company_id: str = ""
    title: str = ""
    description: str = ""
    priority: Priority = Priority.MEDIUM
    category: str = "general"
    advice_category: str = "recommendation"
    stage: str = "pre_seed"
    metrics_context: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)
    applied: bool = False
    applied_at: Optional[datetime] = None
    
    def to_dict(self) -> Dict:
        """Конвертация в словарь для JSON"""
        data = asdict(self)
        data['created_at'] = self.created_at.isoformat()
        if self.applied_at:
            data['applied_at'] = self.applied_at.isoformat()
        data['priority'] = self.priority.value
        return data
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'Recommendation':
        """Создание из словаря"""
        if 'created_at' in data and isinstance(data['created_at'], str):
            data['created_at'] = datetime.fromisoformat(data['created_at'])
        if 'applied_at' in data and data['applied_at'] and isinstance(data['applied_at'], str):
            data['applied_at'] = datetime.fromisoformat(data['applied_at'])
        if 'priority' in data and isinstance(data['priority'], str):
            data['priority'] = Priority(data['priority'])
        return cls(**data)


@dataclass
class GigaChatToken:
    """Токен GigaChat API"""
    access_token: str
    expires_at: datetime
    token_type: str = "Bearer"


# ВНИМАНИЕ: Эти функции больше НЕ НУЖНЫ, так как они вынесены в отдельный модуль
# Но для обратной совместимости оставляем их, но с пометкой deprecated

def _truncate_text(text: str, limit: int = 2000) -> str:
    """Обрезание текста до лимита (DEPRECATED)"""
    if text is None:
        return ""
    return text[:limit]


def _strip_markdown_fence(text: str) -> str:
    """Удаление markdown-обрамления с JSON (DEPRECATED)"""
    if not text:
        return text
    match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text.strip(), re.IGNORECASE)
    if match:
        return match.group(1).strip()
    return text


def _extract_balanced_json(text: str) -> Optional[str]:
    """Извлечение сбалансированного JSON из текста (DEPRECATED)"""
    if not text:
        return None
    in_string = False
    string_char = ""
    escape = False
    start_index = None
    stack: List[str] = []
    for idx, char in enumerate(text):
        if escape:
            escape = False
            continue
        if char == "\\":
            escape = True
            continue
        if in_string:
            if char == string_char:
                in_string = False
            continue
        if char in ("'", '"'):
            in_string = True
            string_char = char
            continue
        if char in ("{", "["):
            if start_index is None:
                start_index = idx
            stack.append(char)
            continue
        if char in ("}", "]") and stack:
            opener = stack[-1]
            if (opener == "{" and char == "}") or (opener == "[" and char == "]"):
                stack.pop()
                if not stack and start_index is not None:
                    return text[start_index:idx + 1]
    return None


def _replace_tokens_outside_strings(text: str, replacements: Dict[str, str]) -> str:
    """Замена токенов вне строковых литералов (DEPRECATED)"""
    if not text:
        return text
    output: List[str] = []
    in_string = False
    string_char = ""
    escape = False
    idx = 0
    length = len(text)
    while idx < length:
        char = text[idx]
        if escape:
            output.append(char)
            escape = False
            idx += 1
            continue
        if char == "\\":
            output.append(char)
            escape = True
            idx += 1
            continue
        if in_string:
            output.append(char)
            if char == string_char:
                in_string = False
            idx += 1
            continue
        if char in ("'", '"'):
            in_string = True
            string_char = char
            output.append(char)
            idx += 1
            continue
        if char.isalpha():
            start = idx
            while idx < length and (text[idx].isalnum() or text[idx] == "_"):
                idx += 1
            token = text[start:idx]
            output.append(replacements.get(token, token))
            continue
        output.append(char)
        idx += 1
    return "".join(output)


def _replace_single_quoted_strings(text: str) -> str:
    """Замена одинарных кавычек на двойные в строковых литералах (DEPRECATED)"""
    if not text:
        return text
    pattern = re.compile(r"'([^'\\]*(?:\\.[^'\\]*)*)'")

    def _replace(match: re.Match) -> str:
        content = match.group(1).replace('"', '\\"')
        return f"\"{content}\""

    return pattern.sub(_replace, text)


def _repair_json_text(text: str) -> str:
    """Восстановление поврежденного JSON (DEPRECATED)"""
    if not text:
        return text
    repaired = text.strip()
    repaired = _replace_tokens_outside_strings(repaired, {
        "True": "true",
        "False": "false",
        "None": "null"
    })
    repaired = _replace_single_quoted_strings(repaired)
    repaired = re.sub(r",\s*([}\]])", r"\1", repaired)
    return repaired


def _coerce_list(value: Any) -> List[Any]:
    """Приведение к списку (DEPRECATED)"""
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        return [value]
    return [value]


def _normalize_recommendations_payload(value: Any) -> List[Dict[str, Any]]:
    """Нормализация рекомендаций (DEPRECATED)"""
    recommendations = []
    for item in _coerce_list(value):
        if isinstance(item, dict):
            rec = dict(item)
            if "recommendation" not in rec:
                if "title" in rec:
                    rec["recommendation"] = rec["title"]
                elif "description" in rec:
                    rec["recommendation"] = rec["description"]
                else:
                    rec["recommendation"] = str(item)
            rec.setdefault("priority", "medium")
            rec.setdefault("category", "General")
            recommendations.append(rec)
        else:
            recommendations.append({
                "priority": "medium",
                "recommendation": str(item),
                "category": "General"
            })
    return recommendations


def _normalize_key_findings(value: Any) -> List[str]:
    """Нормализация ключевых выводов (DEPRECATED)"""
    findings: List[str] = []
    if isinstance(value, dict):
        for key, item in value.items():
            findings.append(f"{key}: {item}")
        return findings
    for item in _coerce_list(value):
        if isinstance(item, dict):
            if "title" in item and "description" in item:
                findings.append(f"{item['title']}: {item['description']}")
            elif "title" in item:
                findings.append(str(item["title"]))
            elif "description" in item:
                findings.append(str(item["description"]))
            else:
                findings.append(str(item))
        else:
            findings.append(str(item))
    return findings


def _normalize_risk_assessment(value: Any) -> List[Dict[str, Any]]:
    """Нормализация оценки рисков (DEPRECATED)"""
    risks: List[Dict[str, Any]] = []
    if isinstance(value, dict):
        for risk_type, risk_desc in value.items():
            risks.append({
                "risk": str(risk_type).replace("_", " ").title(),
                "severity": "medium",
                "description": str(risk_desc)
            })
        return risks
    for item in _coerce_list(value):
        if isinstance(item, dict):
            risk = dict(item)
            if "risk" not in risk:
                if "title" in risk:
                    risk["risk"] = risk["title"]
                elif "description" in risk:
                    risk["risk"] = risk["description"]
                else:
                    risk["risk"] = str(item)
            risk.setdefault("severity", "medium")
            risks.append(risk)
        else:
            risks.append({
                "risk": str(item),
                "severity": "medium",
                "description": ""
            })
    return risks


def _normalize_action_plan(value: Any) -> List[Dict[str, Any]]:
    """Нормализация плана действий (DEPRECATED)"""
    actions: List[Dict[str, Any]] = []
    for item in _coerce_list(value):
        if isinstance(item, dict):
            action = dict(item)
            if "action" not in action:
                if "title" in action:
                    action["action"] = action["title"]
                elif "description" in action:
                    action["action"] = action["description"]
                else:
                    action["action"] = str(item)
            actions.append(action)
        else:
            actions.append({"action": str(item)})
    return actions


def _normalize_gigachat_payload(parsed: Any) -> Dict[str, Any]:
    """Нормализация ответа GigaChat (DEPRECATED)"""
    normalized = deepcopy(DEFAULT_GIGACHAT_SCHEMA)
    if isinstance(parsed, dict):
        normalized.update(parsed)
    elif isinstance(parsed, list):
        normalized["recommendations"] = parsed
    else:
        normalized["executive_summary"] = str(parsed)

    normalized["key_findings"] = _normalize_key_findings(normalized.get("key_findings", []))
    normalized["recommendations"] = _normalize_recommendations_payload(
        normalized.get("recommendations", [])
    )

    financial_insights = normalized.get("financial_insights")
    if isinstance(financial_insights, str):
        normalized["financial_insights"] = {"summary": financial_insights}
    elif isinstance(financial_insights, list):
        normalized["financial_insights"] = {"items": financial_insights}
    elif not isinstance(financial_insights, dict):
        normalized["financial_insights"] = {}

    normalized["risk_assessment"] = _normalize_risk_assessment(
        normalized.get("risk_assessment", [])
    )
    normalized["action_plan"] = _normalize_action_plan(
        normalized.get("action_plan", [])
    )

    executive_summary = normalized.get("executive_summary")
    if isinstance(executive_summary, dict):
        summary_value = ""
        for value in executive_summary.values():
            if isinstance(value, str):
                summary_value = value
                break
        normalized["executive_summary"] = summary_value or str(executive_summary)
    elif isinstance(executive_summary, list):
        normalized["executive_summary"] = " ".join(str(item) for item in executive_summary)
    elif executive_summary is None:
        normalized["executive_summary"] = ""

    return normalized


def parse_gigachat_json_old(raw_text: str, raw_text_limit: int = 2000) -> Dict[str, Any]:
    """Парсинг ответа GigaChat (DEPRECATED)"""
    if PARSER_AVAILABLE:
        # Если новый парсер доступен, используем его
        return parse_gigachat_json(raw_text, raw_text_limit)
    
    # Иначе используем старую реализацию
    if raw_text is None:
        logger.warning("⚠️ GigaChat: JSON parse stage=fallback (empty response)")
        return {
            "status": "fallback",
            "error": "Empty response",
            "raw_text": "",
            **deepcopy(DEFAULT_GIGACHAT_SCHEMA)
        }

    text = raw_text.strip()
    text = _strip_markdown_fence(text)

    try:
        parsed = json.loads(text)
        logger.info("✅ GigaChat: JSON parse stage=direct")
        return _normalize_gigachat_payload(parsed)
    except json.JSONDecodeError:
        pass

    extracted = _extract_balanced_json(text)
    if extracted:
        try:
            parsed = json.loads(extracted)
            logger.info("✅ GigaChat: JSON parse stage=extracted")
            return _normalize_gigachat_payload(parsed)
        except json.JSONDecodeError:
            text = extracted

    repaired = _repair_json_text(text)
    try:
        parsed = json.loads(repaired)
        logger.info("✅ GigaChat: JSON parse stage=repaired")
        return _normalize_gigachat_payload(parsed)
    except json.JSONDecodeError as e:
        logger.warning("⚠️ GigaChat: JSON parse stage=fallback")
        return {
            "status": "fallback",
            "error": f"JSON parse failed: {str(e)[:120]}",
            "raw_text": _truncate_text(raw_text, raw_text_limit),
            **deepcopy(DEFAULT_GIGACHAT_SCHEMA)
        }


def get_giga_chat_session(verify_ssl: Union[bool, str] = False) -> requests.Session:
    """
    Создание сессии с отключенной SSL проверкой
    
    Args:
        verify_ssl: Настройка SSL верификации
    
    Returns:
        Настроенная сессия requests
    """
    session = requests.Session()
    
    # Отключаем SSL проверку
    session.verify = verify_ssl
    
    # Настраиваем ретраи
    retry_strategy = Retry(
        total=3,
        backoff_factor=1,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET", "POST"]
    )
    
    adapter = HTTPAdapter(
        max_retries=retry_strategy,
        pool_connections=10,
        pool_maxsize=10
    )
    
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    
    logger.info(f"Создана сессия с verify_ssl={verify_ssl}")
    return session


def patch_gigachat_connection():
    """
    Патч для проблем с SSL соединением
    Применяет обходные пути для проблем с сертификатами
    """
    try:
        import ssl
        ssl._create_default_https_context = ssl._create_unverified_context
        logger.info("✅ Applied SSL context patch (unverified)")
    except Exception as e:
        logger.warning(f"⚠️ Failed to apply SSL patch: {e}")
    
    # Отключаем проверку для urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    
    # Патчим requests session creation
    original_session = requests.Session
    
    def patched_session(*args, **kwargs):
        session = original_session(*args, **kwargs)
        session.verify = False
        return session
    
    requests.Session = patched_session
    logger.info("✅ Applied requests session patch")


class GigaChatNavigator:
    """Навигатор на базе GigaChat с поддержкой всех стадий"""
    
    def __init__(self, company_id: Optional[str] = None):
        """
        Args:
            company_id: ID компании для контекста (опционально)
        """
        self.settings = Settings()
        self.company_id = company_id
        self.current_token: Optional[GigaChatToken] = None
        self.demo_mode = self.settings.DEMO_MODE
        self.max_retries = 3
        self.retry_delay = 1  # секунды
        
        logger.info(f"Инициализация GigaChatNavigator для компании {company_id}, demo_mode={self.demo_mode}")
        
        # Пути к сертификатам
        self.cert_paths = self._check_certificates()
        self.verify_ssl = self._get_ssl_verify_setting()
        
        # Применяем патч для SSL если нужно
        if not self.verify_ssl:
            patch_gigachat_connection()
        
        # Создаем сессию с правильными настройками SSL
        self.session = self._create_robust_session()
        
        # Кэш для данных
        self.cache = {}
        
        # Статистика использования
        self.usage_stats = {
            "total_requests": 0,
            "successful_requests": 0,
            "failed_requests": 0,
            "fallback_used": 0,
            "tokens_total": 0
        }
    
    def _check_certificates(self) -> List[str]:
        """
        Проверка наличия сертификатов для GigaChat
        Возвращает список путей к найденным сертификатам
        """
        possible_paths = [
            # Из переменной окружения
            os.getenv("GIGACHAT_CERT_PATH", ""),
            # Из текущей директории
            './sberbank_chain.pem',
            './russian_ca_bundle.pem',
            './gigachat_cert.pem',
            './russian_trusted_root_ca_pem.crt',
            './russian_trusted_sub_ca_pem.crt',
            # Системные пути
            '/etc/ssl/certs/russian_trusted_root_ca_pem.crt',
            '/usr/local/share/ca-certificates/russian-trusted/russian_trusted_root_ca_pem.crt',
            '/etc/ssl/certs/sberbank.pem',
            '/usr/local/share/ca-certificates/sberbank.pem',
        ]
        
        found_certs = []
        for path in possible_paths:
            if path and os.path.exists(path):
                found_certs.append(path)
                logger.info(f"✅ Найден сертификат: {path}")
        
        if found_certs:
            logger.info(f"✅ Найдено {len(found_certs)} сертификатов")
        else:
            logger.warning("⚠️ Сертификаты не найдены. Будет использован демо-режим или отключена SSL проверка.")
        
        return found_certs
    
    def _get_ssl_verify_setting(self) -> Union[bool, str]:
        """
        Определение настройки SSL верификации
        Возвращает:
            - True: использовать системные сертификаты
            - False: отключить проверку
            - str: путь к файлу сертификата
        """
        # Если есть сертификаты, используем первый как основной
        if self.cert_paths:
            logger.info(f"Используется сертификат: {self.cert_paths[0]}")
            return self.cert_paths[0]
        
        # Проверяем настройки из .env
        env_verify = os.getenv("GIGACHAT_VERIFY_SSL", "false").lower()
        if env_verify == "true":
            logger.info("SSL верификация включена (системные сертификаты)")
            return True
        elif env_verify and os.path.exists(env_verify):
            logger.info(f"SSL верификация с сертификатом: {env_verify}")
            return env_verify
        
        # По умолчанию отключаем SSL проверку (для разработки)
        logger.warning("SSL верификация отключена")
        return False
    
    def _create_robust_session(self) -> requests.Session:
        """
        Создание сессии с настройками для надежной работы
        """
        session = get_giga_chat_session(self.verify_ssl)
        
        if isinstance(self.verify_ssl, str):
            logger.info(f"✅ SSL verification with cert: {self.verify_ssl}")
        else:
            logger.info(f"✅ SSL verification: {self.verify_ssl}")
        
        return session
    
    def _generate_rquid(self) -> str:
        """Генерация уникального RqUID для запроса"""
        rquid = str(uuid.uuid4())
        logger.debug(f"Сгенерирован RqUID: {rquid}")
        return rquid
    
    def _get_access_token(self) -> Optional[str]:
        """Получение access token для GigaChat API"""
        if self.demo_mode:
            logger.info("Работа в демо-режиме")
            return "demo_token"
        
        # Проверяем, не истек ли текущий токен
        if self.current_token and self.current_token.expires_at > datetime.now():
            logger.info("Используется существующий токен")
            return self.current_token.access_token
        
        # Проверка наличия client_id и client_secret
        if not self.settings.GIGACHAT_CLIENT_ID or not self.settings.GIGACHAT_CLIENT_SECRET:
            logger.error("❌ GigaChat: Client ID or Client Secret not configured")
            return None
        
        logger.info("Получение нового токена GigaChat")
        
        for attempt in range(self.max_retries):
            try:
                logger.info(f"Попытка получения токена GigaChat #{attempt + 1}")
                
                # Формируем базовую аутентификацию
                auth_string = f"{self.settings.GIGACHAT_CLIENT_ID}:{self.settings.GIGACHAT_CLIENT_SECRET}"
                auth_base64 = base64.b64encode(auth_string.encode()).decode()
                
                headers = {
                    "Authorization": f"Basic {auth_base64}",
                    "Content-Type": "application/x-www-form-urlencoded",
                    "RqUID": self._generate_rquid(),
                    "Accept": "application/json"
                }
                
                data = {
                    "scope": self.settings.GIGACHAT_SCOPE
                }
                
                logger.debug(f"Auth URL: {self.settings.GIGACHAT_AUTH_URL}")
                
                response = self.session.post(
                    self.settings.GIGACHAT_AUTH_URL,
                    headers=headers,
                    data=data,
                    timeout=30
                )
                
                logger.info(f"Ответ на получение токена: статус {response.status_code}")
                
                if response.status_code == 200:
                    token_data = response.json()
                    
                    access_token = token_data.get("access_token")
                    expires_in = token_data.get("expires_in", 1800)
                    
                    # Обработка expires_in - защита от переполнения
                    try:
                        if isinstance(expires_in, (int, float)):
                            if expires_in > 2592000:  # 30 дней в секундах
                                logger.warning(f"Слишком большое значение expires_in: {expires_in}, использую 1 час")
                                expires_at = datetime.now() + timedelta(hours=1)
                            else:
                                expires_at = datetime.now() + timedelta(seconds=expires_in - 60)  # запас 60 сек
                        else:
                            expires_at = datetime.now() + timedelta(hours=1)
                    except (OverflowError, ValueError) as e:
                        logger.error(f"Ошибка при расчете даты истечения: {e}")
                        expires_at = datetime.now() + timedelta(hours=1)
                    
                    self.current_token = GigaChatToken(
                        access_token=access_token,
                        expires_at=expires_at
                    )
                    
                    logger.info(f"✅ Токен GigaChat успешно получен, истекает: {expires_at}")
                    return access_token
                else:
                    error_msg = f"Ошибка получения токена GigaChat. Статус: {response.status_code}"
                    if response.status_code == 401:
                        error_msg += " - возможно проблема с сертификатами"
                    logger.error(error_msg)
                    
                    if response.text:
                        logger.error(f"Ответ сервера: {response.text[:200]}")
                    
            except requests.exceptions.SSLError as e:
                logger.error(f"SSL ошибка при получении токена: {e}")
                logger.info("💡 Применяем обходной путь для SSL...")
                patch_gigachat_connection()
            except requests.exceptions.Timeout:
                logger.warning(f"Таймаут при получении токена (попытка {attempt + 1})")
            except requests.exceptions.ConnectionError as e:
                logger.warning(f"Ошибка соединения (попытка {attempt + 1}): {e}")
            except Exception as e:
                logger.error(f"Неожиданная ошибка при получении токена: {e}", exc_info=True)
            
            # Пауза перед следующей попыткой
            if attempt < self.max_retries - 1:
                logger.info(f"Пауза {self.retry_delay * (attempt + 1)} секунд перед следующей попыткой")
                time.sleep(self.retry_delay * (attempt + 1))
        
        logger.error("❌ Не удалось получить токен GigaChat после всех попыток")
        return None
    
    def _make_gigachat_request(self, prompt: str, max_tokens: int = 2000, temperature: float = 0.7) -> Optional[Union[str, Dict[str, Any]]]:
        """Выполнение запроса к GigaChat API с возвратом ответа"""
        
        self.usage_stats["total_requests"] += 1
        
        logger.info(f"=== ЗАПРОС К GIGACHAT ===")
        logger.info(f"Длина промпта: {len(prompt)} символов")
        logger.info(f"max_tokens: {max_tokens}, temperature: {temperature}")
        logger.debug(f"Промпт (первые 500 символов):\n{prompt[:500]}...")
        
        if self.demo_mode:
            logger.info("Демо-режим, возвращаем mock-ответ")
            self.usage_stats["fallback_used"] += 1
            return self._get_mock_response(prompt)
        
        token = self._get_access_token()
        if not token:
            logger.error("Не удалось получить токен")
            self.usage_stats["failed_requests"] += 1
            return None
        
        for attempt in range(self.max_retries):
            try:
                logger.info(f"Отправка запроса к GigaChat (попытка {attempt + 1}/{self.max_retries})")
                
                headers = {
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                    "Accept": "application/json"
                }
                
                payload = {
                    "model": "GigaChat",
                    "messages": [
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    "temperature": temperature,
                    "max_tokens": max_tokens
                }
                
                logger.debug(f"URL: {self.settings.GIGACHAT_BASE_URL}/chat/completions")
                logger.debug(f"Headers: { {k: v[:20] + '...' if k == 'Authorization' else v for k, v in headers.items()} }")
                
                response = self.session.post(
                    f"{self.settings.GIGACHAT_BASE_URL}/chat/completions",
                    headers=headers,
                    json=payload,
                    timeout=30
                )
                
                logger.info(f"Ответ от GigaChat: статус {response.status_code}")
                
                if response.status_code == 200:
                    result = response.json()
                    logger.debug(f"Результат: {json.dumps(result, indent=2, ensure_ascii=False)[:500]}...")
                    
                    if "choices" in result and len(result["choices"]) > 0:
                        content = result["choices"][0]["message"]["content"]
                        
                        # Обновляем статистику
                        self.usage_stats["successful_requests"] += 1
                        if "usage" in result:
                            tokens = result["usage"].get("total_tokens", 0)
                            self.usage_stats["tokens_total"] += tokens
                            logger.info(f"Использовано токенов: {tokens}")
                        
                        logger.info(f"✅ Успешный ответ от GigaChat, длина: {len(content)} символов")
                        logger.debug(f"Содержимое ответа (первые 500 символов):\n{content[:500]}...")
                        
                        # ИСПОЛЬЗУЕМ НОВЫЙ ПАРСЕР ДЛЯ JSON ОТВЕТОВ
                        try:
                            # Пытаемся распарсить как JSON с помощью нового парсера
                            logger.info("Попытка парсинга ответа как JSON")
                            parsed_response = parse_gigachat_json(content)
                            
                            # Если парсер вернул статус fallback, значит это не JSON
                            if parsed_response.get("status") == "fallback":
                                logger.info("✅ GigaChat: returning as plain text (not JSON)")
                                return content
                            
                            # Добавляем информацию о токенах
                            if "tokens" not in parsed_response and "usage" in result:
                                parsed_response["tokens"] = result["usage"].get("total_tokens", 0)
                            
                            logger.info("✅ GigaChat: successfully parsed JSON response")
                            logger.debug(f"Распарсенный JSON: {json.dumps(parsed_response, indent=2, ensure_ascii=False)[:500]}...")
                            return parsed_response
                            
                        except Exception as e:
                            # Если что-то пошло не так с парсером, возвращаем как есть
                            logger.warning(f"⚠️ GigaChat: parser error, returning as plain text: {e}")
                            return content
                    else:
                        logger.warning("Пустой ответ от GigaChat: нет choices")
                        self.usage_stats["failed_requests"] += 1
                        return None
                else:
                    logger.error(f"Ошибка GigaChat API. Статус: {response.status_code}")
                    if response.text:
                        logger.error(f"Ответ сервера: {response.text[:500]}")
                    
            except requests.exceptions.SSLError as e:
                logger.error(f"SSL ошибка при запросе: {e}")
                logger.info("💡 Применяем обходной путь для SSL...")
                patch_gigachat_connection()
            except requests.exceptions.Timeout:
                logger.warning(f"Таймаут при запросе к GigaChat (попытка {attempt + 1})")
            except requests.exceptions.ConnectionError as e:
                logger.warning(f"Ошибка соединения с GigaChat (попытка {attempt + 1}): {e}")
            except Exception as e:
                logger.error(f"Неожиданная ошибка при запросе к GigaChat: {e}", exc_info=True)
            
            # Пауза перед следующей попыткой
            if attempt < self.max_retries - 1:
                wait_time = self.retry_delay * (attempt + 1)
                logger.info(f"Пауза {wait_time} секунд перед следующей попыткой")
                time.sleep(wait_time)
        
        logger.error("❌ Не удалось получить ответ от GigaChat после всех попыток")
        self.usage_stats["failed_requests"] += 1
        return None
    
    def _get_mock_response(self, prompt: str) -> Dict[str, Any]:
        """Генерация mock ответа для демо режима"""
        logger.info("Генерация mock-ответа")
        return {
            "executive_summary": "Это демо-анализ SaaS компании. В реальном режиме здесь был бы ответ от GigaChat AI. Проверьте настройки GIGACHAT_CLIENT_ID и GIGACHAT_CLIENT_SECRET.",
            "key_findings": [
                "Demo mode active - real AI analysis unavailable",
                "Please configure GigaChat credentials",
                "Check environment variables or Streamlit secrets"
            ],
            "recommendations": [
                {
                    "priority": "high",
                    "recommendation": "Configure GigaChat credentials",
                    "category": "Configuration"
                }
            ],
            "financial_insights": {
                "note": "Demo mode - real analysis requires API setup"
            },
            "risk_assessment": [
                {
                    "risk": "API not configured",
                    "severity": "medium",
                    "description": "GigaChat API not configured, using demo mode"
                }
            ],
            "action_plan": [
                {
                    "action": "Configure GigaChat API",
                    "timeline": "Immediate",
                    "priority": "high"
                }
            ],
            "tokens": 150
        }
    
    def analyze_situation(self, metrics: Dict[str, Any]) -> str:
        """Анализ текущей ситуации с помощью GigaChat"""
        if not metrics:
            logger.warning("Попытка анализа с пустыми метриками")
            return "Недостаточно данных для анализа"
        
        stage = metrics.get('stage', 'pre_seed')
        
        prompt = f"""
Ты - опытный финансовый аналитик SaaS бизнеса.
Твоя задача - проанализировать данные компании и предоставить полезные insights.

КОНТЕКСТ КОМПАНИИ:
- Стадия развития: {stage}
- Текущий MRR: ${metrics.get('mrr', 0):,.0f}
- CAC: ${metrics.get('cac', 0):,.0f}
- LTV: ${metrics.get('ltv', 0):,.0f}
- Churn Rate: {metrics.get('churn', 0)*100:.1f}%
- Runway: {metrics.get('runway', 12)} месяцев
- Количество клиентов: {metrics.get('customers', 0)}

Дай развернутый анализ ситуации и конкретные рекомендации в формате обычного текста (не JSON).
Будь практичным и конкретным.
"""
        
        result = self._make_gigachat_request(prompt)
        
        if result is None:
            return "Не удалось получить анализ ситуации"
        
        # Обработка результата в зависимости от типа
        if isinstance(result, str):
            return result
        elif isinstance(result, dict):
            # Если пришел JSON, пытаемся извлечь нужное поле
            if 'content' in result:
                return result['content']
            elif 'executive_summary' in result and result['executive_summary']:
                return result['executive_summary']
            elif 'answer' in result:
                return result['answer']
            else:
                # Возвращаем первый найденный строковый ключ
                for key, value in result.items():
                    if isinstance(value, str) and len(value) > 50:
                        return value
                return str(result)
        else:
            return str(result)
    
    def analyze_plan_fact(self, metrics: Dict[str, Any], plan: Dict[str, Any], history: List[Dict]) -> str:
        """Анализ план-факт отклонений"""
        
        if not metrics or not plan:
            return "Недостаточно данных для анализа"
        
        stage = metrics.get('stage', 'pre_seed')
        targets = plan.get('targets', {})
        
        # Формируем информацию об отклонениях
        deviations = []
        for metric, planned in targets.items():
            if planned > 0 and not isinstance(planned, list):
                actual = metrics.get(metric, 0)
                if actual > 0:
                    deviation = ((actual - planned) / planned) * 100
                    deviations.append(f"- {metric.upper()}: план {planned:.0f}, факт {actual:.0f}, отклонение {deviation:+.1f}%")
        
        deviations_text = "\n".join(deviations) if deviations else "Нет данных для сравнения"
        
        prompt = f"""
Ты - опытный финансовый аналитик SaaS стартапов. Проанализируй план-факт отклонения.

КОНТЕКСТ:
- Стадия компании: {stage}
- Текущий план: {plan.get('name', 'Без названия')}
- Период: {plan.get('period', 'месяц')}

ОТКЛОНЕНИЯ ОТ ПЛАНА:
{deviations_text}

Дай развернутый анализ и конкретные рекомендации в формате обычного текста (не JSON):
1. Что делать с отклонениями?
2. Какие метрики требуют внимания?
3. Какие действия предпринять для улучшения ситуации?
"""
        
        result = self._make_gigachat_request(prompt, max_tokens=2500)
        
        if result is None:
            return "Не удалось получить анализ план-факт"
        
        if isinstance(result, str):
            return result
        elif isinstance(result, dict):
            if 'content' in result:
                return result['content']
            elif 'executive_summary' in result:
                return result['executive_summary']
            else:
                return str(result)
        else:
            return str(result)
    
    def analyze_financial_health(self, metrics: Dict[str, Any]) -> str:
        """Анализ финансового здоровья компании"""
        
        runway = metrics.get('runway', 12)
        burn = metrics.get('monthly_burn', 0)
        cash = metrics.get('cash_balance', 0)
        mrr = metrics.get('mrr', 0)
        ltv_cac = metrics.get('ltv_cac_ratio', 0)
        
        prompt = f"""
Ты - опытный финансовый аналитик. Проведи анализ финансового здоровья стартапа.

ФИНАНСОВЫЕ ПОКАЗАТЕЛИ:
- Runway: {runway:.1f} месяцев
- Cash Balance: ${cash:,.0f}
- Monthly Burn: ${burn:,.0f}
- MRR: ${mrr:,.0f}
- LTV/CAC Ratio: {ltv_cac:.1f}x

Дай развернутый анализ финансового состояния и конкретные рекомендации в формате обычного текста.
"""
        
        result = self._make_gigachat_request(prompt)
        
        if result is None:
            return "Не удалось получить анализ финансового здоровья"
        
        if isinstance(result, str):
            return result
        elif isinstance(result, dict):
            if 'content' in result:
                return result['content']
            elif 'executive_summary' in result:
                return result['executive_summary']
            else:
                return str(result)
        else:
            return str(result)
    
    def analyze_growth_opportunities(self, metrics: Dict[str, Any], history: List[Dict]) -> str:
        """Анализ возможностей роста"""
        
        growth_rate = 0
        if len(history) >= 2:
            prev_mrr = history[-2].get('mrr', 0) if len(history) >= 2 else 0
            curr_mrr = history[-1].get('mrr', 0) if len(history) >= 1 else 0
            if prev_mrr > 0:
                growth_rate = ((curr_mrr - prev_mrr) / prev_mrr) * 100
        
        prompt = f"""
Ты - эксперт по росту SaaS стартапов. Проанализируй возможности ускорения роста.

ТЕКУЩИЕ ПОКАЗАТЕЛИ:
- MRR: ${metrics.get('mrr', 0):,.0f}
- Месячный рост: {growth_rate:.1f}%
- Количество клиентов: {metrics.get('customers', 0)}
- CAC: ${metrics.get('cac', 0):,.0f}
- Churn: {metrics.get('churn', 0)*100:.1f}%

Дай развернутый анализ возможностей роста и конкретные рекомендации в формате обычного текста.
"""
        
        result = self._make_gigachat_request(prompt, max_tokens=2500)
        
        if result is None:
            return "Не удалось получить анализ роста"
        
        if isinstance(result, str):
            return result
        elif isinstance(result, dict):
            if 'content' in result:
                return result['content']
            elif 'executive_summary' in result:
                return result['executive_summary']
            else:
                return str(result)
        else:
            return str(result)
    
    def analyze_risks(self, metrics: Dict[str, Any]) -> str:
        """Анализ рисков компании"""
        
        prompt = f"""
Ты - эксперт по управлению рисками в стартапах. Проведи анализ рисков компании.

ТЕКУЩИЕ ПОКАЗАТЕЛИ:
- Runway: {metrics.get('runway', 12):.1f} месяцев
- Churn: {metrics.get('churn', 0)*100:.1f}%
- LTV/CAC: {metrics.get('ltv_cac_ratio', 0):.1f}x

Дай развернутый анализ ключевых рисков и конкретные рекомендации по их митигации в формате обычного текста.
"""
        
        result = self._make_gigachat_request(prompt)
        
        if result is None:
            return "Не удалось получить анализ рисков"
        
        if isinstance(result, str):
            return result
        elif isinstance(result, dict):
            if 'content' in result:
                return result['content']
            elif 'executive_summary' in result:
                return result['executive_summary']
            else:
                return str(result)
        else:
            return str(result)
    
    def generate_forecast(self, metrics: Dict[str, Any], history: List[Dict]) -> str:
        """Генерация 12-месячного прогноза"""
        
        # Анализ исторических данных
        if len(history) >= 3:
            mrr_values = [h.get('mrr', 0) for h in history[-3:]]
            avg_growth = 0
            for i in range(1, len(mrr_values)):
                if mrr_values[i-1] > 0:
                    growth = (mrr_values[i] - mrr_values[i-1]) / mrr_values[i-1]
                    avg_growth += growth
            avg_growth = avg_growth / (len(mrr_values) - 1) if len(mrr_values) > 1 else 0.1
        else:
            avg_growth = 0.1  # 10% по умолчанию
        
        prompt = f"""
Ты - финансовый аналитик с опытом прогнозирования в SaaS. Создай 12-месячный прогноз для стартапа.

ТЕКУЩИЕ ДАННЫЕ:
- Текущий MRR: ${metrics.get('mrr', 0):,.0f}
- Текущий churn: {metrics.get('churn', 0)*100:.1f}%
- CAC: ${metrics.get('cac', 0):,.0f}
- Количество клиентов: {metrics.get('customers', 0)}
- Исторический среднемесячный рост: {avg_growth*100:.1f}%

Дай развернутый прогноз на 12 месяцев и рекомендации в формате обычного текста.
"""
        
        result = self._make_gigachat_request(prompt, max_tokens=3000)
        
        if result is None:
            return "Не удалось сгенерировать прогноз"
        
        if isinstance(result, str):
            return result
        elif isinstance(result, dict):
            if 'content' in result:
                return result['content']
            elif 'executive_summary' in result:
                return result['executive_summary']
            else:
                return str(result)
        else:
            return str(result)
    
    def ask_question(self, question: str, metrics: Optional[Dict] = None) -> str:
        """Задать вопрос AI-ментору"""
        if not question or not isinstance(question, str):
            return "Пожалуйста, задайте конкретный вопрос"
        
        context = ""
        if metrics:
            context = f"""
КОНТЕКСТ КОМПАНИИ:
- Стадия: {metrics.get('stage', 'pre_seed')}
- MRR: ${metrics.get('mrr', 0):,.0f}
- Клиенты: {metrics.get('customers', 0)}
- Runway: {metrics.get('runway', 0)} месяцев
"""
        
        prompt = f"""
Ты - опытный ментор стартапов с 20-летним опытом в SaaS.
{context}

ВОПРОС ОСНОВАТЕЛЯ:
{question}

Дай честный, практичный ответ в формате обычного текста.
"""
        
        result = self._make_gigachat_request(prompt, max_tokens=1500)
        
        if result is None:
            return "Не удалось получить ответ"
        
        if isinstance(result, str):
            return result
        elif isinstance(result, dict):
            if 'content' in result:
                return result['content']
            elif 'answer' in result:
                return result['answer']
            elif 'executive_summary' in result:
                return result['executive_summary']
            else:
                return str(result)
        else:
            return str(result)
    
    def get_usage_stats(self) -> Dict[str, Any]:
        """Получение статистики использования"""
        logger.info(f"Статистика использования: {self.usage_stats}")
        return self.usage_stats
    
    def get_certificate_status(self) -> Dict[str, Any]:
        """Получение статуса сертификатов"""
        return {
            "certificates_found": len(self.cert_paths) > 0,
            "certificate_paths": self.cert_paths,
            "ssl_verification": str(self.verify_ssl),
            "demo_mode": self.demo_mode
        }
    
    def clear_cache(self):
        """Очистка кэша"""
        self.cache.clear()
        self.current_token = None
        logger.info("Кэш очищен")


# Глобальный экземпляр для использования в приложении
navigator = GigaChatNavigator()


def analyze_with_gigachat(company_id: str, metrics: Dict, analysis_type: str = "full") -> str:
    """
    Упрощенная функция для анализа с GigaChat
    
    Args:
        company_id: ID компании
        metrics: Метрики компании
        analysis_type: Тип анализа (full, financial, growth, risks, forecast)
    
    Returns:
        Результат анализа
    """
    nav = GigaChatNavigator(company_id)
    
    if analysis_type == "financial":
        return nav.analyze_financial_health(metrics)
    elif analysis_type == "growth":
        return nav.analyze_growth_opportunities(metrics, [])
    elif analysis_type == "risks":
        return nav.analyze_risks(metrics)
    elif analysis_type == "forecast":
        return nav.generate_forecast(metrics, [])
    else:
        return nav.analyze_situation(metrics)


def test_gigachat_connection() -> Dict[str, Any]:
    """Тестирование подключения к GigaChat"""
    
    nav = GigaChatNavigator()
    
    # Проверка конфигурации
    config_status = {
        "client_id_configured": bool(nav.settings.GIGACHAT_CLIENT_ID),
        "client_secret_configured": bool(nav.settings.GIGACHAT_CLIENT_SECRET),
        "base_url": nav.settings.GIGACHAT_BASE_URL,
        "auth_url": nav.settings.GIGACHAT_AUTH_URL,
        "demo_mode": nav.demo_mode
    }
    
    # Проверка сертификатов
    cert_status = nav.get_certificate_status()
    
    # Проверка токена
    token = nav._get_access_token()
    token_status = {
        "has_token": bool(token),
        "token_valid": False
    }
    
    if token and nav.current_token:
        token_status["token_valid"] = nav.current_token.expires_at > datetime.now()
        token_status["expires_at"] = nav.current_token.expires_at.isoformat()
    
    # Итоговый статус
    if token_status["has_token"] and token_status["token_valid"]:
        overall_status = "connected"
    elif config_status["client_id_configured"] and config_status["client_secret_configured"]:
        overall_status = "config_ok_but_no_token"
    else:
        overall_status = "not_configured"
    
    logger.info(f"Результат теста подключения: {overall_status}")
    
    return {
        "config": config_status,
        "certificates": cert_status,
        "token": token_status,
        "overall_status": overall_status,
        "timestamp": datetime.now().isoformat()
    }