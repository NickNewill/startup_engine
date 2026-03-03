"""
Генерация Roadmap и финансового планирования с учетом стадии стартапа
"""

from typing import Dict, List, Optional
from datetime import datetime, timedelta
import numpy as np


class RoadmapGenerator:
    """Генератор Roadmap с учетом стадии стартапа"""
    
    def __init__(self):
        self.roadmap_templates = {
            "idea": self._generate_idea_roadmap,
            "pre_seed": self._generate_pre_seed_roadmap,
            "seed": self._generate_seed_roadmap,
            "series_a": self._generate_series_a_roadmap,
            "series_b": self._generate_series_b_roadmap,
            "series_c": self._generate_series_c_roadmap,
            "series_d": self._generate_series_d_roadmap,
            "public": self._generate_public_roadmap
        }
    
    def generate(self, company_data: Dict, stage: str) -> List[Dict]:
        """
        Генерация roadmap на основе текущих метрик и стадии
        
        Args:
            company_data: Данные компании
            stage: Стадия развития
        
        Returns:
            Список кварталов с целями
        """
        generator = self.roadmap_templates.get(stage, self._generate_pre_seed_roadmap)
        return generator(company_data)
    
    def _generate_idea_roadmap(self, company_data: Dict) -> List[Dict]:
        """Roadmap для стадии идеи"""
        current_mrr = company_data.get('mrr', 0)
        
        return [
            {
                'quarter': 'Текущий месяц',
                'focus': 'Валидация проблемы',
                'goals': [
                    'Провести 30 интервью с потенциальными клиентами',
                    'Сформулировать 10 ключевых гипотез',
                    'Создать MVP на бумаге'
                ],
                'metrics_to_track': ['Количество интервью', 'Гипотезы', 'Проблема/Решение']
            },
            {
                'quarter': 'Следующий месяц',
                'focus': 'Создание MVP',
                'goals': [
                    'Разработать MVP с 3 ключевыми функциями',
                    'Найти 20 потенциальных клиентов для теста',
                    'Запустить лендинг для сбора email'
                ],
                'metrics_to_track': ['Готовность MVP', 'Email-лист', 'Отзывы']
            },
            {
                'quarter': 'Через 2 месяца',
                'focus': 'Первые продажи',
                'goals': [
                    'Запустить MVP для первых пользователей',
                    'Получить первые 5 платящих клиентов',
                    f'Достичь MRR $1,000'
                ],
                'metrics_to_track': ['Пользователи', 'Конверсия', 'Отзывы']
            }
        ]
    
    def _generate_pre_seed_roadmap(self, company_data: Dict) -> List[Dict]:
        """Roadmap для pre-seed стадии"""
        current_mrr = company_data.get('mrr', 5000)
        current_customers = company_data.get('customers', 50)
        
        return [
            {
                'quarter': 'Q1',
                'focus': 'Первые продажи',
                'goals': [
                    f'Достичь MRR ${max(10000, current_mrr * 1.5):,.0f}',
                    f'Привлечь {max(100, int(current_customers * 1.5))} клиентов',
                    'Определить основные каналы привлечения',
                    'Снизить CAC на 20%'
                ],
                'metrics_to_track': ['MRR', 'CAC', 'Клиенты', 'Конверсия']
            },
            {
                'quarter': 'Q2',
                'focus': 'Поиск product-market fit',
                'goals': [
                    f'Достичь MRR ${max(20000, current_mrr * 2):,.0f}',
                    'Улучшить retention до 30% (Month 3)',
                    'Запустить реферальную программу',
                    'Провести 50 интервью с клиентами'
                ],
                'metrics_to_track': ['Retention', 'NPS', 'LTV', 'Churn']
            },
            {
                'quarter': 'Q3',
                'focus': 'Подготовка к seed',
                'goals': [
                    f'Достичь MRR ${max(35000, current_mrr * 3):,.0f}',
                    'LTV/CAC > 2',
                    'Churn < 8%',
                    'Подготовить питч-дек для seed раунда'
                ],
                'metrics_to_track': ['LTV/CAC', 'Churn', 'Рост']
            },
            {
                'quarter': 'Q4',
                'focus': 'Seed раунд',
                'goals': [
                    f'Достичь MRR ${max(50000, current_mrr * 4):,.0f}',
                    'Привлечь seed инвестиции $500k-$1M',
                    'Усилить команду (до 5-7 человек)',
                    'Запустить системный маркетинг'
                ],
                'metrics_to_track': ['MRR рост', 'Команда', 'Инвестиции']
            }
        ]
    
    def _generate_seed_roadmap(self, company_data: Dict) -> List[Dict]:
        """Roadmap для seed стадии"""
        current_mrr = company_data.get('mrr', 50000)
        
        return [
            {
                'quarter': 'Q1',
                'focus': 'Масштабирование продаж',
                'goals': [
                    f'Достичь MRR ${max(80000, current_mrr * 1.3):,.0f}',
                    'LTV/CAC > 3',
                    'Нанять первых sales-менеджеров',
                    'Запустить платное привлечение'
                ],
                'metrics_to_track': ['MRR', 'CAC', 'LTV/CAC', 'Sales efficiency']
            },
            {
                'quarter': 'Q2',
                'focus': 'Улучшение retention',
                'goals': [
                    f'Достичь MRR ${max(120000, current_mrr * 1.6):,.0f}',
                    'Churn < 5%',
                    'Внедрить Customer Success процесс',
                    'Запустить систему лояльности'
                ],
                'metrics_to_track': ['Churn', 'NPS', 'Retention', 'LTV']
            },
            {
                'quarter': 'Q3',
                'focus': 'Расширение продукта',
                'goals': [
                    f'Достичь MRR ${max(180000, current_mrr * 2):,.0f}',
                    'Запустить 2 новых функции',
                    'Выйти на новый сегмент рынка',
                    'Автоматизировать процессы'
                ],
                'metrics_to_track': ['MRR', 'Фичи', 'Новые клиенты']
            },
            {
                'quarter': 'Q4',
                'focus': 'Series A подготовка',
                'goals': [
                    f'Достичь MRR ${max(250000, current_mrr * 2.5):,.0f}',
                    'Gross margin > 70%',
                    'Подготовить данные для Series A',
                    'Усилить управленческую команду'
                ],
                'metrics_to_track': ['MRR', 'Gross margin', 'Unit economics']
            }
        ]
    
    def _generate_series_a_roadmap(self, company_data: Dict) -> List[Dict]:
        """Roadmap для Series A стадии"""
        current_mrr = company_data.get('mrr', 250000)
        
        return [
            {
                'quarter': 'Q1',
                'focus': 'Географическая экспансия',
                'goals': [
                    f'Достичь MRR ${max(350000, current_mrr * 1.2):,.0f}',
                    'Запуститься в 2 новых регионах',
                    'Нанять Country Manager',
                    'Локализовать продукт'
                ],
                'metrics_to_track': ['MRR', 'Новые рынки', 'Команда']
            },
            {
                'quarter': 'Q2',
                'focus': 'Построение отделов',
                'goals': [
                    f'Достичь MRR ${max(500000, current_mrr * 1.4):,.0f}',
                    'Увеличить команду до 50 человек',
                    'Внедрить OKR во всех отделах',
                    'Построить систему обучения'
                ],
                'metrics_to_track': ['MRR', 'Команда', 'OKR выполнения']
            },
            {
                'quarter': 'Q3',
                'focus': 'Автоматизация',
                'goals': [
                    f'Достичь MRR ${max(700000, current_mrr * 1.7):,.0f}',
                    'Внедрить CRM и ERP',
                    'Автоматизировать отчетность',
                    'Запустить партнерскую программу'
                ],
                'metrics_to_track': ['MRR', 'Эффективность', 'Партнеры']
            },
            {
                'quarter': 'Q4',
                'focus': 'Подготовка к Series B',
                'goals': [
                    f'Достичь MRR ${max(1000000, current_mrr * 2):,.0f}',
                    'ARR > $12M',
                    'Подготовить данные для Series B',
                    'Рассмотреть M&A возможности'
                ],
                'metrics_to_track': ['MRR', 'ARR', 'Рост']
            }
        ]
    
    def _generate_series_b_roadmap(self, company_data: Dict) -> List[Dict]:
        """Roadmap для Series B стадии"""
        current_mrr = company_data.get('mrr', 1000000)
        
        return [
            {
                'quarter': 'Q1',
                'focus': 'Международная экспансия',
                'goals': [
                    f'Достичь MRR ${max(1300000, current_mrr * 1.2):,.0f}',
                    'Выйти на рынок США/Европы',
                    'Нанять международную команду',
                    'Адаптировать продукт под новые рынки'
                ],
                'metrics_to_track': ['MRR', 'Международный MRR', 'Команда']
            },
            {
                'quarter': 'Q2',
                'focus': 'M&A стратегия',
                'goals': [
                    f'Достичь MRR ${max(1700000, current_mrr * 1.4):,.0f}',
                    'Найти 3 потенциальные цели для M&A',
                    'Провести due diligence',
                    'Завершить первую сделку'
                ],
                'metrics_to_track': ['MRR', 'M&A', 'Синергии']
            },
            {
                'quarter': 'Q3',
                'focus': 'Оптимизация unit-экономики',
                'goals': [
                    f'Достичь MRR ${max(2200000, current_mrr * 1.7):,.0f}',
                    'LTV/CAC > 4',
                    'Payback period < 12 месяцев',
                    'Gross margin > 75%'
                ],
                'metrics_to_track': ['Unit economics', 'LTV/CAC', 'Payback']
            },
            {
                'quarter': 'Q4',
                'focus': 'Подготовка к Series C',
                'goals': [
                    f'Достичь MRR ${max(3000000, current_mrr * 2):,.0f}',
                    'ARR > $36M',
                    'Подготовить данные для Series C',
                    'Усилить совет директоров'
                ],
                'metrics_to_track': ['MRR', 'ARR', 'Рост']
            }
        ]
    
    def _generate_series_c_roadmap(self, company_data: Dict) -> List[Dict]:
        """Roadmap для Series C стадии"""
        current_mrr = company_data.get('mrr', 3000000)
        
        return [
            {
                'quarter': 'Q1',
                'focus': 'Прибыльность',
                'goals': [
                    f'Достичь MRR ${max(3600000, current_mrr * 1.1):,.0f}',
                    'EBITDA positive',
                    'Оптимизировать операционные расходы',
                    'Увеличить эффективность'
                ],
                'metrics_to_track': ['MRR', 'EBITDA', 'Profitability']
            },
            {
                'quarter': 'Q2',
                'focus': 'Корпоративное управление',
                'goals': [
                    f'Достичь MRR ${max(4300000, current_mrr * 1.2):,.0f}',
                    'Внедрить стандарты публичной компании',
                    'Усилить compliance',
                    'Подготовить финансовую отчетность'
                ],
                'metrics_to_track': ['MRR', 'Compliance', 'Отчетность']
            },
            {
                'quarter': 'Q3',
                'focus': 'Расширение продуктовой линейки',
                'goals': [
                    f'Достичь MRR ${max(5200000, current_mrr * 1.3):,.0f}',
                    'Запустить 2 новых продукта',
                    'Выйти в смежные ниши',
                    'Усилить R&D'
                ],
                'metrics_to_track': ['MRR', 'Новые продукты', 'R&D']
            },
            {
                'quarter': 'Q4',
                'focus': 'Подготовка к IPO',
                'goals': [
                    f'Достичь MRR ${max(6000000, current_mrr * 1.4):,.0f}',
                    'ARR > $72M',
                    'Выбрать инвестиционные банки',
                    'Начать подготовку к IPO'
                ],
                'metrics_to_track': ['MRR', 'ARR', 'IPO readiness']
            }
        ]
    
    def _generate_series_d_roadmap(self, company_data: Dict) -> List[Dict]:
        """Roadmap для Series D стадии"""
        current_mrr = company_data.get('mrr', 6000000)
        
        return [
            {
                'quarter': 'Q1',
                'focus': 'Pre-IPO подготовка',
                'goals': [
                    f'Достичь MRR ${max(7000000, current_mrr * 1.1):,.0f}',
                    'Завершить аудит Big 4',
                    'Подготовить проспект эмиссии',
                    'Усилить IR функцию'
                ],
                'metrics_to_track': ['MRR', 'Аудит', 'IR']
            },
            {
                'quarter': 'Q2',
                'focus': 'Роуд-шоу',
                'goals': [
                    f'Достичь MRR ${max(8200000, current_mrr * 1.15):,.0f}',
                    'Провести встречи с инвесторами',
                    'Определить ценовой диапазон',
                    'Собрать книгу заявок'
                ],
                'metrics_to_track': ['MRR', 'Инвесторы', 'Книга заявок']
            },
            {
                'quarter': 'Q3',
                'focus': 'IPO',
                'goals': [
                    f'Достичь MRR ${max(9500000, current_mrr * 1.2):,.0f}',
                    'Провести IPO',
                    'Обеспечить ликвидность',
                    'Начать отчетность как public'
                ],
                'metrics_to_track': ['MRR', 'IPO', 'Market cap']
            },
            {
                'quarter': 'Q4',
                'focus': 'Пост-IPO',
                'goals': [
                    f'Достичь MRR ${max(11000000, current_mrr * 1.25):,.0f}',
                    'Выполнить прогнозы',
                    'Коммуникация с рынком',
                    'Планы на следующий год'
                ],
                'metrics_to_track': ['MRR', 'Прогнозы', 'Акционеры']
            }
        ]
    
    def _generate_public_roadmap(self, company_data: Dict) -> List[Dict]:
        """Roadmap для публичной компании"""
        current_mrr = company_data.get('mrr', 11000000)
        
        return [
            {
                'quarter': 'Q1',
                'focus': 'Квартальные результаты',
                'goals': [
                    f'Достичь MRR ${max(12100000, current_mrr * 1.1):,.0f}',
                    'Превзойти ожидания аналитиков',
                    'EPS growth > 15%',
                    'Выплатить дивиденды'
                ],
                'metrics_to_track': ['MRR', 'EPS', 'Дивиденды']
            },
            {
                'quarter': 'Q2',
                'focus': 'Стратегические приобретения',
                'goals': [
                    f'Достичь MRR ${max(13300000, current_mrr * 1.1):,.0f}',
                    'Закрыть 2 стратегические сделки',
                    'Интегрировать приобретения',
                    'Показать синергию'
                ],
                'metrics_to_track': ['MRR', 'M&A', 'Синергии']
            },
            {
                'quarter': 'Q3',
                'focus': 'Инновации',
                'goals': [
                    f'Достичь MRR ${max(14600000, current_mrr * 1.1):,.0f}',
                    'Запустить инновационный продукт',
                    'Увеличить R&D бюджет',
                    'Подать 10 патентов'
                ],
                'metrics_to_track': ['MRR', 'Инновации', 'Патенты']
            },
            {
                'quarter': 'Q4',
                'focus': 'Годовые результаты',
                'goals': [
                    f'Достичь MRR ${max(16000000, current_mrr * 1.1):,.0f}',
                    'Показать рост > 40% год к году',
                    'Подготовить прогноз на следующий год',
                    'День инвестора'
                ],
                'metrics_to_track': ['MRR', 'Рост', 'Прогноз']
            }
        ]
    
    def generate_financial_plan(self, company_data: Dict, stage: str) -> Dict:
        """Генерация финансового плана с учетом стадии"""
        current_mrr = company_data.get('mrr', 0)
        current_burn = company_data.get('monthly_burn', 0)
        
        # Разные темпы роста для разных стадий
        growth_rates = {
            "idea": 0.2,      # 20% в месяц
            "pre_seed": 0.15,  # 15% в месяц
            "seed": 0.12,      # 12% в месяц
            "series_a": 0.1,   # 10% в месяц
            "series_b": 0.08,  # 8% в месяц
            "series_c": 0.06,  # 6% в месяц
            "series_d": 0.05,  # 5% в месяц
            "public": 0.04     # 4% в месяц
        }
        
        growth_rate = growth_rates.get(stage, 0.1)
        
        revenue_forecast = []
        expense_forecast = []
        cash_forecast = []
        
        cash = company_data.get('cash_balance', 0)
        
        for month in range(1, 13):
            # Прогноз выручки
            if stage == "idea" and month <= 3:
                revenue = 0  # Первые 3 месяца без выручки на стадии идеи
            else:
                revenue = current_mrr * (1 + growth_rate) ** month
            
            # Прогноз расходов (растут медленнее)
            expense = current_burn * (1 + 0.03) ** month
            
            revenue_forecast.append(revenue)
            expense_forecast.append(expense)
            
            # Прогноз cash
            cash = cash + revenue - expense
            cash_forecast.append(max(cash, 0))
        
        return {
            'revenue_forecast': revenue_forecast,
            'expense_forecast': expense_forecast,
            'cash_forecast': cash_forecast,
            'runway_forecast': self._calculate_runway_forecast(cash_forecast),
            'months_to_profitability': self._find_profitability_month(revenue_forecast, expense_forecast),
            'growth_rate_assumed': growth_rate,
            'stage': stage
        }
    
    def calculate_runway_forecast(self, company_data: Dict) -> List[float]:
        """Прогноз Runway по месяцам"""
        cash = company_data.get('cash_balance', 0)
        burn = company_data.get('monthly_burn', 0)
        mrr = company_data.get('mrr', 0)
        
        forecast = []
        for month in range(12):
            cash = cash + mrr - burn
            mrr *= 1.05
            if cash <= 0:
                # Добавляем нули для оставшихся месяцев
                forecast.extend([0] * (12 - len(forecast)))
                break
            forecast.append(cash)
        
        return forecast
    
    def _calculate_runway_forecast(self, cash_forecast: List[float]) -> List[int]:
        """Расчет прогноза runway в месяцах"""
        runway = []
        for i, cash in enumerate(cash_forecast):
            if cash <= 0:
                runway.append(0)
            else:
                # Упрощенно: runway = cash / средний расход
                runway.append(i + 1)
        return runway
    
    def _find_profitability_month(self, revenue: List[float], expenses: List[float]) -> Optional[int]:
        """Поиск месяца выхода на прибыльность"""
        for i, (rev, exp) in enumerate(zip(revenue, expenses)):
            if rev > exp:
                return i + 1
        return None