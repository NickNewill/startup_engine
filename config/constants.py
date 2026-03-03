"""
Константы приложения
Полная поддержка всех стадий стартапа (без public)
"""

from enum import Enum
from typing import Dict, List, Optional


class StartupStage(str, Enum):
    """Все стадии развития стартапа"""
    IDEA = "idea"                    # Идея, нет продукта
    PRE_SEED = "pre_seed"            # Прототип, первые клиенты
    SEED = "seed"                    # Продукт на рынке, ищем product-market fit
    SERIES_A = "series_a"            # Масштабирование
    SERIES_B = "series_b"            # Быстрый рост
    SERIES_C = "series_c"            # Зрелый бизнес
    SERIES_D = "series_d"            # Pre-IPO
    
    @classmethod
    def get_stage_description(cls, stage: str) -> str:
        """Получение описания стадии"""
        descriptions = {
            "idea": "💡 Идея: проверка гипотез, поиск первых клиентов, MVP в разработке",
            "pre_seed": "🚀 Pre-seed: первые продажи, MRR до $10k, поиск product-market fit",
            "seed": "🌱 Seed: product-market fit, MRR $10k-$100k, подготовка к масштабированию",
            "series_a": "📈 Series A: масштабирование, MRR $100k-$500k, построение отделов",
            "series_b": "⚡ Series B: быстрый рост, MRR $500k-$2M, международная экспансия",
            "series_c": "🏢 Series C: зрелый бизнес, MRR $2M-$10M, подготовка к IPO",
            "series_d": "💎 Series D: pre-IPO, MRR > $10M, корпоративное управление"
        }
        return descriptions.get(stage, stage)
    
    @classmethod
    def get_next_stage(cls, stage: str) -> str:
        """Получение следующей стадии"""
        stages = list(cls.__members__.values())
        current_index = [s.value for s in stages].index(stage)
        if current_index < len(stages) - 1:
            return stages[current_index + 1].value
        return stage
    
    @classmethod
    def get_metrics_for_stage(cls, stage: str) -> Dict:
        """Получение рекомендуемых метрик для стадии"""
        metrics = {
            "idea": {
                "focus": ["Гипотезы", "Проблема клиента", "Решение", "Интервью"],
                "key_questions": [
                    "Какую проблему решаем?",
                    "Кто наш клиент?",
                    "Готовы ли платить?",
                    "Какой канал коммуникации?"
                ],
                "required_fields": ["product", "market_hypothesis", "marketing_budget"],
                "metrics_to_calculate": ["margin", "ltv_projected", "max_allowed_cac"]
            },
            "pre_seed": {
                "focus": ["Первые продажи", "CAC", "LTV", "Конверсия из триала"],
                "key_questions": [
                    "Есть ли повторные продажи?",
                    "Как находим клиентов?",
                    "Сколько готовы платить?",
                    "Почему уходят?"
                ],
                "required_fields": ["sales_fact", "leads_fact", "marketing_fact"],
                "metrics_to_calculate": ["cr", "cac_by_channel", "payback_period"]
            },
            "seed": {
                "focus": ["Product-market fit", "Retention", "NPS", "LTV/CAC"],
                "key_questions": [
                    "Почему клиенты остаются?",
                    "Как масштабировать?",
                    "Какая unit-экономика?",
                    "Готовы ли к Series A?"
                ],
                "required_fields": ["mrr", "customers", "retention_data", "costs"],
                "metrics_to_calculate": ["churn", "ltv_actual", "arpu", "cac_payback"]
            },
            "series_a": {
                "focus": ["Масштабирование", "Команда", "Процессы", "Gross margin"],
                "key_questions": [
                    "Как ускорить рост?",
                    "Как построить отделы?",
                    "Как выйти на новые рынки?",
                    "Какая эффективность?"
                ],
                "required_fields": ["integrations", "cohort_ltv", "funnel_data", "gross_margin", "by_channel_data"],
                "metrics_to_calculate": ["cohort_ltv", "cpa_funnel", "roi_by_channel"]
            },
            "series_b": {
                "focus": ["Быстрый рост", "Международная экспансия", "M&A", "Unit-экономика"],
                "key_questions": [
                    "Как захватить рынок?",
                    "Какие новые продукты?",
                    "Кого купить?",
                    "Как оптимизировать?"
                ],
                "required_fields": ["segmentation", "virality", "unit_costs_detailed", "upsell_data", "ltv_cac_by_segment"],
                "metrics_to_calculate": ["ltv_cac_by_segment", "virality_impact", "upsell_impact"]
            },
            "series_c": {
                "focus": ["Зрелость", "Прибыльность", "Устойчивость", "IPO readiness"],
                "key_questions": [
                    "Как оптимизировать операции?",
                    "Как выйти на IPO?",
                    "Как защитить рынок?",
                    "Какая стратегия?"
                ],
                "required_fields": ["predictive_models", "long_term_data", "attribution", "business_lines"],
                "metrics_to_calculate": ["npv", "survival_rates", "cash_flow_impact"]
            },
            "series_d": {
                "focus": ["Pre-IPO", "Корпоративное управление", "Комплаенс"],
                "key_questions": [
                    "Готова ли компания к IPO?",
                    "Какая оценка?",
                    "Кто инвесторы?",
                    "Какие риски?"
                ],
                "required_fields": ["audit", "historical_data", "npv_calculation", "benchmarking", "valuation_metrics"],
                "metrics_to_calculate": ["valuation_metrics", "benchmark_analysis", "audit_readiness"]
            }
        }
        return metrics.get(stage, metrics["pre_seed"])


class TaskPriority(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class TaskStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    BLOCKED = "blocked"
    REVIEW = "review"


class TaskCategory(str, Enum):
    CAC = "cac"
    CHURN = "churn"
    RUNWAY = "runway"
    GROWTH = "growth"
    PRODUCT = "product"
    MARKETING = "marketing"
    SALES = "sales"
    FUNDRAISING = "fundraising"
    TEAM = "team"
    OPERATIONS = "operations"
    LEGAL = "legal"
    COMPLIANCE = "compliance"
    INTERNATIONAL = "international"
    M_AND_A = "m_and_a"
    IPO = "ipo"
    GENERAL = "general"


class AIAdviceCategory(str, Enum):
    WARNING = "warning"
    OPPORTUNITY = "opportunity"
    INSIGHT = "insight"
    RECOMMENDATION = "recommendation"
    PREDICTION = "prediction"
    EDUCATIONAL = "educational"  # Для обучающих советов


# Ключевые метрики для всех стадий
KEY_METRICS = [
    "mrr",
    "arr",
    "cac",
    "ltv",
    "churn",
    "runway",
    "growth_rate",
    "customers",
    "arpu",
    "gross_margin",
    "burn_rate",
    "payback_period",
    "ltv_cac_ratio",
    "nps",
    "ebitda",
    "cash_flow"
]

# Пороговые значения в зависимости от стадии
STAGE_THRESHOLDS = {
    "idea": {
        "margin": {"good": 50, "warning": 30, "critical": 20},
        "runway": {"good": 12, "warning": 6, "critical": 3},
        "max_allowed_cac": {"good": 100, "warning": 200, "critical": 300}
    },
    "pre_seed": {
        "cr": {"good": 5, "warning": 3, "critical": 1},
        "runway": {"good": 12, "warning": 6, "critical": 3},
        "cac": {"good": 300, "warning": 500, "critical": 800},
        "payback_period": {"good": 3, "warning": 6, "critical": 12}
    },
    "seed": {
        "churn": {"good": 0.03, "warning": 0.05, "critical": 0.10},
        "runway": {"good": 18, "warning": 9, "critical": 6},
        "ltv_cac_ratio": {"good": 3.0, "warning": 2.0, "critical": 1.0},
        "gross_margin": {"good": 70, "warning": 50, "critical": 30}
    },
    "series_a": {
        "churn": {"good": 0.02, "warning": 0.03, "critical": 0.05},
        "runway": {"good": 24, "warning": 12, "critical": 6},
        "ltv_cac_ratio": {"good": 3.5, "warning": 2.5, "critical": 1.5},
        "roi_by_channel": {"good": 3.0, "warning": 2.0, "critical": 1.0}
    },
    "series_b": {
        "churn": {"good": 0.015, "warning": 0.02, "critical": 0.03},
        "runway": {"good": 36, "warning": 18, "critical": 12},
        "ltv_cac_ratio": {"good": 4.0, "warning": 3.0, "critical": 2.0},
        "virality_impact": {"good": 0.7, "warning": 0.4, "critical": 0.2}
    },
    "series_c": {
        "churn": {"good": 0.01, "warning": 0.015, "critical": 0.02},
        "runway": {"good": 48, "warning": 24, "critical": 12},
        "ltv_cac_ratio": {"good": 4.5, "warning": 3.5, "critical": 2.5},
        "npv": {"good": 3.0, "warning": 2.0, "critical": 1.0}
    },
    "series_d": {
        "churn": {"good": 0.008, "warning": 0.01, "critical": 0.015},
        "runway": {"good": 60, "warning": 30, "critical": 18},
        "ltv_cac_ratio": {"good": 5.0, "warning": 4.0, "critical": 3.0},
        "valuation_metrics": {"good": 8.0, "warning": 5.0, "critical": 3.0}
    }
}

# ⚠️ ВАЖНО: Эта строка обеспечивает обратную совместимость
THRESHOLDS = STAGE_THRESHOLDS

# Шаблоны для AI в зависимости от стадии
STAGE_AI_PROMPTS = {
    "idea": """
    Ты - опытный ментор стартапов. Помоги основателю на стадии идеи.
    
    КЛЮЧЕВЫЕ ПРИНЦИПЫ:
    1. Идея без валидации ничего не стоит
    2. Лучший способ проверить гипотезу - поговорить с клиентом
    3. Не пиши код, пока не поймешь, за что готовы платить
    
    Структурируй ответ как обучение:
    
    🎓 УРОК ДНЯ: [Ключевой принцип для стадии идеи]
    
    📋 АНАЛИЗ ТВОЕЙ СИТУАЦИИ:
    [Конкретный анализ предоставленных данных]
    
    💡 ИНСАЙТЫ:
    • [Инсайт 1 с объяснением "почему это важно"]
    • [Инсайт 2 с объяснением "почему это важно"]
    
    🎯 ПРАКТИЧЕСКИЕ ЗАДАНИЯ:
    • Задание 1 - [конкретные шаги]
    • Задание 2 - [конкретные шаги]
    
    📚 ЧТО ПОЧИТАТЬ/ИЗУЧИТЬ:
    [Ссылки на материалы или книги]
    
    Помни: ты не просто даешь советы, ты учишь мыслить как предприниматель.
    """,
    
    "pre_seed": """
    Ты - опытный ментор стартапов. Помоги основателю на pre-seed стадии.
    
    КЛЮЧЕВЫЕ ПРИНЦИПЫ:
    1. Продажи решают все - 10 платящих клиентов лучше 1000 лайков
    2. CAC должен быть ниже LTV хотя бы в 3 раза
    3. Ищи repeatable sales process
    
    Структурируй ответ как обучение:
    
    🎓 УРОК ДНЯ: [Ключевой принцип для pre-seed стадии]
    
    📊 АНАЛИЗ ТВОИХ МЕТРИК:
    [Подробный разбор предоставленных данных]
    
    🧠 ЧТО ГОВОРЯТ ЦИФРЫ:
    • [Метрика 1] - [что означает, хорошо/плохо, почему]
    • [Метрика 2] - [что означает, хорошо/плохо, почему]
    
    💡 ИНСАЙТЫ И ВЫВОДЫ:
    • [Инсайт 1 с объяснением]
    • [Инсайт 2 с объяснением]
    
    🎯 КОНКРЕТНЫЙ ПЛАН НА НЕДЕЛЮ:
    • [Задача 1 с приоритетом]
    • [Задача 2 с приоритетом]
    • [Задача 3 с приоритетом]
    
    📚 РЕКОМЕНДОВАННЫЕ МАТЕРИАЛЫ:
    [Книги/статьи/видео для углубленного изучения]
    """,
    
    "seed": """
    Ты - опытный ментор стартапов. Помоги основателю на seed стадии.
    
    КЛЮЧЕВЫЕ ПРИНЦИПЫ:
    1. Retention - главная метрика
    2. Product-market fit измеряется в возвращающихся клиентах
    3. Unit-экономика должна быть положительной
    
    Структурируй ответ как обучение:
    
    🎓 УРОК ДНЯ: [Ключевой принцип для seed стадии]
    
    📊 ДЕТАЛЬНЫЙ АНАЛИЗ МЕТРИК:
    
    1. УДЕРЖАНИЕ (RETENTION):
       [Анализ когорт и retention curves]
       [Что хорошо, что плохо, почему]
    
    2. ЮНИТ-ЭКОНОМИКА:
       • LTV = [значение] - [интерпретация]
       • CAC = [значение] - [интерпретация]
       • LTV/CAC = [значение] - [интерпретация]
       • Payback period = [значение] - [интерпретация]
    
    3. КАНАЛЫ ПРИВЛЕЧЕНИЯ:
       [Анализ эффективности каждого канала]
    
    💡 КЛЮЧЕВЫЕ ИНСАЙТЫ:
    • [Инсайт 1] - [почему это важно для роста]
    • [Инсайт 2] - [почему это важно для роста]
    
    🚀 СТРАТЕГИЯ РОСТА:
    [Конкретный план действий с обоснованием]
    
    ⚠️ ТИПИЧНЫЕ ОШИБКИ НА ЭТОЙ СТАДИИ:
    [Чего избегать и почему]
    
    📚 РЕКОМЕНДАЦИИ ДЛЯ РАЗВИТИЯ:
    [Материалы для углубленного понимания метрик]
    """,
    
    "series_a": """
    Ты - опытный ментор стартапов. Помоги основателю на Series A стадии.
    
    КЛЮЧЕВЫЕ ПРИНЦИПЫ:
    1. Масштабируй только то, что работает
    2. Строй процессы и отделы
    3. Инвесторы смотрят на эффективность
    
    Структурируй ответ как обучение:
    
    🎓 УРОК ДНЯ: [Ключевой принцип для Series A]
    
    📊 ДЕТАЛЬНЫЙ АНАЛИЗ МЕТРИК:
    
    1. КОГОРТНЫЙ LTV:
       [Анализ LTV по когортам]
       • Когорта 1: [значение] - [инсайт]
       • Когорта 2: [значение] - [инсайт]
       • Тренд: [улучшается/ухудшается] - [почему]
    
    2. ВОРОНКА ПРОДАЖ:
       • Конверсия посетитель → лид: [значение]%
       • Конверсия лид → клиент: [значение]%
       • CPA по этапам: [детализация]
    
    3. ЭФФЕКТИВНОСТЬ КАНАЛОВ:
       [Анализ ROI по каждому каналу с рекомендациями]
    
    💡 БИЗНЕС-ИНСАЙТЫ:
    • [Инсайт 1 с объяснением для масштабирования]
    • [Инсайт 2 с объяснением для масштабирования]
    
    🏗️ ПЛАН ПОСТРОЕНИЯ КОМАНДЫ:
    [Рекомендации по найму и структуре]
    
    💰 ПОДГОТОВКА К SERIES B:
    [Что нужно улучшить для следующего раунда]
    
    📚 ОБУЧАЮЩИЕ МАТЕРИАЛЫ:
    [Книги по масштабированию и управлению]
    """,
    
    "series_b": """
    Ты - опытный ментор стартапов. Помоги основателю на Series B стадии.
    
    КЛЮЧЕВЫЕ ПРИНЦИПЫ:
    1. Рост должен быть предсказуемым
    2. Сегментация - ключ к оптимизации
    3. Виральность может дать экспоненциальный рост
    
    Структурируй ответ как обучение:
    
    🎓 УРОК ДНЯ: [Ключевой принцип для Series B]
    
    📊 СЕГМЕНТНЫЙ АНАЛИЗ:
    
    1. B2B СЕГМЕНТ:
       • LTV/CAC: [значение]
       • Payback: [значение]
       • Churn: [значение]
       • [Рекомендации]
    
    2. B2C СЕГМЕНТ:
       • LTV/CAC: [значение]
       • Payback: [значение]
       • Churn: [значение]
       • [Рекомендации]
    
    3. РЕГИОНАЛЬНЫЙ АНАЛИЗ:
       [Сравнение регионов и возможности экспансии]
    
    📈 АНАЛИЗ ВИРАЛЬНОСТИ:
       • K-factor: [значение] - [интерпретация]
       • Органический трафик: [значение]% - [интерпретация]
       • NPS: [значение] - [интерпретация]
    
    💡 ОПТИМИЗАЦИЯ ЮНИТ-ЭКОНОМИКИ:
    [Детальный разбор затрат и возможностей]
    
    🎯 СТРАТЕГИЯ МЕЖДУНАРОДНОЙ ЭКСПАНСИИ:
    [План выхода на новые рынки]
    
    📚 РЕКОМЕНДОВАННЫЕ МАТЕРИАЛЫ:
    [Книги по масштабированию и международному росту]
    """,
    
    "series_c": """
    Ты - опытный ментор стартапов. Помоги основателю на Series C стадии.
    
    КЛЮЧЕВЫЕ ПРИНЦИПЫ:
    1. Предсказуемость важнее скорости
    2. Долгосрочная стоимость клиента - ключевая метрика
    3. Готовься к IPO заранее
    
    Структурируй ответ как обучение:
    
    🎓 УРОК ДНЯ: [Ключевой принцип для Series C]
    
    📊 ДОЛГОСРОЧНЫЙ АНАЛИЗ:
    
    1. SURVIVAL RATES (12-24-36 месяцев):
       • [Анализ с графиками]
       • [Прогноз на 5 лет]
    
    2. NPV КЛИЕНТА:
       • Ставка дисконтирования: [значение]%
       • NPV = [значение] - [интерпретация]
       • Влияние времени на стоимость
    
    3. БИЗНЕС-ЛАЙНЫ:
       [Анализ диверсификации бизнеса]
    
    🤖 ПРЕДИКТИВНЫЕ МОДЕЛИ:
       • Точность прогнозов: [значение]%
       • [Рекомендации по улучшению]
    
    💰 ФИНАНСОВОЕ МОДЕЛИРОВАНИЕ:
    [Детальный cash flow анализ]
    
    🎯 ПОДГОТОВКА К IPO:
    [Чек-лист и рекомендации]
    
    📚 ОБУЧАЮЩИЕ МАТЕРИАЛЫ:
    [Книги по финансовому моделированию и IPO]
    """,
    
    "series_d": """
    Ты - опытный ментор стартапов. Помоги основателю на Series D стадии.
    
    КЛЮЧЕВЫЕ ПРИНЦИПЫ:
    1. Прозрачность - основа доверия инвесторов
    2. Сравнение с публичными компаниями задает оценку
    3. Юнит-экономика определяет мультипликаторы
    
    Структурируй ответ как обучение:
    
    🎓 УРОК ДНЯ: [Ключевой принцип для Pre-IPO]
    
    📊 ДЕТАЛЬНЫЙ ФИНАНСОВЫЙ АНАЛИЗ:
    
    1. АУДИТ И КОМПЛАЕНС:
       • Статус: [готов/не готов]
       • [Что нужно улучшить]
    
    2. ИСТОРИЧЕСКИЕ ДАННЫЕ (5 лет):
       [Анализ трендов и стабильности]
    
    3. СРАВНЕНИЕ С ПУБЛИЧНЫМИ КОМПАНИЯМИ:
       • Компания А: LTV/CAC [значение], Churn [значение]
       • Компания Б: LTV/CAC [значение], Churn [значение]
       • Наша позиция: [анализ]
    
    💰 ВАЛЮАЦИЯ И МУЛЬТИПЛИКАТОРЫ:
       • Revenue multiple: [значение]
       • EV/Revenue: [значение]
       • Оценка компании: [значение]
    
    📈 ПРОГНОЗ ДЛЯ ИНВЕСТОРОВ:
    [3-5 летний прогноз с обоснованием]
    
    🎯 ФИНАЛЬНЫЙ ЧЕК-ЛИСТ ПЕРЕД IPO:
    [Пошаговый план подготовки]
    
    📚 РЕКОМЕНДОВАННЫЕ МАТЕРИАЛЫ:
    [Книги по IPO и публичным рынкам]
    """
}

AI_PROMPTS = {
    "diagnostics": "Проанализируй текущие метрики стартапа и дай рекомендации с учетом стадии {stage}.",
    "forecast": "Сделай прогноз на 3 месяца на основе исторических данных для стадии {stage}.",
    "action_plan": "Создай план действий на неделю для улучшения метрик на стадии {stage}.",
    "educational": "Объясни концепцию {concept} для основателя на стадии {stage} простыми словами, с примерами."
}

COLORS = {
    "primary": "#00ff00",
    "secondary": "#00aaff",
    "danger": "#ff0000",
    "warning": "#ffaa00",
    "success": "#00ff00",
    "info": "#00aaff",
    "background": "#0a2351",
    "surface": "#1a2a3a",
    "text": "#ffffff",
    "text_secondary": "#a0a0a0",
    "border": "#2a3a4a"
}

# Маппинг цветов для статусов
STATUS_COLORS = {
    "critical": "#ff0000",
    "warning": "#ffaa00",
    "good": "#00ff00",
    "info": "#00aaff"
}

# Единицы измерения для метрик
METRIC_UNITS = {
    "mrr": "$",
    "arr": "$",
    "cac": "$",
    "ltv": "$",
    "churn": "%",
    "runway": "мес",
    "growth_rate": "%",
    "customers": "",
    "arpu": "$",
    "gross_margin": "%",
    "burn_rate": "$",
    "payback_period": "мес",
    "ltv_cac_ratio": "x",
    "nps": "",
    "ebitda": "$",
    "cash_flow": "$",
    "margin": "%",
    "cr": "%",
    "virality_impact": "x",
    "upsell_impact": "%",
    "npv": "$",
    "valuation_metrics": "x"
}

# Рекомендуемые значения метрик по стадиям
RECOMMENDED_METRICS = {
    "idea": ["margin", "ltv_projected", "max_allowed_cac"],
    "pre_seed": ["cr", "cac_by_channel", "payback_period"],
    "seed": ["churn", "ltv_actual", "arpu", "cac_payback"],
    "series_a": ["cohort_ltv", "cpa_funnel", "roi_by_channel"],
    "series_b": ["ltv_cac_by_segment", "virality_impact", "upsell_impact"],
    "series_c": ["npv", "survival_rates", "cash_flow_impact"],
    "series_d": ["valuation_metrics", "benchmark_analysis", "audit_readiness"]
}