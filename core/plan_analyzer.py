"""
Анализатор план-факт отклонений с AI-подсказками
6 ключевых метрик SaaS: Churn, MRR, LTV, CAC, LTV/CAC Ratio, Customers
"""

from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, timedelta
from dataclasses import dataclass, field, asdict
import pandas as pd
import numpy as np
import uuid
import logging

from intelligence.navigator import GigaChatNavigator
from data.repository import Repository
from config.constants import StartupStage, STAGE_THRESHOLDS

# Добавляем импорт парсера для возможного прямого использования
try:
    from utils.gigachat_json_parser import parse_gigachat_json, DEFAULT_GIGACHAT_SCHEMA
    PARSER_AVAILABLE = True
except ImportError:
    PARSER_AVAILABLE = False
    def parse_gigachat_json(text, *args, **kwargs):
        return {"error": "Parser not available", "raw_text": text[:200] if text else ""}

# Настройка логирования
logger = logging.getLogger(__name__)


@dataclass
class PlanFactDeviation:
    """Отклонение план-факт"""
    metric: str
    metric_name_ru: str
    planned: float
    actual: float
    deviation_abs: float
    deviation_pct: float
    severity: str  # 'critical', 'warning', 'good'
    trend: str  # 'improving', 'worsening', 'stable'
    recommendation: str = ""
    unit: str = ""  # '$', '%', 'x', ''


@dataclass
class PlanAdjustment:
    """Корректировка плана"""
    id: str
    plan_id: str
    company_id: str
    date: datetime
    previous_targets: Dict[str, float]
    new_targets: Dict[str, float]
    reason: str  # 'ai_suggestion', 'manual', 'auto'
    applied: bool
    deviations: List[Dict] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class EducationalContent:
    """Обучающий контент по метрикам"""
    key_concepts: List[Dict] = field(default_factory=list)
    practical_tips: List[str] = field(default_factory=list)
    resources: List[Dict] = field(default_factory=list)


@dataclass
class PeriodAnalysis:
    """Результат анализа за период"""
    period: str  # 'day', 'week', 'month', 'quarter', 'year'
    start_date: datetime
    end_date: datetime
    deviations: List[PlanFactDeviation]
    summary: str
    ai_advice: str
    suggested_adjustments: Dict[str, float]
    educational_content: Optional[EducationalContent] = None
    analysis_id: str = field(default_factory=lambda: str(uuid.uuid4()))


class PlanFactAnalyzer:
    """Анализатор план-факт с AI для 6 ключевых метрик SaaS"""
    
    # 6 ключевых метрик SaaS
    KEY_METRICS = {
        'churn': {'name': 'Churn Rate', 'unit': '%', 'higher_is_better': False},
        'mrr': {'name': 'MRR', 'unit': '$', 'higher_is_better': True},
        'ltv': {'name': 'LTV', 'unit': '$', 'higher_is_better': True},
        'cac': {'name': 'CAC', 'unit': '$', 'higher_is_better': False},
        'ltv_cac_ratio': {'name': 'LTV/CAC Ratio', 'unit': 'x', 'higher_is_better': True},
        'customers': {'name': 'Customers', 'unit': '', 'higher_is_better': True}
    }
    
    # Обучающий контент по метрикам
    EDUCATIONAL_CONTENT = {
        'churn': {
            'name': 'Churn Rate',
            'explanation': 'Процент клиентов, которые перестали пользоваться продуктом за период. Высокий churn убивает бизнес быстрее всего.',
            'what_to_do': 'Анализируй причины ухода, улучшай онбординг, внедряй систему лояльности.',
            'resources': [
                {'title': 'Как снизить отток клиентов', 'author': 'Lincoln Murphy', 'type': 'blog'},
                {'title': 'Customer Success: Как удерживать клиентов', 'type': 'book'}
            ]
        },
        'mrr': {
            'name': 'MRR',
            'explanation': 'Monthly Recurring Revenue - ежемесячный повторяющийся доход. Главный показатель здоровья SaaS бизнеса.',
            'what_to_do': 'Фокусируйся на росте через удержание и апселлы существующих клиентов.',
            'resources': [
                {'title': 'SaaS Metrics Guide', 'author': 'David Skok', 'type': 'article'}
            ]
        },
        'ltv': {
            'name': 'LTV',
            'explanation': 'Lifetime Value - сколько денег принесет клиент за все время сотрудничества.',
            'what_to_do': 'Увеличивай LTV через улучшение продукта и кросс-продажи.',
            'resources': []
        },
        'cac': {
            'name': 'CAC',
            'explanation': 'Customer Acquisition Cost - сколько стоит привлечь одного клиента.',
            'what_to_do': 'Оптимизируй маркетинговые каналы, тестируй новые, считай эффективность.',
            'resources': []
        },
        'ltv_cac_ratio': {
            'name': 'LTV/CAC Ratio',
            'explanation': 'Соотношение LTV к CAC. Хороший бизнес должен иметь LTV/CAC > 3.',
            'what_to_do': 'Если меньше 3 - работай над удержанием или снижай CAC.',
            'resources': []
        },
        'customers': {
            'name': 'Customers',
            'explanation': 'Количество платящих клиентов. Показывает масштаб бизнеса.',
            'what_to_do': 'Расти через новые каналы и улучшение конверсии.',
            'resources': []
        }
    }
    
    def __init__(self, company_id: str):
        self.company_id = company_id
        self.repo = Repository()
        self.navigator = GigaChatNavigator(company_id)
        self.company_data = self.repo.load_company(company_id)
        self.history = self.repo.load_company_history(company_id)
        self.plans = self.repo.load_plans(company_id)
        self.adjustments = []  # Временное хранилище для корректировок
        
        logger.info(f"PlanFactAnalyzer инициализирован для компании {company_id}")
        logger.info(f"История: {len(self.history)} записей, Планов: {len(self.plans)}")
    
    def get_active_plan(self) -> Optional[Dict]:
        """Получение активного плана"""
        active = next((p for p in self.plans if p.get('status') == 'active'), None)
        logger.info(f"Активный план: {active.get('name') if active else 'None'}")
        return active
    
    def get_stage_plan_template(self, stage: str) -> Dict:
        """Получение шаблона плана для конкретной стадии"""
        templates = {
            "idea": {
                "raw_fields": [
                    {"name": "mrr", "label": "Целевой MRR ($)", "type": "float", "min": 0},
                    {"name": "customers", "label": "Целевое количество клиентов", "type": "int", "min": 0},
                    {"name": "interviews", "label": "Количество интервью", "type": "int", "min": 0}
                ],
                "channel_fields": None
            },
            "pre_seed": {
                "raw_fields": [
                    {"name": "mrr", "label": "Целевой MRR ($)", "type": "float", "min": 0},
                    {"name": "customers", "label": "Целевое количество клиентов", "type": "int", "min": 0},
                    {"name": "cac", "label": "Целевой CAC ($)", "type": "float", "min": 0},
                    {"name": "ltv", "label": "Целевой LTV ($)", "type": "float", "min": 0}
                ],
                "channel_fields": {
                    "fields": [
                        {"name": "name", "label": "Название канала", "type": "text"},
                        {"name": "budget", "label": "Бюджет ($)", "type": "float"},
                        {"name": "expected_customers", "label": "Ожидаемые клиенты", "type": "int"}
                    ]
                }
            },
            "seed": {
                "raw_fields": [
                    {"name": "mrr", "label": "Целевой MRR ($)", "type": "float", "min": 0},
                    {"name": "customers", "label": "Целевое количество клиентов", "type": "int", "min": 0},
                    {"name": "cac", "label": "Целевой CAC ($)", "type": "float", "min": 0},
                    {"name": "ltv", "label": "Целевой LTV ($)", "type": "float", "min": 0},
                    {"name": "churn", "label": "Целевой Churn (%)", "type": "float", "min": 0, "max": 100}
                ],
                "channel_fields": None
            },
            "series_a": {
                "raw_fields": [
                    {"name": "mrr", "label": "Целевой MRR ($)", "type": "float", "min": 0},
                    {"name": "customers", "label": "Целевое количество клиентов", "type": "int", "min": 0},
                    {"name": "cac", "label": "Целевой CAC ($)", "type": "float", "min": 0},
                    {"name": "ltv", "label": "Целевой LTV ($)", "type": "float", "min": 0},
                    {"name": "churn", "label": "Целевой Churn (%)", "type": "float", "min": 0, "max": 100},
                    {"name": "gross_margin", "label": "Gross Margin (%)", "type": "float", "min": 0, "max": 100}
                ],
                "channel_fields": None
            }
        }
        return templates.get(stage, templates["pre_seed"])
    
    def _get_nested_value(self, data: Dict, path: str) -> Optional[Any]:
        """Получение значения из вложенного словаря по пути"""
        if not data:
            return None
        
        parts = path.split('.')
        current = data
        
        for part in parts:
            if isinstance(current, dict) and part in current:
                current = current[part]
            else:
                return None
        
        return current
    
    def _extract_metric_value(self, raw_data: Dict, metric_key: str) -> Optional[float]:
        """Извлечение числового значения метрики из сырых данных"""
        if not raw_data:
            return None
        
        # Прямой поиск
        if metric_key in raw_data:
            val = raw_data.get(metric_key)
            if isinstance(val, (int, float)):
                logger.debug(f"Извлечено {metric_key} из прямого поиска: {val}")
                return float(val)
        
        # Поиск по специфичным путям для разных стадий
        paths_map = {
            'mrr': [
                'mrr.current_mrr',
                'mrr',
                'current_mrr'
            ],
            'customers': [
                'customers.total_paying_customers',
                'sales_fact.total_customers',
                'customers',
                'total_paying_customers',
                'total_customers'
            ],
            'cac': [
                'cac',
                'marketing_budget.planned_cac',
                'planned_cac',
                'marketing_fact.total_ad_spent'
            ],
            'ltv': [
                'ltv',
                'ltv_calculation.ltv'
            ],
            'churn': [
                'churn',
                'churn_rate',
                'retention_data.churn_rate'
            ],
            'ltv_cac_ratio': [
                'ltv_cac_ratio',
                'metrics.ltv_cac_ratio'
            ]
        }
        
        paths = paths_map.get(metric_key, [metric_key])
        
        for path in paths:
            val = self._get_nested_value(raw_data, path)
            if val is not None:
                if isinstance(val, (int, float)):
                    logger.debug(f"Извлечено {metric_key} из пути {path}: {val}")
                    return float(val)
                # Если это строка, пытаемся конвертировать
                if isinstance(val, str):
                    try:
                        float_val = float(val)
                        logger.debug(f"Извлечено {metric_key} из строки {path}: {float_val}")
                        return float_val
                    except ValueError:
                        pass
        
        logger.debug(f"Не удалось извлечь {metric_key} из данных")
        return None
    
    def _find_metric_for_field(self, field_path: str, stage: str) -> Dict:
        """Поиск метрики по полю"""
        # Пытаемся найти в KEY_METRICS
        for key, info in self.KEY_METRICS.items():
            if key in field_path:
                return info
        
        # Если не нашли, возвращаем общую информацию
        return {'name': field_path.split('.')[-1].replace('_', ' ').title(), 'unit': ''}
    
    def record_actual_metrics(self, raw_data: Dict, period: str, notes: str = "") -> bool:
        """
        Запись фактических метрик за период
        
        Args:
            raw_data: Сырые данные из формы
            period: Период ('day', 'week', 'month', 'quarter')
            notes: Примечания
        
        Returns:
            True если успешно
        """
        logger.info(f"Запись фактических метрик для компании {self.company_id}, период: {period}")
        logger.debug(f"Сырые данные: {raw_data}")
        
        # Создаем запись с правильной структурой
        entry = {
            'date': datetime.now().isoformat(),
            'period': period,
            'raw_data': raw_data,  # Сохраняем сырые данные
            'notes': notes,
            'recorded_by': 'user'
        }
        
        # Добавляем также вычисленные метрики для удобства
        # Извлекаем ключевые метрики из raw_data
        extracted_metrics = {}
        for metric_key in self.KEY_METRICS.keys():
            value = self._extract_metric_value(raw_data, metric_key)
            if value is not None:
                entry[metric_key] = value
                extracted_metrics[metric_key] = value
        
        logger.info(f"Извлеченные метрики: {extracted_metrics}")
        
        self.repo.add_history_entry(self.company_id, entry)
        
        # Обновляем историю
        self.history = self.repo.load_company_history(self.company_id)
        logger.info(f"История обновлена, теперь {len(self.history)} записей")
        
        # Автоматический анализ после записи
        analysis = self.analyze_last_entry()
        if analysis:
            logger.info("Анализ последней записи выполнен успешно")
        else:
            logger.warning("Не удалось выполнить анализ последней записи")
        
        return True
    
    def analyze_last_entry(self) -> Optional[PeriodAnalysis]:
        """Анализ последней записи"""
        logger.info("Начало analyze_last_entry")
        
        if not self.history or len(self.history) < 1:
            logger.warning(f"Недостаточно истории для анализа: {len(self.history) if self.history else 0} записей")
            return None
        
        last_entry = self.history[-1]
        logger.debug(f"Последняя запись от {last_entry.get('date')}")
        
        active_plan = self.get_active_plan()
        
        if not active_plan:
            logger.warning("Нет активного плана для анализа")
            return None
        
        logger.info(f"Активный план: {active_plan.get('name')}")
        
        deviations = self._calculate_deviations(last_entry, active_plan)
        logger.info(f"Рассчитано отклонений: {len(deviations)}")
        
        summary = self._generate_summary(deviations)
        ai_advice = self._get_ai_advice(deviations, last_entry)
        logger.info(f"AI совет получен, длина: {len(ai_advice) if ai_advice else 0}")
        
        adjustments = self._suggest_adjustments(deviations, active_plan)
        educational_content = self._generate_educational_content(deviations)
        
        period = last_entry.get('period', 'month')
        start_date = datetime.fromisoformat(self.history[-2]['date']) if len(self.history) >= 2 else datetime.now() - timedelta(days=30)
        end_date = datetime.now()
        
        analysis = PeriodAnalysis(
            period=period,
            start_date=start_date,
            end_date=end_date,
            deviations=deviations,
            summary=summary,
            ai_advice=ai_advice,
            suggested_adjustments=adjustments,
            educational_content=educational_content
        )
        
        # Сохраняем анализ в историю AI советов
        self._save_analysis(analysis)
        logger.info(f"Анализ сохранен, ID: {analysis.analysis_id}")
        
        return analysis
    
    def _calculate_deviations(self, actual: Dict, plan: Dict) -> List[PlanFactDeviation]:
        """Расчет отклонений для 6 ключевых метрик"""
        deviations = []
        targets = plan.get('targets', {})
        raw_data = actual.get('raw_data', {})
        
        logger.debug(f"Расчет отклонений. Цели: {targets}")
        
        for metric_key, metric_info in self.KEY_METRICS.items():
            # Извлекаем фактическое значение
            actual_value = self._extract_metric_value(raw_data, metric_key)
            
            # Если не нашли в raw_data, пробуем в самом actual
            if actual_value is None and metric_key in actual:
                val = actual.get(metric_key)
                if isinstance(val, (int, float)):
                    actual_value = float(val)
                    logger.debug(f"Значение {metric_key} взято из actual: {actual_value}")
            
            # Если все еще None, пропускаем
            if actual_value is None:
                logger.debug(f"Метрика {metric_key} не найдена, пропускаем")
                continue
            
            planned = targets.get(metric_key, 0)
            logger.debug(f"Метрика {metric_key}: факт={actual_value}, план={planned}")
            
            if planned == 0:
                deviation_abs = actual_value
                deviation_pct = 100 if actual_value > 0 else 0
            else:
                deviation_abs = actual_value - planned
                deviation_pct = (deviation_abs / planned) * 100
            
            # Определяем severity (с учетом higher_is_better)
            higher_is_better = metric_info['higher_is_better']
            
            if higher_is_better:
                if deviation_pct < -20:
                    severity = 'critical'
                elif deviation_pct < -10:
                    severity = 'warning'
                elif deviation_pct > 20:
                    severity = 'good'  # Перевыполнение плана
                else:
                    severity = 'good'
            else:
                # Для метрик где меньше = лучше (churn, cac)
                if deviation_pct > 20:
                    severity = 'critical'
                elif deviation_pct > 10:
                    severity = 'warning'
                elif deviation_pct < -20:
                    severity = 'good'  # Лучше плана
                else:
                    severity = 'good'
            
            # Определяем тренд
            trend = self._calculate_trend(metric_key, actual_value)
            
            deviation = PlanFactDeviation(
                metric=metric_key,
                metric_name_ru=metric_info['name'],
                planned=planned,
                actual=actual_value,
                deviation_abs=deviation_abs,
                deviation_pct=deviation_pct,
                severity=severity,
                trend=trend,
                unit=metric_info['unit']
            )
            deviations.append(deviation)
            logger.debug(f"Отклонение: {metric_key}, {deviation_pct:+.1f}%, severity={severity}, trend={trend}")
        
        return deviations
    
    def _calculate_trend(self, metric: str, current_value: float) -> str:
        """Расчет тренда метрики на основе последних 3 записей"""
        if len(self.history) < 3:
            return 'stable'
        
        # Извлекаем значения метрики из истории
        values = []
        for h in self.history[-3:]:
            raw_data = h.get('raw_data', {})
            val = self._extract_metric_value(raw_data, metric)
            if val is not None:
                values.append(val)
        
        if len(values) < 2:
            return 'stable'
        
        # Линейная регрессия для определения тренда
        x = np.arange(len(values))
        z = np.polyfit(x, values, 1)
        
        slope = z[0]
        avg_value = np.mean(values)
        
        if avg_value == 0:
            return 'stable'
        
        relative_slope = slope / avg_value
        
        if relative_slope > 0.05:
            trend = 'improving'
        elif relative_slope < -0.05:
            trend = 'worsening'
        else:
            trend = 'stable'
        
        logger.debug(f"Тренд для {metric}: {trend} (slope={relative_slope:.3f})")
        return trend
    
    def _generate_summary(self, deviations: List[PlanFactDeviation]) -> str:
        """Генерация краткого summary"""
        critical = [d for d in deviations if d.severity == 'critical']
        warning = [d for d in deviations if d.severity == 'warning']
        good = [d for d in deviations if d.severity == 'good']
        
        summary = f"📊 **План-факт анализ**\n\n"
        
        if critical:
            summary += f"🔴 **Критические отклонения ({len(critical)}):**\n"
            for d in critical:
                arrow = "↑" if d.deviation_pct > 0 else "↓"
                summary += f"  • {d.metric_name_ru}: план {d.planned:.0f}{d.unit}, факт {d.actual:.0f}{d.unit} ({arrow} {abs(d.deviation_pct):.1f}%)\n"
        
        if warning:
            summary += f"\n🟡 **Требуют внимания ({len(warning)}):**\n"
            for d in warning:
                summary += f"  • {d.metric_name_ru}: {d.deviation_pct:+.1f}% от плана\n"
        
        if good:
            summary += f"\n🟢 **В норме ({len(good)}):**\n"
            for d in good[:3]:  # Показываем только первые 3
                summary += f"  • {d.metric_name_ru}: {d.actual:.0f}{d.unit} (план {d.planned:.0f}{d.unit})\n"
        
        return summary
    
    def _generate_educational_content(self, deviations: List[PlanFactDeviation]) -> EducationalContent:
        """Генерация обучающего контента на основе отклонений"""
        critical_metrics = [d.metric for d in deviations if d.severity == 'critical']
        
        key_concepts = []
        for metric in critical_metrics[:3]:  # Ограничиваем тремя метриками
            if metric in self.EDUCATIONAL_CONTENT:
                info = self.EDUCATIONAL_CONTENT[metric]
                key_concepts.append({
                    'metric': info['name'],
                    'explanation': info['explanation'],
                    'what_to_do': info['what_to_do']
                })
        
        practical_tips = [
            "Всегда считай unit-экономику прежде чем масштабироваться",
            "Лучше 100 любящих клиентов, чем 1000 случайных",
            "Churn - главный враг. Если он высокий - стопори всё и чини",
            "Рост за счет удержания дешевле, чем за счет привлечения"
        ]
        
        resources = []
        for metric in critical_metrics[:2]:
            if metric in self.EDUCATIONAL_CONTENT:
                resources.extend(self.EDUCATIONAL_CONTENT[metric].get('resources', []))
        
        return EducationalContent(
            key_concepts=key_concepts,
            practical_tips=practical_tips,
            resources=resources
        )
    
    def _get_ai_advice(self, deviations: List[PlanFactDeviation], actual: Dict) -> str:
        """Получение AI-совета по отклонениям"""
        critical_devs = [d for d in deviations if d.severity == 'critical']
        warning_devs = [d for d in deviations if d.severity == 'warning']
        
        logger.info(f"Получение AI-совета: критических={len(critical_devs)}, предупреждений={len(warning_devs)}")
        
        # ВСЕГДА отправляем запрос к GigaChat, даже если нет отклонений
        # Формируем информацию об отклонениях для промпта
        deviations_text = ""
        if critical_devs or warning_devs:
            if critical_devs:
                deviations_text += "КРИТИЧЕСКИЕ ОТКЛОНЕНИЯ:\n"
                for d in critical_devs:
                    deviations_text += f"- {d.metric_name_ru}: план {d.planned:.0f}{d.unit}, факт {d.actual:.0f}{d.unit}, отклонение {d.deviation_pct:+.1f}%, тренд {self._translate_trend(d.trend)}\n"
            
            if warning_devs:
                deviations_text += "\nПРЕДУПРЕЖДЕНИЯ:\n"
                for d in warning_devs:
                    deviations_text += f"- {d.metric_name_ru}: план {d.planned:.0f}{d.unit}, факт {d.actual:.0f}{d.unit}, отклонение {d.deviation_pct:+.1f}%, тренд {self._translate_trend(d.trend)}\n"
        else:
            deviations_text = "Все ключевые метрики в рамках плана. Отклонений нет."
        
        logger.debug(f"Текст отклонений для промпта:\n{deviations_text}")
        
        # Формируем промпт для GigaChat
        prompt = f"""
Ты - опытный бизнесмен и ментор стартапов с 20-летним опытом в SaaS.

Проанализируй ситуацию в стартапе по 6 ключевым метрикам SaaS:

{deviations_text}

Дай конкретные рекомендации в формате обычного текста (не JSON):
1. Что делать с текущей ситуацией? (конкретные действия)
2. Какие метрики требуют внимания в первую очередь?
3. Какие действия предпринять для улучшения ситуации?

Ответ дай на русском языке, как опытный наставник - честно, прямо, но поддерживающе.
"""
        
        logger.info(f"Отправка промпта в GigaChat (длина: {len(prompt)} символов)")
        
        ai_response = self.navigator._make_gigachat_request(prompt)
        
        logger.info(f"Получен ответ от GigaChat, тип: {type(ai_response)}")
        
        # Обработка ответа
        if ai_response is not None:
            if isinstance(ai_response, str):
                logger.info(f"✅ Ответ - строка, длина: {len(ai_response)} символов")
                logger.debug(f"Ответ (первые 200 символов): {ai_response[:200]}...")
                return ai_response
            elif isinstance(ai_response, dict):
                logger.info(f"Ответ - словарь, ключи: {list(ai_response.keys())}")
                # Проверяем стандартные поля
                if 'content' in ai_response and isinstance(ai_response['content'], str):
                    logger.info("Извлечен content из ответа")
                    return ai_response['content']
                elif 'executive_summary' in ai_response and isinstance(ai_response['executive_summary'], str):
                    logger.info("Извлечен executive_summary из ответа")
                    return ai_response['executive_summary']
                elif 'answer' in ai_response and isinstance(ai_response['answer'], str):
                    logger.info("Извлечен answer из ответа")
                    return ai_response['answer']
                elif 'text' in ai_response and isinstance(ai_response['text'], str):
                    logger.info("Извлечен text из ответа")
                    return ai_response['text']
                # Если ничего не нашли, возвращаем строковое представление
                logger.warning("Не найдены стандартные поля, возвращаем str(ai_response)")
                return str(ai_response)
            else:
                logger.warning(f"Неожиданный тип ответа: {type(ai_response)}, возвращаем str()")
                return str(ai_response)
        
        logger.warning("Ответ от GigaChat отсутствует (None), используем fallback")
        return self._get_fallback_advice(deviations)
    
    def _format_deviations_for_prompt(self, deviations: List[PlanFactDeviation]) -> str:
        """Форматирование отклонений для промпта"""
        if not deviations:
            return "Нет отклонений"
        
        lines = []
        for d in deviations:
            higher_better = self.KEY_METRICS[d.metric]['higher_is_better']
            good_direction = "хорошо" if (d.deviation_pct > 0 and higher_better) or (d.deviation_pct < 0 and not higher_better) else "плохо"
            
            lines.append(
                f"- {d.metric_name_ru}: план {d.planned:.0f}{d.unit}, "
                f"факт {d.actual:.0f}{d.unit}, "
                f"отклонение {d.deviation_pct:+.1f}% ({good_direction}), "
                f"тренд {self._translate_trend(d.trend)}"
            )
        
        return "\n".join(lines)
    
    def _format_metrics_for_prompt(self, actual: Dict) -> str:
        """Форматирование всех метрик для промпта"""
        lines = []
        raw_data = actual.get('raw_data', {})
        
        for key, info in self.KEY_METRICS.items():
            value = self._extract_metric_value(raw_data, key)
            
            if value is not None:
                lines.append(f"- {info['name']}: {value:.1f}{info['unit']}")
        
        return "\n".join(lines)
    
    def _translate_trend(self, trend: str) -> str:
        """Перевод тренда на русский"""
        trends = {
            'improving': 'улучшается',
            'worsening': 'ухудшается',
            'stable': 'стабильный'
        }
        return trends.get(trend, trend)
    
    def _get_fallback_advice(self, deviations: List[PlanFactDeviation]) -> str:
        """Запасной вариант совета (без API)"""
        logger.info("Используется fallback совет")
        critical = [d for d in deviations if d.severity == 'critical']
        
        advice = "📋 **Рекомендации по улучшению:**\n\n"
        
        for dev in critical:
            if dev.metric == 'churn':
                advice += f"🔴 **Churn {dev.deviation_pct:+.1f}% от плана**\n"
                advice += "   • Проведите интервью с ушедшими клиентами\n"
                advice += "   • Улучшите онбординг новых пользователей\n"
                advice += "   • Внедрите программу лояльности\n\n"
            
            elif dev.metric == 'cac':
                advice += f"🔴 **CAC {dev.deviation_pct:+.1f}% от плана**\n"
                advice += "   • Проанализируйте эффективность каналов\n"
                advice += "   • Сократите неэффективные каналы\n"
                advice += "   • Усильте контент-маркетинг\n\n"
            
            elif dev.metric == 'mrr':
                advice += f"🔴 **MRR {dev.deviation_pct:+.1f}% от плана**\n"
                advice += "   • Активизируйте продажи существующим клиентам\n"
                advice += "   • Запустите апселл-кампанию\n"
                advice += "   • Увеличьте активность в соцсетях\n\n"
        
        return advice
    
    def _suggest_adjustments(self, deviations: List[PlanFactDeviation], plan: Dict) -> Dict[str, float]:
        """Предложение корректировок плана"""
        adjustments = {}
        targets = plan.get('targets', {}).copy()
        
        # Если есть систематические отклонения (3+ периодов)
        if len(self.history) >= 3:
            for dev in deviations:
                if dev.severity in ['critical', 'warning'] and abs(dev.deviation_pct) > 15:
                    # Проверяем тренд за последние 3 периода
                    values = []
                    for h in self.history[-3:]:
                        raw_data = h.get('raw_data', {})
                        val = self._extract_metric_value(raw_data, dev.metric)
                        if val is not None:
                            values.append(val)
                    
                    if len(values) >= 3:
                        # Если значения стабильно отличаются от плана
                        avg_dev = np.mean([(v - targets.get(dev.metric, 0)) / targets.get(dev.metric, 1) * 100 
                                          for v in values if targets.get(dev.metric, 0) > 0])
                        
                        if abs(avg_dev) > 15:
                            # Предлагаем скорректировать план на основе среднего
                            new_target = np.mean(values) * 1.05  # +5% к среднему
                            adjustments[dev.metric] = round(new_target, -2 if dev.metric in ['mrr', 'ltv', 'cac'] else -1)
                            logger.info(f"Предложена корректировка {dev.metric}: {new_target:.0f}")
        
        return adjustments
    
    def _save_analysis(self, analysis: PeriodAnalysis):
        """Сохранение анализа в историю"""
        advice = {
            'id': analysis.analysis_id,
            'company_id': self.company_id,
            'date': datetime.now().isoformat(),
            'category': 'plan_fact_analysis',
            'title': f"План-факт анализ за {analysis.period}",
            'content': analysis.ai_advice,
            'metadata': {
                'summary': analysis.summary,
                'deviations': [asdict(d) for d in analysis.deviations],
                'suggested_adjustments': analysis.suggested_adjustments,
                'educational_content': asdict(analysis.educational_content) if analysis.educational_content else None
            }
        }
        
        self.repo.add_advice(self.company_id, advice)
        logger.info(f"Анализ сохранен в репозиторий, ID: {analysis.analysis_id}")
    
    def apply_adjustments(self, adjustments: Dict[str, float], reason: str = 'user_accepted') -> bool:
        """
        Применение корректировок к плану
        
        Args:
            adjustments: Словарь с корректировками
            reason: Причина ('ai_suggestion', 'user_accepted', 'manual')
        
        Returns:
            True если успешно
        """
        logger.info(f"apply_adjustments called with adjustments: {adjustments}, reason: {reason}")
        
        active_plan = self.get_active_plan()
        if not active_plan:
            logger.warning("Нет активного плана для применения корректировок")
            return False
        
        plan_id = active_plan['id']
        old_targets = active_plan.get('targets', {}).copy()
        new_targets = old_targets.copy()
        
        logger.info(f"Применение корректировок к плану {plan_id}")
        logger.info(f"Корректировки: {adjustments}")
        logger.info(f"Текущие цели: {old_targets}")
        
        # Применяем корректировки
        for metric, new_value in adjustments.items():
            new_targets[metric] = new_value
        
        logger.info(f"Новые цели: {new_targets}")
        
        # Сохраняем историю корректировки (в память)
        adjustment = PlanAdjustment(
            id=str(uuid.uuid4()),
            plan_id=plan_id,
            company_id=self.company_id,
            date=datetime.now(),
            previous_targets=old_targets,
            new_targets=new_targets,
            reason=reason,
            applied=True
        )
        
        self.adjustments.append(adjustment)
        
        # Обновляем план в репозитории
        try:
            from core.engine import StartupEngine
            engine = StartupEngine()
            
            # Важно: загружаем текущую компанию
            engine.current_company_id = self.company_id
            engine.load_company(self.company_id)
            
            # Обновляем план
            success = engine.update_plan(plan_id, targets=new_targets)
            
            if success:
                logger.info(f"План {plan_id} успешно обновлен")
                # Перезагружаем планы из репозитория
                self.plans = self.repo.load_plans(self.company_id)
                logger.info(f"Планы перезагружены, найдено {len(self.plans)} планов")
                return True
            else:
                logger.error(f"Не удалось обновить план {plan_id}")
                return False
                
        except Exception as e:
            logger.error(f"Ошибка при обновлении плана: {e}", exc_info=True)
            return False
    
    def get_adjustments_history(self) -> List[Dict]:
        """Получение истории корректировок планов"""
        return [asdict(adj) for adj in self.adjustments[-10:]]  # Последние 10 корректировок
    
    def get_metrics_definition(self) -> Dict:
        """Получение описания 6 ключевых метрик"""
        return self.KEY_METRICS