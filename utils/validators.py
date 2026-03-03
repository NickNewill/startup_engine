"""
Валидаторы данных
С поддержкой всех стадий и множества компаний
"""

from typing import Dict, List, Any, Optional, Union
import re
from datetime import datetime
from config.constants import StartupStage


class DataValidator:
    """Валидатор данных с поддержкой всех стадий"""
    
    # Регулярные выражения
    EMAIL_PATTERN = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    PHONE_PATTERN = r'^\+?[0-9]{10,15}$'
    UUID_PATTERN = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
    
    @classmethod
    def validate_email(cls, email: str) -> bool:
        """Проверка email"""
        if not email or not isinstance(email, str):
            return False
        return bool(re.match(cls.EMAIL_PATTERN, email))
    
    @classmethod
    def validate_phone(cls, phone: str) -> bool:
        """Проверка телефона"""
        if not phone or not isinstance(phone, str):
            return False
        # Удаляем все не-цифры для проверки
        digits = ''.join(filter(str.isdigit, phone))
        return bool(re.match(cls.PHONE_PATTERN, digits))
    
    @classmethod
    def validate_uuid(cls, uuid_str: str) -> bool:
        """Проверка UUID"""
        if not uuid_str or not isinstance(uuid_str, str):
            return False
        return bool(re.match(cls.UUID_PATTERN, uuid_str))
    
    @classmethod
    def validate_positive_number(cls, value: Any, name: str, allow_zero: bool = True) -> List[str]:
        """Проверка положительного числа"""
        errors = []
        try:
            num = float(value)
            if num < 0:
                errors.append(f"{name} должно быть положительным числом")
            elif not allow_zero and num == 0:
                errors.append(f"{name} не может быть нулевым")
        except (TypeError, ValueError):
            errors.append(f"{name} должно быть числом")
        return errors
    
    @classmethod
    def validate_percentage(cls, value: Any, name: str) -> List[str]:
        """Проверка процентного значения (0-1 или 0-100)"""
        errors = []
        try:
            num = float(value)
            if num < 0:
                errors.append(f"{name} не может быть отрицательным")
            elif num > 1 and num <= 100:
                # Конвертируем проценты в доли
                pass
            elif num > 1:
                errors.append(f"{name} должно быть в диапазоне 0-1 или 0-100")
        except (TypeError, ValueError):
            errors.append(f"{name} должно быть числом")
        return errors
    
    @classmethod
    def validate_date(cls, date_str: str, name: str) -> List[str]:
        """Проверка даты"""
        errors = []
        try:
            if isinstance(date_str, str):
                datetime.fromisoformat(date_str.replace('Z', '+00:00'))
            elif isinstance(date_str, datetime):
                pass
            else:
                errors.append(f"{name} должно быть строкой даты или datetime")
        except (ValueError, TypeError):
            errors.append(f"{name} имеет неверный формат даты")
        return errors
    
    @classmethod
    def validate_stage(cls, stage: str) -> List[str]:
        """Проверка стадии стартапа"""
        errors = []
        valid_stages = [s.value for s in StartupStage]
        if stage not in valid_stages:
            errors.append(f"Stage должен быть одним из: {', '.join(valid_stages)}")
        return errors
    
    @classmethod
    def validate_metrics(cls, metrics: Dict, stage: Optional[str] = None) -> List[str]:
        """Валидация метрик с учетом стадии"""
        errors = []
        
        # Обязательные метрики для всех стадий
        if 'mrr' in metrics:
            errors.extend(cls.validate_positive_number(metrics['mrr'], 'MRR'))
        
        if 'cac' in metrics:
            errors.extend(cls.validate_positive_number(metrics['cac'], 'CAC', allow_zero=False))
        
        if 'ltv' in metrics:
            errors.extend(cls.validate_positive_number(metrics['ltv'], 'LTV'))
        
        if 'churn' in metrics:
            churn = metrics['churn']
            if isinstance(churn, (int, float)) and churn > 1:
                # Конвертируем проценты в доли
                metrics['churn'] = churn / 100
            errors.extend(cls.validate_percentage(metrics.get('churn', 0), 'Churn'))
        
        # Стадия-специфичные метрики
        if stage:
            stage_metrics = StartupStage.get_metrics_for_stage(stage)
            for focus in stage_metrics.get('focus', []):
                if focus.lower() in metrics:
                    # Дополнительная валидация для фокусных метрик
                    pass
        
        return errors
    
    @classmethod
    def validate_company_data(cls, data: Dict) -> List[str]:
        """Валидация данных компании"""
        errors = []
        
        # Обязательные поля
        required_fields = ['name', 'stage']
        for field in required_fields:
            if field not in data:
                errors.append(f"Отсутствует обязательное поле: {field}")
        
        # Проверка названия
        if 'name' in data and not data['name']:
            errors.append("Название компании не может быть пустым")
        
        # Проверка стадии
        if 'stage' in data:
            errors.extend(cls.validate_stage(data['stage']))
        
        # Проверка финансовых полей
        financial_fields = ['cash_balance', 'monthly_burn', 'mrr', 'cac', 'ltv']
        for field in financial_fields:
            if field in data:
                errors.extend(cls.validate_positive_number(data[field], field.upper()))
        
        # Проверка целочисленных полей
        int_fields = ['customers', 'team_size', 'interviews']
        for field in int_fields:
            if field in data:
                try:
                    val = int(data[field])
                    if val < 0:
                        errors.append(f"{field} не может быть отрицательным")
                except (TypeError, ValueError):
                    errors.append(f"{field} должно быть целым числом")
        
        # Проверка даты создания
        if 'created_at' in data:
            errors.extend(cls.validate_date(data['created_at'], 'created_at'))
        
        return errors
    
    @classmethod
    def validate_plan_data(cls, data: Dict) -> List[str]:
        """Валидация данных плана"""
        errors = []
        
        # Обязательные поля
        required_fields = ['company_id', 'name', 'period', 'start_date', 'end_date']
        for field in required_fields:
            if field not in data:
                errors.append(f"Отсутствует обязательное поле: {field}")
        
        # Проверка периода
        valid_periods = ['month', 'quarter', 'year']
        if 'period' in data and data['period'] not in valid_periods:
            errors.append(f"period должен быть одним из: {', '.join(valid_periods)}")
        
        # Проверка дат
        if 'start_date' in data:
            errors.extend(cls.validate_date(data['start_date'], 'start_date'))
        if 'end_date' in data:
            errors.extend(cls.validate_date(data['end_date'], 'end_date'))
        
        # Проверка, что end_date > start_date
        if 'start_date' in data and 'end_date' in data:
            try:
                start = datetime.fromisoformat(data['start_date'].replace('Z', '+00:00'))
                end = datetime.fromisoformat(data['end_date'].replace('Z', '+00:00'))
                if end <= start:
                    errors.append("end_date должна быть позже start_date")
            except (ValueError, TypeError):
                pass
        
        # Проверка целей
        if 'goals' in data:
            if not isinstance(data['goals'], list):
                errors.append("goals должен быть списком")
            elif len(data['goals']) == 0:
                errors.append("goals не может быть пустым")
        
        return errors
    
    @classmethod
    def validate_task_data(cls, data: Dict) -> List[str]:
        """Валидация данных задачи"""
        errors = []
        
        # Обязательные поля
        required_fields = ['company_id', 'title', 'priority', 'status']
        for field in required_fields:
            if field not in data:
                errors.append(f"Отсутствует обязательное поле: {field}")
        
        # Проверка приоритета
        valid_priorities = ['critical', 'high', 'medium', 'low']
        if 'priority' in data and data['priority'] not in valid_priorities:
            errors.append(f"priority должен быть одним из: {', '.join(valid_priorities)}")
        
        # Проверка статуса
        valid_statuses = ['pending', 'in_progress', 'completed', 'cancelled', 'blocked']
        if 'status' in data and data['status'] not in valid_statuses:
            errors.append(f"status должен быть одним из: {', '.join(valid_statuses)}")
        
        return errors
    
    @classmethod
    def validate_user_data(cls, data: Dict) -> List[str]:
        """Валидация данных пользователя"""
        errors = []
        
        # Обязательные поля
        if 'phone' not in data:
            errors.append("Отсутствует обязательное поле: phone")
        elif not cls.validate_phone(data['phone']):
            errors.append("Неверный формат телефона")
        
        if 'name' in data and not data['name']:
            errors.append("Имя не может быть пустым")
        
        if 'password_hash' in data and len(data['password_hash']) < 64:
            errors.append("Неверный формат пароля")
        
        return errors
    
    @classmethod
    def validate_import_data(cls, data: List[Dict], expected_type: str) -> List[str]:
        """Валидация данных для импорта"""
        errors = []
        
        if not data:
            errors.append("Нет данных для импорта")
            return errors
        
        if expected_type == 'companies':
            for i, item in enumerate(data):
                item_errors = cls.validate_company_data(item)
                if item_errors:
                    errors.append(f"Строка {i+1}: {', '.join(item_errors)}")
        
        elif expected_type == 'plans':
            for i, item in enumerate(data):
                item_errors = cls.validate_plan_data(item)
                if item_errors:
                    errors.append(f"Строка {i+1}: {', '.join(item_errors)}")
        
        elif expected_type == 'tasks':
            for i, item in enumerate(data):
                item_errors = cls.validate_task_data(item)
                if item_errors:
                    errors.append(f"Строка {i+1}: {', '.join(item_errors)}")
        
        return errors
    
    @classmethod
    def sanitize_input(cls, value: Any, value_type: str) -> Any:
        """Очистка входных данных"""
        if value is None:
            return None
        
        if value_type == 'string':
            if not isinstance(value, str):
                value = str(value)
            # Удаляем опасные символы
            return re.sub(r'[<>"\'%;()&+]', '', value)
        
        elif value_type == 'number':
            try:
                return float(value)
            except (TypeError, ValueError):
                return 0
        
        elif value_type == 'integer':
            try:
                return int(float(value))
            except (TypeError, ValueError):
                return 0
        
        elif value_type == 'boolean':
            if isinstance(value, bool):
                return value
            if isinstance(value, str):
                return value.lower() in ['true', 'yes', '1', 'on']
            return bool(value)
        
        return value