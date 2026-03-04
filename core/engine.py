"""
Startup Engine - Главный оркестратор
С поддержкой множества компаний, планов и всех стадий стартапа
"""

import pandas as pd
from datetime import datetime
from typing import Dict, List, Any, Optional
from data.repository import Repository
from config.settings import Settings
from config.constants import StartupStage, STAGE_THRESHOLDS, STAGE_AI_PROMPTS
from intelligence.navigator import GigaChatNavigator
import uuid
import streamlit as st
import logging

# Добавляем импорт парсера на случай прямого использования
try:
    from utils.gigachat_json_parser import parse_gigachat_json, DEFAULT_GIGACHAT_SCHEMA
    PARSER_AVAILABLE = True
except ImportError:
    PARSER_AVAILABLE = False
    def parse_gigachat_json(text, *args, **kwargs):
        return {"error": "Parser not available", "raw_text": text[:200] if text else ""}

logger = logging.getLogger(__name__)


class StartupEngine:
    """Главный класс движка"""
    
    def __init__(self):
        self.settings = Settings()
        self.repo = Repository()
        self.navigator = GigaChatNavigator() if not self.settings.DEMO_MODE else None
        self.current_company_id = None
        self.current_plan_id = None
        self.current_plan_data = None
        self.company_data = {}
        self.history = []
        
    # === УПРАВЛЕНИЕ КОМПАНИЯМИ ===
    
    def get_all_companies(self) -> List[Dict]:
        """Получение списка всех компаний (только для текущего пользователя)"""
        all_companies = self.repo.load_companies()
        
        # Если пользователь авторизован, фильтруем его компании
        if 'user_data' in st.session_state:
            user_phone = st.session_state.user_data.get('phone')
            if user_phone:
                return [c for c in all_companies if c.get('owner_phone') == user_phone]
        
        return all_companies
    
    def create_company(self, name: str, stage: str = "pre_seed", 
                      initial_mrr: float = 0, initial_cash: float = 0,
                      initial_customers: int = 0, team_size: int = 1) -> str:
        """Создание новой компании с указанием стадии"""
        from auth.auth import AuthManager
        
        # Проверяем, что стадия валидна
        valid_stages = [s.value for s in StartupStage]
        if stage not in valid_stages:
            stage = "pre_seed"
        
        company = {
            'id': str(uuid.uuid4()),
            'name': name,
            'stage': stage,
            'stage_description': StartupStage.get_stage_description(stage),
            'created_at': datetime.now().isoformat(),
            'mrr': initial_mrr,
            'customers': initial_customers,
            'cash_balance': initial_cash,
            'monthly_burn': 0,
            'cac': 0,
            'ltv': 0,
            'churn': 0,
            'gross_margin': 0,
            'payback_period': 0,
            'mrr_growth': 0,
            'cac_change': 0,
            'churn_change': 0,
            'runway': 0,
            'fundraising_total': 0,
            'valuation': 0,
            'team_size': team_size,
            'owner_phone': st.session_state.user_data.get('phone') if 'user_data' in st.session_state else None
        }
        
        companies = self.repo.load_companies()
        companies.append(company)
        self.repo.save_companies(companies)
        
        # Добавляем компанию пользователю
        if 'user_data' in st.session_state:
            phone = st.session_state.user_data.get('phone')
            if phone:
                auth = AuthManager()
                auth.add_company_to_user(phone, company['id'])
                # Обновляем список компаний в сессии
                if 'companies' not in st.session_state.user_data:
                    st.session_state.user_data['companies'] = []
                st.session_state.user_data['companies'].append(company['id'])
        
        # Загружаем созданную компанию
        self.load_company(company['id'])
        
        return company['id']
    
    def load_company(self, company_id: str):
        """Загрузка данных компании"""
        logger.info(f"Загрузка компании {company_id}")
        self.current_company_id = company_id
        companies = self.repo.load_companies()
        
        for company in companies:
            if company['id'] == company_id:
                self.company_data = company
                break
        
        # Загружаем историю компании
        self.history = self.repo.load_company_history(company_id)
        logger.info(f"Загружено {len(self.history)} записей истории")
    
    def update_company(self, company_id: str, updates: Dict):
        """Обновление данных компании"""
        companies = self.repo.load_companies()
        for i, company in enumerate(companies):
            if company['id'] == company_id:
                companies[i].update(updates)
                if company_id == self.current_company_id:
                    self.company_data.update(updates)
                break
        self.repo.save_companies(companies)
    
    def update_company_stage(self, company_id: str, new_stage: str):
        """Обновление стадии компании"""
        if new_stage in [s.value for s in StartupStage]:
            self.update_company(company_id, {
                'stage': new_stage,
                'stage_description': StartupStage.get_stage_description(new_stage)
            })
    
    def get_stage_metrics(self, stage: str) -> Dict:
        """Получение рекомендуемых метрик для стадии"""
        # Получаем метрики из StartupStage
        stage_metrics = StartupStage.get_metrics_for_stage(stage)
        
        # Добавляем target_* поля для обратной совместимости
        stage_metrics['target_mrr'] = stage_metrics.get('target_mrr', 0)
        stage_metrics['target_customers'] = stage_metrics.get('target_customers', 0)
        stage_metrics['target_churn'] = stage_metrics.get('target_churn', None)
        
        return stage_metrics
    
    def delete_company(self, company_id: str):
        """Удаление компании и всех связанных данных"""
        companies = self.repo.load_companies()
        companies = [c for c in companies if c['id'] != company_id]
        self.repo.save_companies(companies)
        
        self.repo.delete_company_history(company_id)
        self.repo.delete_company_plans(company_id)
        self.repo.delete_company_tasks(company_id)
        
        if company_id == self.current_company_id:
            self.current_company_id = None
            self.company_data = {}
            self.history = []
    
    # === УПРАВЛЕНИЕ ПЛАНАМИ ===
    
    def get_company_plans(self, company_id: str) -> List[Dict]:
        """Получение всех планов компании"""
        return self.repo.load_plans(company_id)
    
    def create_plan(self, company_id: str, name: str, period: str,
                   goals: List[str], targets: Dict) -> str:
        """Создание нового плана"""
        plan = {
            'id': str(uuid.uuid4()),
            'company_id': company_id,
            'name': name,
            'period': period,
            'goals': goals,
            'targets': targets,
            'created_at': datetime.now().isoformat(),
            'status': 'active'
        }
        
        # Загружаем существующие планы компании
        plans = self.repo.load_plans(company_id)
        plans.append(plan)
        self.repo.save_plans(company_id, plans)
        
        return plan['id']
    
    def get_plan(self, plan_id: str) -> Optional[Dict]:
        """Получение данных плана по ID"""
        if not self.current_company_id:
            return None
        
        plans = self.repo.load_plans(self.current_company_id)
        for plan in plans:
            if plan['id'] == plan_id:
                return plan
        return None
    
    def update_plan(self, plan_id: str, **kwargs) -> bool:
        """Обновление плана"""
        logger.info(f"update_plan called with plan_id: {plan_id}, kwargs: {kwargs}")
        
        if not self.current_company_id:
            logger.error("Нет выбранной компании для обновления плана")
            return False
        
        logger.info(f"Обновление плана {plan_id} для компании {self.current_company_id}")
        
        plans = self.repo.load_plans(self.current_company_id)
        logger.info(f"Загружено {len(plans)} планов из репозитория")
        
        updated = False
        
        for i, plan in enumerate(plans):
            if plan['id'] == plan_id:
                logger.info(f"Найден план: {plan.get('name')}")
                # Обновляем поля
                for key, value in kwargs.items():
                    plans[i][key] = value
                plans[i]['updated_at'] = datetime.now().isoformat()
                updated = True
                logger.info(f"План {plan_id} обновлен с параметрами: {kwargs}")
                break
        
        if updated:
            # Сохраняем обновленный список планов
            self.repo.save_plans(self.current_company_id, plans)
            logger.info(f"Планы сохранены в репозиторий")
            
            # Если это текущий план, обновляем его в памяти
            if plan_id == self.current_plan_id:
                for plan in plans:
                    if plan['id'] == plan_id:
                        self.current_plan_data = plan
                        logger.info(f"Обновлен текущий план в памяти")
                        break
            
            return True
        
        logger.warning(f"План {plan_id} не найден")
        return False
    
    def delete_plan(self, plan_id: str):
        """Удаление плана"""
        if not self.current_company_id:
            return
        
        plans = self.repo.load_plans(self.current_company_id)
        plans = [p for p in plans if p['id'] != plan_id]
        self.repo.save_plans(self.current_company_id, plans)
        
        if plan_id == self.current_plan_id:
            self.current_plan_id = None
            self.current_plan_data = None
    
    # === ОСНОВНЫЕ МЕТОДЫ ===
    
    def load_demo_data(self):
        """Загрузка демо-данных для тестирования"""
        # Создаем компании разных стадий для демо
        demo_companies = [
            {
                "name": "Идея: AI для здоровья",
                "stage": "idea",
                "mrr": 0,
                "customers": 0,
                "cash": 50000,
                "burn": 5000,
                "description": "Стартап на стадии идеи. Проводим интервью с клиентами."
            },
            {
                "name": "Pre-seed: Финтех для фрилансеров",
                "stage": "pre_seed",
                "mrr": 5000,
                "customers": 50,
                "cash": 100000,
                "burn": 30000,
                "cac": 600,
                "ltv": 3000,
                "churn": 0.10,
                "description": "Первые продажи, ищем product-market fit."
            },
            {
                "name": "Seed: CRM для малого бизнеса",
                "stage": "seed",
                "mrr": 50000,
                "customers": 300,
                "cash": 500000,
                "burn": 40000,
                "cac": 800,
                "ltv": 4000,
                "churn": 0.05,
                "description": "Растем, готовимся к Series A."
            }
        ]
        
        for demo in demo_companies:
            company_id = self.create_company(
                name=demo["name"],
                stage=demo["stage"],
                initial_mrr=demo["mrr"],
                initial_cash=demo["cash"],
                initial_customers=demo["customers"]
            )
            
            # Обновляем дополнительные метрики
            updates = {
                'monthly_burn': demo.get("burn", 0),
                'cac': demo.get("cac", 0),
                'ltv': demo.get("ltv", 0),
                'churn': demo.get("churn", 0),
                'description': demo.get("description", "")
            }
            self.update_company(company_id, updates)
            
            # Генерируем историю
            self.load_company(company_id)
            history = []
            dates = pd.date_range(end=datetime.now(), periods=12, freq='ME')
            for i, date in enumerate(dates):
                growth_factor = 1 + (0.1 * i)  # 10% рост в месяц
                history.append({
                    'date': date.strftime('%Y-%m-%d'),
                    'mrr': demo["mrr"] * growth_factor,
                    'customers': int(demo["customers"] * growth_factor),
                    'cash': demo["cash"] - demo.get("burn", 0) * i,
                })
            self.repo.save_company_history(company_id, history)
            
            # Создаем план для компании
            stage_metrics = self.get_stage_metrics(demo["stage"])
            
            # Безопасное извлечение значений
            target_mrr = stage_metrics.get('target_mrr', 0)
            target_customers = stage_metrics.get('target_customers', 0)
            target_churn = stage_metrics.get('target_churn', None)
            
            goals = [
                f"Достичь MRR ${target_mrr:,}" if target_mrr and target_mrr > 0 else "Валидировать гипотезы",
                f"Привлечь {target_customers} клиентов" if target_customers and target_customers > 0 else "Найти первых клиентов",
            ]
            
            # Добавляем фокус из stage_metrics
            focus = stage_metrics.get('focus', [])
            goals.extend(focus[:1])  # Добавляем первый фокус если есть
            
            self.create_plan(
                company_id=company_id,
                name=f"План развития {demo['stage']}",
                period="квартал",
                goals=goals,
                targets={
                    'mrr': target_mrr,
                    'customers': target_customers,
                    'churn': target_churn or 0
                }
            )
    
    def get_current_metrics(self) -> Dict[str, Any]:
        """Получение текущих метрик"""
        return self.company_data
    
    def get_metrics_history(self) -> List[Dict]:
        """Получение истории метрик"""
        return self.history
    
    def calculate_runway(self) -> Dict[str, Any]:
        """Расчет Runway с учетом стадии"""
        cash = self.company_data.get('cash_balance', 0)
        burn = self.company_data.get('monthly_burn', 0)
        mrr = self.company_data.get('mrr', 0)
        stage = self.company_data.get('stage', 'pre_seed')
        
        if burn <= 0:
            months = 999
        else:
            months = cash / burn
        
        # Получаем пороговые значения для стадии
        thresholds = STAGE_THRESHOLDS.get(stage, STAGE_THRESHOLDS['pre_seed'])
        runway_thresholds = thresholds['runway']
        
        result = {
            'months': round(months, 1),
            'cash_balance': cash,
            'burn_rate': burn,
            'mrr': mrr,
            'status': self._get_runway_status(months, runway_thresholds),
            'warning_threshold': runway_thresholds['warning'],
            'critical_threshold': runway_thresholds['critical']
        }
        
        self.company_data['runway'] = months
        return result
    
    def _get_runway_status(self, months: float, thresholds: Dict) -> str:
        """Определение статуса Runway"""
        if months <= thresholds['critical']:
            return 'critical'
        elif months <= thresholds['warning']:
            return 'warning'
        else:
            return 'good'
    
    def analyze_cohorts(self) -> pd.DataFrame:
        """Когортный анализ с учетом стадии"""
        stage = self.company_data.get('stage', 'pre_seed')
        
        # Для ранних стадий показываем упрощенный анализ
        if stage in ['idea', 'pre_seed']:
            cohorts_data = {
                'Когорта': ['Январь', 'Февраль', 'Март'],
                'Новых клиентов': [5, 8, 12],
                'Пробные': [10, 15, 20],
                'Конверсия в платные': ['50%', '53%', '60%']
            }
        else:
            # Для зрелых стадий - полный анализ
            cohorts_data = {
                'Когорта': ['Январь', 'Февраль', 'Март', 'Апрель'],
                'Клиентов': [50, 45, 60, 55],
                'Месяц 1': [1.0, 1.0, 1.0, 1.0],
                'Месяц 2': [0.8, 0.82, 0.79, 0.81],
                'Месяц 3': [0.7, 0.71, 0.68, None],
                'LTV': [3000, 3100, 2900, 3200]
            }
        
        return pd.DataFrame(cohorts_data)
    
    def get_roadmap(self) -> List[Dict]:
        """Получение roadmap с учетом стадии"""
        stage = self.company_data.get('stage', 'pre_seed')
        current_mrr = self.company_data.get('mrr', 0)
        
        # Базовый roadmap для всех стадий
        roadmaps = {
            "idea": [
                {
                    'quarter': 'Текущий квартал',
                    'goals': [
                        'Провести 30 интервью с клиентами',
                        'Создать MVP',
                        'Найти первых 10 потенциальных клиентов'
                    ]
                },
                {
                    'quarter': 'Следующий квартал',
                    'goals': [
                        'Запустить MVP',
                        'Получить первых платящих клиентов',
                        'Подать заявку в акселератор'
                    ]
                }
            ],
            "pre_seed": [
                {
                    'quarter': 'Текущий квартал',
                    'goals': [
                        f'Достичь MRR ${max(10000, current_mrr * 1.5):,.0f}',
                        'Снизить CAC на 20%',
                        'Улучшить онбординг'
                    ]
                },
                {
                    'quarter': 'Следующий квартал',
                    'goals': [
                        f'Достичь MRR ${max(20000, current_mrr * 2):,.0f}',
                        'Churn < 8%',
                        'Подготовить питч для seed раунда'
                    ]
                }
            ],
            "seed": [
                {
                    'quarter': 'Текущий квартал',
                    'goals': [
                        f'Достичь MRR ${max(50000, current_mrr * 1.3):,.0f}',
                        'LTV/CAC > 3',
                        'Нанять первых sales-менеджеров'
                    ]
                },
                {
                    'quarter': 'Следующий квартал',
                    'goals': [
                        f'Достичь MRR ${max(100000, current_mrr * 1.7):,.0f}',
                        'Churn < 5%',
                        'Подготовить Series A'
                    ]
                }
            ],
            "series_a": [
                {
                    'quarter': 'Текущий квартал',
                    'goals': [
                        f'Достичь MRR ${max(250000, current_mrr * 1.3):,.0f}',
                        'Расширить команду до 30 человек',
                        'Запустить в 2 новых регионах'
                    ]
                },
                {
                    'quarter': 'Следующий квартал',
                    'goals': [
                        f'Достичь MRR ${max(500000, current_mrr * 1.5):,.0f}',
                        'Gross margin > 70%',
                        'Подготовить Series B'
                    ]
                }
            ]
        }
        
        return roadmaps.get(stage, roadmaps["pre_seed"])
    
    def get_ai_advice(self, context: str) -> str:
        """Получение совета от AI с учетом стадии"""
        stage = self.company_data.get('stage', 'pre_seed')
        
        if self.settings.DEMO_MODE or not self.navigator:
            # Демо-режим с учетом стадии
            advice_templates = {
                "idea": "На стадии идеи главное - валидация. Проведите 30 интервью с потенциальными клиентами. Создайте лендинг и соберите email-адреса заинтересованных.",
                "pre_seed": "Фокус на первых продажах. Проанализируйте, откуда приходят первые клиенты. Считайте CAC и сравнивайте с LTV. Контролируйте runway.",
                "seed": "Ищете product-market fit. Анализируйте retention и NPS. Тестируйте разные каналы привлечения. Готовьте метрики для инвесторов.",
                "series_a": "Масштабируйтесь. Стройте отделы и процессы. Автоматизируйте все, что можно. Думайте о международной экспансии.",
                "series_b": "Ускоряйте рост. Рассмотрите M&A возможности. Оптимизируйте unit-экономику. Готовьтесь к выходу на новые рынки.",
                "series_c": "Фокус на прибыльность. Оптимизируйте операции. Стройте долгосрочную стратегию. Думайте о выходе на IPO."
            }
            return advice_templates.get(stage, advice_templates["pre_seed"])
        else:
            # Реальный GigaChat - navigator уже использует новый парсер
            return self.navigator.analyze_situation(self.company_data)
    
    def get_recommendations(self, limit: int = 5) -> List[Dict]:
        """Получение рекомендаций с учетом стадии"""
        stage = self.company_data.get('stage', 'pre_seed')
        
        # Рекомендации в зависимости от стадии
        stage_recs = {
            "idea": [
                {
                    'id': 1,
                    'title': 'Валидация гипотез',
                    'description': 'Проведите 30 интервью с потенциальными клиентами',
                    'priority': 'critical',
                    'category': 'product'
                },
                {
                    'id': 2,
                    'title': 'Создание MVP',
                    'description': 'Определите минимальный функционал для теста',
                    'priority': 'high',
                    'category': 'product'
                },
                {
                    'id': 3,
                    'title': 'Акселераторы',
                    'description': 'Изучите программы акселераторов (ФРИИ, Сколково)',
                    'priority': 'medium',
                    'category': 'fundraising'
                }
            ],
            "pre_seed": [
                {
                    'id': 1,
                    'title': 'Анализ CAC',
                    'description': 'Посчитайте CAC по каждому каналу привлечения',
                    'priority': 'high',
                    'category': 'cac'
                },
                {
                    'id': 2,
                    'title': 'Улучшение retention',
                    'description': 'Проведите интервью с первыми клиентами',
                    'priority': 'critical',
                    'category': 'churn'
                },
                {
                    'id': 3,
                    'title': 'Подготовка к seed',
                    'description': 'Начните готовить метрики для seed раунда',
                    'priority': 'medium',
                    'category': 'fundraising'
                }
            ],
            "seed": [
                {
                    'id': 1,
                    'title': 'Масштабирование продаж',
                    'description': 'Наймите первого sales-менеджера',
                    'priority': 'critical',
                    'category': 'sales'
                },
                {
                    'id': 2,
                    'title': 'Оптимизация LTV/CAC',
                    'description': 'Добейтесь соотношения LTV/CAC > 3',
                    'priority': 'high',
                    'category': 'growth'
                },
                {
                    'id': 3,
                    'title': 'Series A подготовка',
                    'description': 'Соберите данные для инвесторов',
                    'priority': 'high',
                    'category': 'fundraising'
                }
            ],
            "series_a": [
                {
                    'id': 1,
                    'title': 'Построение отдела маркетинга',
                    'description': 'Наймите Head of Marketing',
                    'priority': 'critical',
                    'category': 'marketing'
                },
                {
                    'id': 2,
                    'title': 'Международная экспансия',
                    'description': 'Исследуйте новые рынки',
                    'priority': 'medium',
                    'category': 'growth'
                },
                {
                    'id': 3,
                    'title': 'Автоматизация процессов',
                    'description': 'Внедрите CRM и системы аналитики',
                    'priority': 'high',
                    'category': 'operations'
                }
            ]
        }
        
        recs = stage_recs.get(stage, stage_recs["pre_seed"])
        return recs[:limit]
    
    def detect_anomalies(self) -> List[Dict]:
        """Поиск аномалий с учетом стадии"""
        anomalies = []
        stage = self.company_data.get('stage', 'pre_seed')
        thresholds = STAGE_THRESHOLDS.get(stage, STAGE_THRESHOLDS['pre_seed'])
        
        # Проверка churn
        churn = self.company_data.get('churn', 0)
        churn_threshold = thresholds.get('churn', {})
        if churn_threshold.get('critical') and churn > churn_threshold['critical']:
            anomalies.append({
                'metric': 'Churn',
                'message': f'Критически высокий отток: {churn*100:.1f}% (норма < {churn_threshold["critical"]*100:.1f}%)',
                'severity': 'critical'
            })
        elif churn_threshold.get('warning') and churn > churn_threshold['warning']:
            anomalies.append({
                'metric': 'Churn',
                'message': f'Высокий отток: {churn*100:.1f}% (норма < {churn_threshold["warning"]*100:.1f}%)',
                'severity': 'warning'
            })
        
        # Проверка резких изменений
        if len(self.history) >= 2:
            last = self.history[-1]
            prev = self.history[-2]
            
            mrr_change = (last.get('mrr', 0) - prev.get('mrr', 0)) / prev.get('mrr', 1) * 100
            if abs(mrr_change) > 30:
                anomalies.append({
                    'metric': 'MRR',
                    'message': f'Резкое изменение MRR: {mrr_change:+.1f}%',
                    'severity': 'warning'
                })
        
        return anomalies
    
    def run_scenario(self, scenario: str) -> str:
        """Запуск сценария с учетом стадии"""
        stage = self.company_data.get('stage', 'pre_seed')
        
        scenarios = {
            "нанять разработчика (+$5000/мес)": {
                "idea": "Ускорит создание MVP, но сократит runway на 2 месяца",
                "pre_seed": "Runway сократится на 30%, но разработка ускорится",
                "seed": "Runway -2 месяца, ожидаемый рост MRR +20%",
                "series_a": "Нанять целую команду разработки эффективнее"
            },
            "сократить маркетинг (-30%)": {
                "idea": "Рано сокращать маркетинг, фокус на валидации",
                "pre_seed": "Runway +40%, но замедлит рост на 50%",
                "seed": "Runway +2 месяца, но снизит темпы роста",
                "series_a": "Оптимизируйте неэффективные каналы, а не сокращайте бюджет"
            },
            "привлечь инвестиции $200k": {
                "idea": "Рано для инвестиций, сначала валидация",
                "pre_seed": "Runway увеличится до 12 месяцев, оценка $2-3M",
                "seed": "Runway до 18 месяцев, оценка $5-8M",
                "series_a": "Мало для Series A, нужно $1-2M"
            }
        }
        
        scenario_result = scenarios.get(scenario, {})
        return scenario_result.get(stage, "Сценарий не найден для вашей стадии")
    
    def get_pending_tasks(self) -> List[Dict]:
        """Получение активных задач"""
        if not self.current_company_id:
            return []
        tasks = self.repo.load_tasks(self.current_company_id)
        return [t for t in tasks if t.get('status') != 'completed']
    
    def complete_task(self, task_id):
        """Отметка задачи как выполненной"""
        if not self.current_company_id:
            return
        tasks = self.repo.load_tasks(self.current_company_id)
        for task in tasks:
            if str(task.get('id')) == str(task_id):
                task['status'] = 'completed'
                task['completed_at'] = datetime.now().isoformat()
                break
        self.repo.save_tasks(self.current_company_id, tasks)
    
    def create_task_from_recommendation(self, rec_id: int):
        """Создание задачи из рекомендации"""
        if not self.current_company_id:
            return
        tasks = self.repo.load_tasks(self.current_company_id)
        new_task = {
            'id': str(len(tasks) + 1),
            'title': f'Задача из рекомендации {rec_id}',
            'description': 'Автоматически создано из рекомендации',
            'priority': 'medium',
            'status': 'pending',
            'created_at': datetime.now().isoformat(),
            'category': 'general',
            'metrics_to_track': []
        }
        tasks.append(new_task)
        self.repo.save_tasks(self.current_company_id, tasks)
    
    def get_financial_plan(self) -> pd.DataFrame:
        """Получение финансового плана с учетом стадии"""
        stage = self.company_data.get('stage', 'pre_seed')
        current_mrr = self.company_data.get('mrr', 0)
        
        if stage == "idea":
            return pd.DataFrame({
                'month': range(1, 7),
                'expenses': [5000, 5000, 5000, 5000, 5000, 5000],
                'revenue': [0, 0, 0, 1000, 2000, 3000]
            })
        else:
            growth_rate = 1.1 if stage in ["pre_seed", "seed"] else 1.15
            return pd.DataFrame({
                'month': range(1, 13),
                'revenue': [current_mrr * (growth_rate ** i) for i in range(12)],
                'costs': [self.company_data.get('monthly_burn', 0) * 1.03 ** i for i in range(12)]
            })
    
    def get_all_data(self) -> Dict:
        """Получение всех данных для экспорта"""
        return {
            'company': self.company_data,
            'history': self.history,
            'runway': self.calculate_runway(),
            'tasks': self.get_pending_tasks(),
            'plans': self.get_company_plans(self.current_company_id) if self.current_company_id else [],
            'stage_metrics': self.get_stage_metrics(self.company_data.get('stage', 'pre_seed'))
        }