"""
Модели данных (dataclasses)
С поддержкой всех стадий стартапа, множества компаний и истории корректировок
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Any
from enum import Enum


class StartupStage(str, Enum):
    """Все стадии развития стартапа"""
    IDEA = "idea"
    PRE_SEED = "pre_seed"
    SEED = "seed"
    SERIES_A = "series_a"
    SERIES_B = "series_b"
    SERIES_C = "series_c"
    SERIES_D = "series_d"
    PUBLIC = "public"
    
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
            "series_d": "💎 Series D: pre-IPO, MRR > $10M, корпоративное управление",
            "public": "🌍 Публичная компания: квартальная отчетность, работа с акционерами"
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


@dataclass
class Company:
    """Модель компании с поддержкой всех стадий"""
    id: str
    name: str
    stage: str
    owner_phone: str
    created_at: datetime
    description: Optional[str] = None
    
    # Основные метрики
    mrr: float = 0.0
    arr: float = 0.0
    customers: int = 0
    cash_balance: float = 0.0
    monthly_burn: float = 0.0
    
    # Unit-экономика
    cac: float = 0.0
    ltv: float = 0.0
    churn_rate: float = 0.0
    gross_margin: float = 0.0
    ltv_cac_ratio: float = 0.0
    payback_period: float = 0.0
    
    # Метрики роста
    mrr_growth: float = 0.0
    customer_growth: float = 0.0
    
    # Метрики для ранних стадий
    interviews: int = 0
    hypotheses_tested: int = 0
    potential_clients: int = 0
    trials: int = 0
    trial_to_paid_rate: float = 0.0
    
    # Метрики для зрелых стадий
    magic_number: float = 0.0
    net_dollar_retention: float = 0.0
    ebitda: float = 0.0
    ebitda_margin: float = 0.0
    cash_flow: float = 0.0
    
    # Метрики для публичных компаний
    eps: float = 0.0
    pe_ratio: float = 0.0
    market_cap: float = 0.0
    dividend_yield: float = 0.0
    
    # Инвестиции
    fundraising_total: float = 0.0
    valuation: float = 0.0
    last_round: Optional[str] = None
    
    # Команда
    team_size: int = 1
    key_people: List[Dict] = field(default_factory=list)
    
    # Дополнительные поля
    tags: List[str] = field(default_factory=list)
    notes: str = ""
    updated_at: datetime = field(default_factory=datetime.now)
    
    def calculate_derived_metrics(self):
        """Расчет производных метрик"""
        if self.mrr > 0:
            self.arr = self.mrr * 12
        
        if self.customers > 0 and self.mrr > 0:
            self.arpu = self.mrr / self.customers
        
        if self.cac > 0 and self.ltv > 0:
            self.ltv_cac_ratio = self.ltv / self.cac
        
        if self.monthly_burn > 0 and self.cash_balance > 0:
            self.runway = self.cash_balance / self.monthly_burn
        
        if self.churn_rate > 0 and self.arpu > 0:
            self.payback_period = self.cac / (self.arpu * (1 - self.churn_rate))
    
    def to_dict(self) -> Dict:
        """Конвертация в словарь для JSON"""
        data = {k: v for k, v in self.__dict__.items()}
        if isinstance(self.created_at, datetime):
            data['created_at'] = self.created_at.isoformat()
        if isinstance(self.updated_at, datetime):
            data['updated_at'] = self.updated_at.isoformat()
        return data
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'Company':
        """Создание из словаря"""
        if 'created_at' in data and isinstance(data['created_at'], str):
            data['created_at'] = datetime.fromisoformat(data['created_at'])
        if 'updated_at' in data and isinstance(data['updated_at'], str):
            data['updated_at'] = datetime.fromisoformat(data['updated_at'])
        return cls(**data)


@dataclass
class MetricHistory:
    """История метрик компании"""
    id: str
    company_id: str
    date: datetime
    period: str  # 'day', 'week', 'month', 'quarter', 'year'
    metrics: Dict[str, float]  # Словарь с названиями метрик и значениями
    notes: Optional[str] = None
    recorded_by: str = 'user'  # 'user' или 'system'
    
    def to_dict(self) -> Dict:
        data = {k: v for k, v in self.__dict__.items()}
        if isinstance(self.date, datetime):
            data['date'] = self.date.isoformat()
        return data
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'MetricHistory':
        if 'date' in data and isinstance(data['date'], str):
            data['date'] = datetime.fromisoformat(data['date'])
        return cls(**data)


@dataclass
class Cohort:
    """Когорта клиентов"""
    id: str
    company_id: str
    cohort_month: str  # '2026-01'
    size: int
    retention: Dict[int, float]  # месяц -> процент удержания
    avg_revenue: float
    cac: Optional[float] = None
    created_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict:
        data = {k: v for k, v in self.__dict__.items()}
        if isinstance(self.created_at, datetime):
            data['created_at'] = self.created_at.isoformat()
        return data
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'Cohort':
        if 'created_at' in data and isinstance(data['created_at'], str):
            data['created_at'] = datetime.fromisoformat(data['created_at'])
        return cls(**data)


@dataclass
class Plan:
    """План развития компании"""
    id: str
    company_id: str
    name: str
    period: str  # 'month', 'quarter', 'year'
    start_date: datetime
    end_date: datetime
    goals: List[str]
    targets: Dict[str, float]  # целевые значения метрик
    status: str  # 'active', 'completed', 'cancelled'
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    progress: Dict[str, float] = field(default_factory=dict)  # прогресс по метрикам
    
    def to_dict(self) -> Dict:
        data = {k: v for k, v in self.__dict__.items()}
        for field in ['start_date', 'end_date', 'created_at', 'updated_at']:
            if field in data and isinstance(data[field], datetime):
                data[field] = data[field].isoformat()
        return data
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'Plan':
        for field in ['start_date', 'end_date', 'created_at', 'updated_at']:
            if field in data and isinstance(data[field], str):
                data[field] = datetime.fromisoformat(data[field])
        return cls(**data)


@dataclass
class PlanAdjustment:
    """История корректировок плана"""
    id: str
    plan_id: str
    company_id: str
    date: datetime
    previous_targets: Dict[str, float]
    new_targets: Dict[str, float]
    reason: str  # 'ai_suggestion', 'user_accepted', 'manual', 'auto'
    applied: bool
    deviations: List[Dict] = field(default_factory=list)
    notes: str = ""
    created_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict:
        data = {k: v for k, v in self.__dict__.items()}
        for field in ['date', 'created_at']:
            if field in data and isinstance(data[field], datetime):
                data[field] = data[field].isoformat()
        return data
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'PlanAdjustment':
        for field in ['date', 'created_at']:
            if field in data and isinstance(data[field], str):
                data[field] = datetime.fromisoformat(data[field])
        return cls(**data)


@dataclass
class Task:
    """Задача"""
    id: str
    company_id: str
    title: str
    description: str
    category: str  # из TaskCategory
    priority: str  # из TaskPriority
    status: str  # из TaskStatus
    created_at: datetime
    due_date: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    assignee: Optional[str] = None
    metrics_to_track: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    comments: List[Dict] = field(default_factory=list)
    
    def to_dict(self) -> Dict:
        data = {k: v for k, v in self.__dict__.items()}
        for field in ['created_at', 'due_date', 'completed_at']:
            if field in data and isinstance(data[field], datetime):
                data[field] = data[field].isoformat() if data[field] else None
        return data
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'Task':
        for field in ['created_at', 'due_date', 'completed_at']:
            if field in data and isinstance(data[field], str):
                data[field] = datetime.fromisoformat(data[field]) if data[field] else None
        return cls(**data)


@dataclass
class AIAdvice:
    """Совет от AI"""
    id: str
    company_id: str
    date: datetime
    category: str  # 'warning', 'opportunity', 'insight', 'recommendation', 'prediction', 'plan_fact_analysis'
    title: str
    content: str
    related_metrics: List[str] = field(default_factory=list)
    suggested_tasks: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    applied: bool = False
    applied_at: Optional[datetime] = None
    
    def to_dict(self) -> Dict:
        data = {k: v for k, v in self.__dict__.items()}
        for field in ['date', 'applied_at']:
            if field in data and isinstance(data[field], datetime):
                data[field] = data[field].isoformat() if data[field] else None
        return data
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'AIAdvice':
        for field in ['date', 'applied_at']:
            if field in data and isinstance(data[field], str):
                data[field] = datetime.fromisoformat(data[field]) if data[field] else None
        return cls(**data)