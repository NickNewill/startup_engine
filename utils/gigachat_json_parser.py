"""
Утилиты для парсинга JSON-ответов от GigaChat
"""

import json
import re
from typing import Any, Dict, List, Optional
from copy import deepcopy

# Стандартная схема ответа GigaChat
DEFAULT_GIGACHAT_SCHEMA: Dict[str, Any] = {
    "executive_summary": "",
    "key_findings": [],
    "recommendations": [],
    "financial_insights": {},
    "risk_assessment": [],
    "action_plan": []
}


def truncate_text(text: str, limit: int = 2000) -> str:
    """Обрезает текст до указанного лимита"""
    if text is None:
        return ""
    return text[:limit]


def strip_markdown_fence(text: str) -> str:
    """Удаляет markdown-обертки ```json и ``` из текста"""
    if not text:
        return text
    match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text.strip(), re.IGNORECASE)
    if match:
        return match.group(1).strip()
    return text


def extract_balanced_json(text: str) -> Optional[str]:
    """
    Извлекает сбалансированный JSON из текста, игнорируя текст до и после
    """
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


def replace_tokens_outside_strings(text: str, replacements: Dict[str, str]) -> str:
    """
    Заменяет токены (True, False, None) вне строковых литералов
    """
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


def replace_single_quoted_strings(text: str) -> str:
    """Заменяет одинарные кавычки на двойные в строковых литералах"""
    if not text:
        return text
    
    pattern = re.compile(r"'([^'\\]*(?:\\.[^'\\]*)*)'")

    def _replace(match: re.Match) -> str:
        content = match.group(1).replace('"', '\\"')
        return f"\"{content}\""

    return pattern.sub(_replace, text)


def repair_json_text(text: str) -> str:
    """
    Восстанавливает поврежденный JSON:
    - Заменяет True/False/None на true/false/null
    - Заменяет одинарные кавычки на двойные
    - Удаляет лишние запятые
    """
    if not text:
        return text
    
    repaired = text.strip()
    
    # Замена Python-литералов на JSON-литералы
    repaired = replace_tokens_outside_strings(repaired, {
        "True": "true",
        "False": "false",
        "None": "null"
    })
    
    # Замена одинарных кавычек на двойные
    repaired = replace_single_quoted_strings(repaired)
    
    # Удаление лишних запятых перед закрывающими скобками
    repaired = re.sub(r",\s*([}\]])", r"\1", repaired)
    
    return repaired


def coerce_list(value: Any) -> List[Any]:
    """Приводит значение к списку"""
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        return [value]
    return [value]


def normalize_recommendations_payload(value: Any) -> List[Dict[str, Any]]:
    """Нормализует рекомендации к единому формату"""
    recommendations = []
    
    for item in coerce_list(value):
        if isinstance(item, dict):
            rec = dict(item)
            
            # Убеждаемся, что есть поле recommendation
            if "recommendation" not in rec:
                if "title" in rec:
                    rec["recommendation"] = rec["title"]
                elif "description" in rec:
                    rec["recommendation"] = rec["description"]
                else:
                    rec["recommendation"] = str(item)
            
            # Устанавливаем значения по умолчанию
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


def normalize_key_findings(value: Any) -> List[str]:
    """Нормализует ключевые выводы к списку строк"""
    findings: List[str] = []
    
    if isinstance(value, dict):
        for key, item in value.items():
            findings.append(f"{key}: {item}")
        return findings
    
    for item in coerce_list(value):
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


def normalize_risk_assessment(value: Any) -> List[Dict[str, Any]]:
    """Нормализует оценку рисков к единому формату"""
    risks: List[Dict[str, Any]] = []
    
    if isinstance(value, dict):
        for risk_type, risk_desc in value.items():
            risks.append({
                "risk": str(risk_type).replace("_", " ").title(),
                "severity": "medium",
                "description": str(risk_desc)
            })
        return risks
    
    for item in coerce_list(value):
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
            risk.setdefault("description", "")
            
            risks.append(risk)
        else:
            risks.append({
                "risk": str(item),
                "severity": "medium",
                "description": ""
            })
    
    return risks


def normalize_action_plan(value: Any) -> List[Dict[str, Any]]:
    """Нормализует план действий к единому формату"""
    actions: List[Dict[str, Any]] = []
    
    for item in coerce_list(value):
        if isinstance(item, dict):
            action = dict(item)
            
            if "action" not in action:
                if "title" in action:
                    action["action"] = action["title"]
                elif "description" in action:
                    action["action"] = action["description"]
                else:
                    action["action"] = str(item)
            
            action.setdefault("timeline", "")
            action.setdefault("priority", "medium")
            
            actions.append(action)
        else:
            actions.append({
                "action": str(item),
                "timeline": "",
                "priority": "medium"
            })
    
    return actions


def normalize_gigachat_payload(parsed: Any) -> Dict[str, Any]:
    """
    Нормализует распарсенный JSON-ответ GigaChat к стандартной схеме
    """
    normalized = deepcopy(DEFAULT_GIGACHAT_SCHEMA)
    
    if isinstance(parsed, dict):
        normalized.update(parsed)
    elif isinstance(parsed, list):
        normalized["recommendations"] = parsed
    else:
        normalized["executive_summary"] = str(parsed)

    # Нормализация ключевых выводов
    normalized["key_findings"] = normalize_key_findings(
        normalized.get("key_findings", [])
    )
    
    # Нормализация рекомендаций
    normalized["recommendations"] = normalize_recommendations_payload(
        normalized.get("recommendations", [])
    )

    # Нормализация финансовых инсайтов
    financial_insights = normalized.get("financial_insights")
    if isinstance(financial_insights, str):
        normalized["financial_insights"] = {"summary": financial_insights}
    elif isinstance(financial_insights, list):
        normalized["financial_insights"] = {"items": financial_insights}
    elif not isinstance(financial_insights, dict):
        normalized["financial_insights"] = {}

    # Нормализация оценки рисков
    normalized["risk_assessment"] = normalize_risk_assessment(
        normalized.get("risk_assessment", [])
    )
    
    # Нормализация плана действий
    normalized["action_plan"] = normalize_action_plan(
        normalized.get("action_plan", [])
    )

    # Нормализация executive_summary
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


def parse_gigachat_json(raw_text: str, raw_text_limit: int = 2000) -> Dict[str, Any]:
    """
    Парсинг ответа GigaChat в строго типизированный dict.
    Многоступенчатая обработка с восстановлением поврежденного JSON.
    """
    if raw_text is None:
        return {
            "status": "fallback",
            "error": "Empty response",
            "raw_text": "",
            **deepcopy(DEFAULT_GIGACHAT_SCHEMA)
        }

    text = raw_text.strip()
    text = strip_markdown_fence(text)

    # Попытка 1: Прямой парсинг
    try:
        parsed = json.loads(text)
        return normalize_gigachat_payload(parsed)
    except json.JSONDecodeError:
        pass

    # Попытка 2: Извлечение сбалансированного JSON
    extracted = extract_balanced_json(text)
    if extracted:
        try:
            parsed = json.loads(extracted)
            return normalize_gigachat_payload(parsed)
        except json.JSONDecodeError:
            text = extracted

    # Попытка 3: Восстановление JSON
    repaired = repair_json_text(text)
    try:
        parsed = json.loads(repaired)
        return normalize_gigachat_payload(parsed)
    except json.JSONDecodeError as e:
        # Финальный fallback
        return {
            "status": "fallback",
            "error": f"JSON parse failed: {str(e)[:120]}",
            "raw_text": truncate_text(raw_text, raw_text_limit),
            **deepcopy(DEFAULT_GIGACHAT_SCHEMA)
        }