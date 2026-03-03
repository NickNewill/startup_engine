"""
Шаблоны действий для разных ситуаций с учетом стадии стартапа
"""

from typing import List, Dict, Optional
from datetime import datetime, timedelta


class ActionTemplates:
    """Шаблоны действий с учетом стадии стартапа"""
    
    def __init__(self):
        self.templates_by_stage = self._init_stage_templates()
    
    def _init_stage_templates(self) -> Dict:
        """Инициализация шаблонов по стадиям"""
        return {
            "idea": {
                "runway": self._get_idea_runway_templates,
                "churn": self._get_idea_churn_templates,
                "cac": self._get_idea_cac_templates,
                "growth": self._get_idea_growth_templates
            },
            "pre_seed": {
                "runway": self._get_pre_seed_runway_templates,
                "churn": self._get_pre_seed_churn_templates,
                "cac": self._get_pre_seed_cac_templates,
                "growth": self._get_pre_seed_growth_templates
            },
            "seed": {
                "runway": self._get_seed_runway_templates,
                "churn": self._get_seed_churn_templates,
                "cac": self._get_seed_cac_templates,
                "growth": self._get_seed_growth_templates
            },
            "series_a": {
                "runway": self._get_series_a_runway_templates,
                "churn": self._get_series_a_churn_templates,
                "cac": self._get_series_a_cac_templates,
                "growth": self._get_series_a_growth_templates
            },
            "series_b": {
                "runway": self._get_series_b_runway_templates,
                "churn": self._get_series_b_churn_templates,
                "cac": self._get_series_b_cac_templates,
                "growth": self._get_series_b_growth_templates
            },
            "series_c": {
                "runway": self._get_series_c_runway_templates,
                "churn": self._get_series_c_churn_templates,
                "cac": self._get_series_c_cac_templates,
                "growth": self._get_series_c_growth_templates
            }
        }
    
    # === КРИТИЧЕСКИЕ ДЕЙСТВИЯ ПРИ НИЗКОМ RUNWAY ===
    
    def get_critical_runway_actions(self, stage: str) -> List[Dict]:
        """Критические действия при очень низком runway"""
        templates = self.templates_by_stage.get(stage, self.templates_by_stage["pre_seed"])
        return templates["runway"](self, critical=True)
    
    def get_warning_runway_actions(self, stage: str) -> List[Dict]:
        """Предупреждающие действия при низком runway"""
        templates = self.templates_by_stage.get(stage, self.templates_by_stage["pre_seed"])
        return templates["runway"](self, critical=False)
    
    # === ДЕЙСТВИЯ ПРИ ВЫСОКОМ CHURN ===
    
    def get_critical_churn_actions(self, stage: str) -> List[Dict]:
        """Критические действия при очень высоком churn"""
        templates = self.templates_by_stage.get(stage, self.templates_by_stage["pre_seed"])
        return templates["churn"](self, critical=True)
    
    def get_warning_churn_actions(self, stage: str) -> List[Dict]:
        """Предупреждающие действия при высоком churn"""
        templates = self.templates_by_stage.get(stage, self.templates_by_stage["pre_seed"])
        return templates["churn"](self, critical=False)
    
    # === ДЕЙСТВИЯ ПРИ ВЫСОКОМ CAC ===
    
    def get_cac_actions(self, stage: str) -> List[Dict]:
        """Действия при высоком CAC"""
        templates = self.templates_by_stage.get(stage, self.templates_by_stage["pre_seed"])
        return templates["cac"](self)
    
    # === ДЕЙСТВИЯ ДЛЯ РОСТА ===
    
    def get_growth_actions(self, stage: str) -> List[Dict]:
        """Действия для ускорения роста"""
        templates = self.templates_by_stage.get(stage, self.templates_by_stage["pre_seed"])
        return templates["growth"](self)
    
    # === IDEA STAGE TEMPLATES ===
    
    def _get_idea_runway_templates(self, critical: bool = False) -> List[Dict]:
        """Шаблоны для идеи при проблемах с runway"""
        if critical:
            return [
                {
                    'title': '🔴 Срочно: фокус на MVP',
                    'description': 'Сократите все расходы, кроме разработки MVP. Отложите исследования.',
                    'category': 'product',
                    'priority': 'critical',
                    'due_date': (datetime.now() + timedelta(days=2)).isoformat(),
                    'metrics_to_track': ['runway', 'mvp_progress']
                },
                {
                    'title': '🔴 Экстренный поиск первых клиентов',
                    'description': 'Лично свяжитесь с 50 потенциальными клиентами за 3 дня',
                    'category': 'sales',
                    'priority': 'critical',
                    'due_date': (datetime.now() + timedelta(days=3)).isoformat(),
                    'metrics_to_track': ['potential_clients', 'interviews']
                }
            ]
        return [
            {
                'title': 'Оптимизация расходов',
                'description': 'Проведите аудит текущих расходов, найдите 20% для сокращения',
                'category': 'runway',
                'priority': 'high',
                'due_date': (datetime.now() + timedelta(days=5)).isoformat(),
                'metrics_to_track': ['burn_rate']
            }
        ]
    
    def _get_idea_churn_templates(self, critical: bool = False) -> List[Dict]:
        """Шаблоны для идеи при проблемах с удержанием"""
        if critical:
            return [
                {
                    'title': '🔴 Срочный анализ отказов',
                    'description': 'Проведите 10 глубинных интервью с теми, кто отказался от продукта',
                    'category': 'product',
                    'priority': 'critical',
                    'due_date': (datetime.now() + timedelta(days=3)).isoformat(),
                    'metrics_to_track': ['interviews', 'feedback']
                }
            ]
        return [
            {
                'title': 'Улучшение первого впечатления',
                'description': 'Протестируйте 3 варианта первого контакта с пользователем',
                'category': 'product',
                'priority': 'high',
                'due_date': (datetime.now() + timedelta(days=5)).isoformat(),
                'metrics_to_track': ['conversion_rate']
            }
        ]
    
    def _get_idea_cac_templates(self) -> List[Dict]:
        """Шаблоны для идеи при высоком CAC"""
        return [
            {
                'title': 'Анализ бесплатных каналов',
                'description': 'Составьте список из 20 бесплатных каналов привлечения',
                'category': 'marketing',
                'priority': 'high',
                'due_date': (datetime.now() + timedelta(days=4)).isoformat(),
                'metrics_to_track': ['channels']
            },
            {
                'title': 'Реферальная программа',
                'description': 'Разработайте простую реферальную программу для первых пользователей',
                'category': 'growth',
                'priority': 'medium',
                'due_date': (datetime.now() + timedelta(days=7)).isoformat(),
                'metrics_to_track': ['referrals']
            }
        ]
    
    def _get_idea_growth_templates(self) -> List[Dict]:
        """Шаблоны для идеи для роста"""
        return [
            {
                'title': 'Контент-маркетинг',
                'description': 'Напишите 5 статей о проблеме, которую решаете',
                'category': 'marketing',
                'priority': 'medium',
                'due_date': (datetime.now() + timedelta(days=10)).isoformat(),
                'metrics_to_track': ['traffic', 'leads']
            },
            {
                'title': 'Участие в профильных мероприятиях',
                'description': 'Посетите 3 профильные конференции/митапа',
                'category': 'networking',
                'priority': 'medium',
                'due_date': (datetime.now() + timedelta(days=14)).isoformat(),
                'metrics_to_track': ['contacts']
            }
        ]
    
    # === PRE-SEED STAGE TEMPLATES ===
    
    def _get_pre_seed_runway_templates(self, critical: bool = False) -> List[Dict]:
        """Шаблоны для pre-seed при проблемах с runway"""
        if critical:
            return [
                {
                    'title': '🔴 Срочный аудит расходов',
                    'description': 'Провести аудит всех расходов и найти 30% для сокращения',
                    'category': 'runway',
                    'priority': 'critical',
                    'due_date': (datetime.now() + timedelta(days=2)).isoformat(),
                    'metrics_to_track': ['burn_rate', 'runway']
                },
                {
                    'title': '🔴 Экстренный фандрайзинг',
                    'description': 'Начать подготовку экспресс-питча для бизнес-ангелов',
                    'category': 'fundraising',
                    'priority': 'critical',
                    'due_date': (datetime.now() + timedelta(days=3)).isoformat(),
                    'metrics_to_track': ['runway']
                }
            ]
        return [
            {
                'title': 'Оптимизация маркетинговых расходов',
                'description': 'Проанализировать CAC по каналам и сократить неэффективные',
                'category': 'cac',
                'priority': 'high',
                'due_date': (datetime.now() + timedelta(days=5)).isoformat(),
                'metrics_to_track': ['cac', 'roi']
            },
            {
                'title': 'Подготовка к seed раунду',
                'description': 'Начать сбор материалов для seed инвесторов',
                'category': 'fundraising',
                'priority': 'high',
                'due_date': (datetime.now() + timedelta(days=7)).isoformat(),
                'metrics_to_track': ['runway']
            }
        ]
    
    def _get_pre_seed_churn_templates(self, critical: bool = False) -> List[Dict]:
        """Шаблоны для pre-seed при высоком churn"""
        if critical:
            return [
                {
                    'title': '🔴 Интервью с ушедшими',
                    'description': 'Провести 10 интервью с клиентами, которые отписались',
                    'category': 'churn',
                    'priority': 'critical',
                    'due_date': (datetime.now() + timedelta(days=3)).isoformat(),
                    'metrics_to_track': ['churn']
                }
            ]
        return [
            {
                'title': 'Анализ онбординга',
                'description': 'Проверить воронку онбординга новых пользователей',
                'category': 'churn',
                'priority': 'high',
                'due_date': (datetime.now() + timedelta(days=4)).isoformat(),
                'metrics_to_track': ['activation_rate', 'churn']
            },
            {
                'title': 'Улучшение первого опыта',
                'description': 'Внедрить систему приветственных сообщений',
                'category': 'product',
                'priority': 'high',
                'due_date': (datetime.now() + timedelta(days=5)).isoformat(),
                'metrics_to_track': ['retention']
            }
        ]
    
    def _get_pre_seed_cac_templates(self) -> List[Dict]:
        """Шаблоны для pre-seed при высоком CAC"""
        return [
            {
                'title': 'Анализ каналов привлечения',
                'description': 'Детально проанализировать CAC по каждому каналу',
                'category': 'cac',
                'priority': 'high',
                'due_date': (datetime.now() + timedelta(days=4)).isoformat(),
                'metrics_to_track': ['cac', 'roi']
            },
            {
                'title': 'Тестирование новых каналов',
                'description': 'Запустить тесты в 2-3 новых каналах с бюджетом $200',
                'category': 'cac',
                'priority': 'medium',
                'due_date': (datetime.now() + timedelta(days=7)).isoformat(),
                'metrics_to_track': ['cac', 'conversion_rate']
            }
        ]
    
    def _get_pre_seed_growth_templates(self) -> List[Dict]:
        """Шаблоны для pre-seed для роста"""
        return [
            {
                'title': 'Реферальная программа',
                'description': 'Запустить реферальную программу для первых клиентов',
                'category': 'growth',
                'priority': 'high',
                'due_date': (datetime.now() + timedelta(days=7)).isoformat(),
                'metrics_to_track': ['mrr', 'customers']
            },
            {
                'title': 'Партнерская программа',
                'description': 'Найти 3 потенциальных партнеров для кросс-промо',
                'category': 'growth',
                'priority': 'medium',
                'due_date': (datetime.now() + timedelta(days=10)).isoformat(),
                'metrics_to_track': ['partners']
            }
        ]
    
    # === SEED STAGE TEMPLATES ===
    
    def _get_seed_runway_templates(self, critical: bool = False) -> List[Dict]:
        """Шаблоны для seed при проблемах с runway"""
        if critical:
            return [
                {
                    'title': '🔴 Срочное сокращение расходов',
                    'description': 'Заморозить найм, сократить маркетинговый бюджет на 50%',
                    'category': 'runway',
                    'priority': 'critical',
                    'due_date': (datetime.now() + timedelta(days=2)).isoformat(),
                    'metrics_to_track': ['burn_rate']
                },
                {
                    'title': '🔴 Ускоренный фандрайзинг',
                    'description': 'Активизировать переговоры с seed инвесторами',
                    'category': 'fundraising',
                    'priority': 'critical',
                    'due_date': (datetime.now() + timedelta(days=5)).isoformat(),
                    'metrics_to_track': ['runway']
                }
            ]
        return [
            {
                'title': 'Оптимизация unit-экономики',
                'description': 'Улучшить LTV/CAC ratio до 3+',
                'category': 'growth',
                'priority': 'high',
                'due_date': (datetime.now() + timedelta(days=14)).isoformat(),
                'metrics_to_track': ['ltv', 'cac']
            },
            {
                'title': 'Подготовка к Series A',
                'description': 'Начать сбор данных для Series A',
                'category': 'fundraising',
                'priority': 'high',
                'due_date': (datetime.now() + timedelta(days=30)).isoformat(),
                'metrics_to_track': ['mrr', 'growth']
            }
        ]
    
    def _get_seed_churn_templates(self, critical: bool = False) -> List[Dict]:
        """Шаблоны для seed при высоком churn"""
        if critical:
            return [
                {
                    'title': '🔴 Кризисная команда по churn',
                    'description': 'Сформировать команду для срочного снижения оттока',
                    'category': 'churn',
                    'priority': 'critical',
                    'due_date': (datetime.now() + timedelta(days=2)).isoformat(),
                    'metrics_to_track': ['churn']
                }
            ]
        return [
            {
                'title': 'Внедрение Customer Success',
                'description': 'Разработать программу удержания ключевых клиентов',
                'category': 'churn',
                'priority': 'high',
                'due_date': (datetime.now() + timedelta(days=10)).isoformat(),
                'metrics_to_track': ['retention', 'nps']
            },
            {
                'title': 'Анализ причин оттока',
                'description': 'Провести количественный анализ причин оттока',
                'category': 'churn',
                'priority': 'high',
                'due_date': (datetime.now() + timedelta(days=5)).isoformat(),
                'metrics_to_track': ['churn_reasons']
            }
        ]
    
    def _get_seed_cac_templates(self) -> List[Dict]:
        """Шаблоны для seed при высоком CAC"""
        return [
            {
                'title': 'Масштабирование эффективных каналов',
                'description': 'Увеличить бюджет в 2-3 самых эффективных каналах',
                'category': 'cac',
                'priority': 'high',
                'due_date': (datetime.now() + timedelta(days=7)).isoformat(),
                'metrics_to_track': ['cac', 'roi']
            },
            {
                'title': 'Автоматизация маркетинга',
                'description': 'Внедрить систему автоматизации маркетинга',
                'category': 'operations',
                'priority': 'medium',
                'due_date': (datetime.now() + timedelta(days=21)).isoformat(),
                'metrics_to_track': ['efficiency']
            }
        ]
    
    def _get_seed_growth_templates(self) -> List[Dict]:
        """Шаблоны для seed для роста"""
        return [
            {
                'title': 'Найм sales-менеджера',
                'description': 'Найти первого sales-менеджера',
                'category': 'sales',
                'priority': 'high',
                'due_date': (datetime.now() + timedelta(days=14)).isoformat(),
                'metrics_to_track': ['team_size', 'sales']
            },
            {
                'title': 'Запуск платного трафика',
                'description': 'Запустить тесты в Google/Facebook Ads',
                'category': 'marketing',
                'priority': 'medium',
                'due_date': (datetime.now() + timedelta(days=10)).isoformat(),
                'metrics_to_track': ['cac', 'conversion']
            }
        ]
    
    # === SERIES A STAGE TEMPLATES ===
    
    def _get_series_a_runway_templates(self, critical: bool = False) -> List[Dict]:
        """Шаблоны для Series A при проблемах с runway"""
        if critical:
            return [
                {
                    'title': '🔴 Экстренное сокращение',
                    'description': 'Сократить 20% операционных расходов',
                    'category': 'runway',
                    'priority': 'critical',
                    'due_date': (datetime.now() + timedelta(days=5)).isoformat(),
                    'metrics_to_track': ['burn_rate']
                },
                {
                    'title': '🔴 Ускоренный Series B',
                    'description': 'Начать подготовку к Series B раунду',
                    'category': 'fundraising',
                    'priority': 'critical',
                    'due_date': (datetime.now() + timedelta(days=14)).isoformat(),
                    'metrics_to_track': ['runway']
                }
            ]
        return [
            {
                'title': 'Оптимизация операций',
                'description': 'Провести аудит операционных процессов',
                'category': 'operations',
                'priority': 'high',
                'due_date': (datetime.now() + timedelta(days=21)).isoformat(),
                'metrics_to_track': ['efficiency']
            },
            {
                'title': 'Международная экспансия',
                'description': 'Исследовать возможности выхода на новые рынки',
                'category': 'growth',
                'priority': 'medium',
                'due_date': (datetime.now() + timedelta(days=30)).isoformat(),
                'metrics_to_track': ['market_size']
            }
        ]
    
    def _get_series_a_churn_templates(self, critical: bool = False) -> List[Dict]:
        """Шаблоны для Series A при высоком churn"""
        if critical:
            return [
                {
                    'title': '🔴 Стратегическая сессия по churn',
                    'description': 'Провести стратегическую сессию с командой по снижению оттока',
                    'category': 'churn',
                    'priority': 'critical',
                    'due_date': (datetime.now() + timedelta(days=3)).isoformat(),
                    'metrics_to_track': ['churn']
                }
            ]
        return [
            {
                'title': 'Внедрение NPS системы',
                'description': 'Запустить систематический сбор NPS',
                'category': 'churn',
                'priority': 'high',
                'due_date': (datetime.now() + timedelta(days=10)).isoformat(),
                'metrics_to_track': ['nps', 'churn']
            },
            {
                'title': 'Программа лояльности',
                'description': 'Разработать программу лояльности для ключевых клиентов',
                'category': 'growth',
                'priority': 'medium',
                'due_date': (datetime.now() + timedelta(days=21)).isoformat(),
                'metrics_to_track': ['retention']
            }
        ]
    
    def _get_series_a_cac_templates(self) -> List[Dict]:
        """Шаблоны для Series A при высоком CAC"""
        return [
            {
                'title': 'Оптимизация воронки',
                'description': 'Провести полный аудит воронки продаж',
                'category': 'sales',
                'priority': 'high',
                'due_date': (datetime.now() + timedelta(days=14)).isoformat(),
                'metrics_to_track': ['conversion', 'cac']
            },
            {
                'title': 'Построение отдела маркетинга',
                'description': 'Нанять Head of Marketing и построить структуру',
                'category': 'team',
                'priority': 'high',
                'due_date': (datetime.now() + timedelta(days=30)).isoformat(),
                'metrics_to_track': ['team_size']
            }
        ]
    
    def _get_series_a_growth_templates(self) -> List[Dict]:
        """Шаблоны для Series A для роста"""
        return [
            {
                'title': 'Масштабирование sales team',
                'description': 'Увеличить sales team до 5+ человек',
                'category': 'sales',
                'priority': 'high',
                'due_date': (datetime.now() + timedelta(days=45)).isoformat(),
                'metrics_to_track': ['team_size', 'revenue']
            },
            {
                'title': 'Запуск в новых регионах',
                'description': 'Подготовить план выхода в 2 новых региона',
                'category': 'growth',
                'priority': 'medium',
                'due_date': (datetime.now() + timedelta(days=60)).isoformat(),
                'metrics_to_track': ['new_markets']
            }
        ]
    
    # === SERIES B STAGE TEMPLATES ===
    
    def _get_series_b_runway_templates(self, critical: bool = False) -> List[Dict]:
        """Шаблоны для Series B при проблемах с runway"""
        if critical:
            return [
                {
                    'title': '🔴 Реструктуризация',
                    'description': 'Провести реструктуризацию компании для снижения burn rate',
                    'category': 'operations',
                    'priority': 'critical',
                    'due_date': (datetime.now() + timedelta(days=14)).isoformat(),
                    'metrics_to_track': ['burn_rate']
                }
            ]
        return [
            {
                'title': 'Оптимизация капитала',
                'description': 'Рассмотреть альтернативные источники финансирования',
                'category': 'fundraising',
                'priority': 'high',
                'due_date': (datetime.now() + timedelta(days=30)).isoformat(),
                'metrics_to_track': ['runway']
            },
            {
                'title': 'M&A возможности',
                'description': 'Исследовать возможности приобретения для роста',
                'category': 'strategy',
                'priority': 'medium',
                'due_date': (datetime.now() + timedelta(days=45)).isoformat(),
                'metrics_to_track': ['acquisition_targets']
            }
        ]
    
    def _get_series_b_churn_templates(self, critical: bool = False) -> List[Dict]:
        """Шаблоны для Series B при высоком churn"""
        if critical:
            return [
                {
                    'title': '🔴 Программа удержания Enterprise',
                    'description': 'Разработать специальную программу для крупных клиентов',
                    'category': 'churn',
                    'priority': 'critical',
                    'due_date': (datetime.now() + timedelta(days=10)).isoformat(),
                    'metrics_to_track': ['enterprise_retention']
                }
            ]
        return [
            {
                'title': 'Анализ причин оттока по сегментам',
                'description': 'Провести детальный анализ оттока по клиентским сегментам',
                'category': 'analytics',
                'priority': 'high',
                'due_date': (datetime.now() + timedelta(days=14)).isoformat(),
                'metrics_to_track': ['churn_by_segment']
            }
        ]
    
    def _get_series_b_cac_templates(self) -> List[Dict]:
        """Шаблоны для Series B при высоком CAC"""
        return [
            {
                'title': 'Оптимизация marketing mix',
                'description': 'Провести full-funnel оптимизацию маркетинга',
                'category': 'marketing',
                'priority': 'high',
                'due_date': (datetime.now() + timedelta(days=21)).isoformat(),
                'metrics_to_track': ['cac', 'roas']
            }
        ]
    
    def _get_series_b_growth_templates(self) -> List[Dict]:
        """Шаблоны для Series B для роста"""
        return [
            {
                'title': 'Международная экспансия',
                'description': 'Запустить операции в 2-3 новых странах',
                'category': 'growth',
                'priority': 'high',
                'due_date': (datetime.now() + timedelta(days=90)).isoformat(),
                'metrics_to_track': ['international_revenue']
            },
            {
                'title': 'Продуктовая экспансия',
                'description': 'Разработать roadmap новых продуктов',
                'category': 'product',
                'priority': 'high',
                'due_date': (datetime.now() + timedelta(days=60)).isoformat(),
                'metrics_to_track': ['new_products']
            }
        ]
    
    # === SERIES C STAGE TEMPLATES ===
    
    def _get_series_c_runway_templates(self, critical: bool = False) -> List[Dict]:
        """Шаблоны для Series C при проблемах с runway"""
        if critical:
            return [
                {
                    'title': '🔴 Стратегический пересмотр',
                    'description': 'Пересмотреть стратегию и фокус на прибыльность',
                    'category': 'strategy',
                    'priority': 'critical',
                    'due_date': (datetime.now() + timedelta(days=14)).isoformat(),
                    'metrics_to_track': ['profitability']
                }
            ]
        return [
            {
                'title': 'IPO подготовка',
                'description': 'Начать подготовку к выходу на IPO',
                'category': 'fundraising',
                'priority': 'high',
                'due_date': (datetime.now() + timedelta(days=180)).isoformat(),
                'metrics_to_track': ['ipo_readiness']
            }
        ]
    
    def _get_series_c_churn_templates(self, critical: bool = False) -> List[Dict]:
        """Шаблоны для Series C при высоком churn"""
        if critical:
            return [
                {
                    'title': '🔴 Customer Success трансформация',
                    'description': 'Трансформировать весь клиентский опыт',
                    'category': 'operations',
                    'priority': 'critical',
                    'due_date': (datetime.now() + timedelta(days=30)).isoformat(),
                    'metrics_to_track': ['customer_experience']
                }
            ]
        return [
            {
                'title': 'Предиктивная аналитика',
                'description': 'Внедрить систему предсказания оттока',
                'category': 'analytics',
                'priority': 'high',
                'due_date': (datetime.now() + timedelta(days=45)).isoformat(),
                'metrics_to_track': ['churn_prediction']
            }
        ]
    
    def _get_series_c_cac_templates(self) -> List[Dict]:
        """Шаблоны для Series C при высоком CAC"""
        return [
            {
                'title': 'Оптимизация LTV/CAC',
                'description': 'Довести LTV/CAC до 5+',
                'category': 'growth',
                'priority': 'high',
                'due_date': (datetime.now() + timedelta(days=60)).isoformat(),
                'metrics_to_track': ['ltv_cac']
            }
        ]
    
    def _get_series_c_growth_templates(self) -> List[Dict]:
        """Шаблоны для Series C для роста"""
        return [
            {
                'title': 'M&A стратегия',
                'description': 'Реализовать 1-2 стратегических приобретения',
                'category': 'strategy',
                'priority': 'high',
                'due_date': (datetime.now() + timedelta(days=180)).isoformat(),
                'metrics_to_track': ['acquisitions']
            },
            {
                'title': 'IPO readiness',
                'description': 'Подготовить компанию к публичному размещению',
                'category': 'finance',
                'priority': 'high',
                'due_date': (datetime.now() + timedelta(days=270)).isoformat(),
                'metrics_to_track': ['ipo_metrics']
            }
        ]
    
    # === СПЕЦИАЛИЗИРОВАННЫЕ ДЕЙСТВИЯ ДЛЯ КОНКРЕТНЫХ СТАДИЙ ===
    
    def get_idea_interview_actions(self) -> List[Dict]:
        """Действия для проведения интервью на стадии идеи"""
        return [
            {
                'title': 'План интервью',
                'description': 'Составить список из 30 вопросов для клиентских интервью',
                'category': 'research',
                'priority': 'critical',
                'due_date': (datetime.now() + timedelta(days=2)).isoformat(),
                'metrics_to_track': ['interviews']
            },
            {
                'title': 'Поиск респондентов',
                'description': 'Найти 50 потенциальных клиентов для интервью',
                'category': 'research',
                'priority': 'high',
                'due_date': (datetime.now() + timedelta(days=3)).isoformat(),
                'metrics_to_track': ['potential_clients']
            }
        ]
    
    def get_pre_seed_sales_actions(self) -> List[Dict]:
        """Действия для активизации продаж на pre-seed"""
        return [
            {
                'title': 'Персональные продажи',
                'description': 'Лично связаться с 50 потенциальными клиентами',
                'category': 'sales',
                'priority': 'critical',
                'due_date': (datetime.now() + timedelta(days=5)).isoformat(),
                'metrics_to_track': ['sales_calls']
            },
            {
                'title': 'Ценностное предложение',
                'description': 'Уточнить и протестировать ценностное предложение',
                'category': 'product',
                'priority': 'high',
                'due_date': (datetime.now() + timedelta(days=3)).isoformat(),
                'metrics_to_track': ['value_proposition']
            }
        ]
    
    def get_seed_unit_economics_actions(self) -> List[Dict]:
        """Действия для улучшения unit-экономики на seed"""
        return [
            {
                'title': 'Анализ LTV/CAC',
                'description': 'Детально проанализировать LTV/CAC по всем сегментам',
                'category': 'analytics',
                'priority': 'critical',
                'due_date': (datetime.now() + timedelta(days=5)).isoformat(),
                'metrics_to_track': ['ltv_cac']
            },
            {
                'title': 'Оптимизация ценообразования',
                'description': 'Протестировать 3 варианта ценообразования',
                'category': 'product',
                'priority': 'high',
                'due_date': (datetime.now() + timedelta(days=10)).isoformat(),
                'metrics_to_track': ['arpu', 'conversion']
            }
        ]
    
    def get_series_a_team_actions(self) -> List[Dict]:
        """Действия для построения команды на Series A"""
        return [
            {
                'title': 'Организационная структура',
                'description': 'Разработать оргструктуру на 30-50 человек',
                'category': 'team',
                'priority': 'critical',
                'due_date': (datetime.now() + timedelta(days=14)).isoformat(),
                'metrics_to_track': ['team_structure']
            },
            {
                'title': 'План найма',
                'description': 'Составить детальный план найма на год',
                'category': 'team',
                'priority': 'high',
                'due_date': (datetime.now() + timedelta(days=7)).isoformat(),
                'metrics_to_track': ['hiring_plan']
            }
        ]