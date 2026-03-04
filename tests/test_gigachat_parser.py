# tests/test_gigachat_parser.py

import json
from utils.gigachat_json_parser import parse_gigachat_json

def test_parse_valid_json():
    """Тест парсинга валидного JSON"""
    valid_json = json.dumps({
        "executive_summary": "Test summary",
        "key_findings": ["Finding 1", "Finding 2"],
        "recommendations": [
            {"priority": "high", "recommendation": "Rec 1", "category": "Growth"}
        ]
    })
    
    result = parse_gigachat_json(valid_json)
    assert result["executive_summary"] == "Test summary"
    assert len(result["key_findings"]) == 2

def test_parse_with_markdown():
    """Тест парсинга JSON с markdown-оберткой"""
    markdown_json = "```json\n{\"executive_summary\": \"Test\"}\n```"
    result = parse_gigachat_json(markdown_json)
    assert result["executive_summary"] == "Test"

def test_parse_with_single_quotes():
    """Тест парсинга JSON с одинарными кавычками"""
    single_quotes = "{'executive_summary': 'Test with \\'quoted\\' text'}"
    result = parse_gigachat_json(single_quotes)
    assert result["executive_summary"] == "Test with 'quoted' text"

def test_parse_with_python_literals():
    """Тест парсинга с Python-литералами True/False/None"""
    python_literals = '{"key_findings": ["Test"], "active": True, "deleted": False, "value": None}'
    result = parse_gigachat_json(python_literals)
    assert result["active"] == True  # Преобразуется обратно в Python bool
    assert result["deleted"] == False
    assert result["value"] is None

def test_parse_with_trailing_comma():
    """Тест парсинга с лишними запятыми"""
    trailing_comma = '{"key_findings": ["Test",], "recommendations": [{"priority": "high",}]}'
    result = parse_gigachat_json(trailing_comma)
    assert len(result["key_findings"]) == 1
    assert len(result["recommendations"]) == 1

def test_parse_extract_from_text():
    """Тест извлечения JSON из окружающего текста"""
    text_with_json = "Here's the result: {\"executive_summary\": \"Extracted\"} And that's all"
    result = parse_gigachat_json(text_with_json)
    assert result["executive_summary"] == "Extracted"

def test_parse_fallback():
    """Тест fallback при невалидном JSON"""
    invalid = "This is not JSON at all"
    result = parse_gigachat_json(invalid)
    assert result["status"] == "fallback"
    assert result["executive_summary"] == ""
    assert len(result["key_findings"]) == 0

if __name__ == "__main__":
    test_parse_valid_json()
    test_parse_with_markdown()
    test_parse_with_single_quotes()
    test_parse_with_python_literals()
    test_parse_with_trailing_comma()
    test_parse_extract_from_text()
    test_parse_fallback()
    print("✅ Все тесты парсера пройдены!")