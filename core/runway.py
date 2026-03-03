"""
Калькулятор Runway с учетом стадии стартапа и различных сценариев
"""

from typing import Dict, Optional, List
import numpy as np


class RunwayCalculator:
    """Калькулятор Runway с учетом стадии и сценариев"""
    
    def __init__(self):
        # Пороговые значения для разных стадий
        self.stage_thresholds = {
            "idea": {
                "critical": 2,
                "warning": 4,
                "good": 6
            },
            "pre_seed": {
                "critical": 3,
                "warning": 6,
                "good": 9
            },
            "seed": {
                "critical": 4,
                "warning": 8,
                "good": 12
            },
            "series_a": {
                "critical": 6,
                "warning": 12,
                "good": 18
            },
            "series_b": {
                "critical": 8,
                "warning": 16,
                "good": 24
            },
            "series_c": {
                "critical": 10,
                "warning": 20,
                "good": 30
            },
            "series_d": {
                "critical": 12,
                "warning": 24,
                "good": 36
            },
            "public": {
                "critical": 18,
                "warning": 30,
                "good": 48
            }
        }
    
    def calculate(self, company_data: Dict, stage: str) -> Dict:
        """
        Расчет Runway с учетом стадии и роста MRR
        
        Args:
            company_data: Данные компании
            stage: Стадия развития
        
        Returns:
            Детальный расчет Runway
        """
        cash = company_data.get('cash_balance', 0)
        burn = company_data.get('monthly_burn', 0)
        mrr = company_data.get('mrr', 0)
        
        if burn <= 0:
            return self._infinite_runway(cash, burn, stage)
        
        # Базовый runway без учета роста
        basic_months = cash / burn
        
        # Учитываем рост MRR
        months_with_growth = self._calculate_with_growth(cash, burn, mrr, stage)
        
        # Получаем пороги для стадии
        thresholds = self.stage_thresholds.get(stage, self.stage_thresholds["pre_seed"])
        
        # Детальный анализ
        result = {
            'basic_months': round(basic_months, 1),
            'months_with_growth': round(months_with_growth, 1),
            'cash_balance': cash,
            'burn_rate': burn,
            'mrr': mrr,
            'status': self._get_status(months_with_growth, thresholds),
            'warning_threshold': thresholds['warning'],
            'critical_threshold': thresholds['critical'],
            'recommendations': self._get_recommendations(months_with_growth, stage, thresholds),
            'stage_specific_advice': self._get_stage_advice(stage, months_with_growth)
        }
        
        return result
    
    def _calculate_with_growth(self, cash: float, burn: float, mrr: float, stage: str) -> float:
        """
        Расчет Runway с учетом роста MRR
        
        Разные темпы роста для разных стадий
        """
        # Темпы роста по стадиям
        growth_rates = {
            "idea": 0.20,      # 20% в месяц
            "pre_seed": 0.15,   # 15% в месяц
            "seed": 0.12,       # 12% в месяц
            "series_a": 0.10,   # 10% в месяц
            "series_b": 0.08,   # 8% в месяц
            "series_c": 0.06,   # 6% в месяц
            "series_d": 0.05,   # 5% в месяц
            "public": 0.04      # 4% в месяц
        }
        
        growth_rate = growth_rates.get(stage, 0.10)
        
        months = 0
        remaining_cash = cash
        current_mrr = mrr
        
        while remaining_cash > 0 and months < 120:  # Максимум 10 лет
            monthly_net = current_mrr - burn
            remaining_cash += monthly_net
            months += 1
            current_mrr *= (1 + growth_rate)
            
            if remaining_cash <= 0:
                break
        
        return months
    
    def calculate_with_scenario(self, company_data: Dict, stage: str, scenario: Dict) -> Dict:
        """
        Расчет Runway с учетом сценария
        
        Args:
            company_data: Данные компании
            stage: Стадия развития
            scenario: Параметры сценария
        
        Returns:
            Результаты расчета по сценарию
        """
        cash = company_data.get('cash_balance', 0)
        burn = company_data.get('monthly_burn', 0)
        mrr = company_data.get('mrr', 0)
        
        # Применяем изменения из сценария
        new_burn = burn + scenario.get('additional_burn', 0) - scenario.get('reduced_burn', 0)
        new_mrr = mrr * (1 + scenario.get('mrr_growth', 0))
        additional_cash = scenario.get('additional_cash', 0)
        
        new_cash = cash + additional_cash
        
        # Рассчитываем новый runway
        base_result = self.calculate({
            'cash_balance': new_cash,
            'monthly_burn': new_burn,
            'mrr': new_mrr
        }, stage)
        
        # Добавляем информацию о сценарии
        base_result['scenario_applied'] = scenario
        base_result['improvement'] = base_result['months_with_growth'] - self.calculate(company_data, stage)['months_with_growth']
        
        return base_result
    
    def calculate_multiple_scenarios(self, company_data: Dict, stage: str) -> List[Dict]:
        """
        Расчет нескольких типовых сценариев
        
        Returns:
            Список результатов по разным сценариям
        """
        scenarios = self._get_typical_scenarios(stage)
        results = []
        
        for scenario in scenarios:
            result = self.calculate_with_scenario(company_data, stage, scenario)
            results.append({
                'name': scenario['name'],
                'description': scenario['description'],
                'result': result
            })
        
        return results
    
    def _get_typical_scenarios(self, stage: str) -> List[Dict]:
        """Получение типовых сценариев для стадии"""
        base_scenarios = [
            {
                'name': 'Оптимистичный',
                'description': 'Рост MRR на 20% выше плана',
                'mrr_growth': 0.2,
                'additional_burn': 0,
                'reduced_burn': 0
            },
            {
                'name': 'Консервативный',
                'description': 'Рост MRR на 20% ниже плана',
                'mrr_growth': -0.2,
                'additional_burn': 0,
                'reduced_burn': 0
            },
            {
                'name': 'Сокращение расходов',
                'description': 'Сокращение burn rate на 15%',
                'mrr_growth': 0,
                'additional_burn': 0,
                'reduced_burn': 0.15
            },
            {
                'name': 'Инвестиции',
                'description': 'Привлечение инвестиций + увеличение расходов',
                'additional_cash': 500000,
                'additional_burn': 20000,
                'mrr_growth': 0.1
            }
        ]
        
        # Стадия-специфичные сценарии
        stage_scenarios = {
            "idea": [
                {
                    'name': 'Запуск MVP',
                    'description': 'Запуск MVP + маркетинг',
                    'additional_burn': 5000,
                    'mrr_growth': 0.5
                }
            ],
            "pre_seed": [
                {
                    'name': 'Нанять разработчика',
                    'description': 'Ускорение разработки',
                    'additional_burn': 5000,
                    'mrr_growth': 0.3
                }
            ],
            "seed": [
                {
                    'name': 'Нанять sales-команду',
                    'description': 'Ускорение продаж',
                    'additional_burn': 10000,
                    'mrr_growth': 0.4
                }
            ],
            "series_a": [
                {
                    'name': 'Международная экспансия',
                    'description': 'Выход на новые рынки',
                    'additional_burn': 50000,
                    'mrr_growth': 0.6
                }
            ]
        }
        
        return base_scenarios + stage_scenarios.get(stage, [])
    
    def _infinite_runway(self, cash: float, burn: float, stage: str) -> Dict:
        """Случай бесконечного runway (при burn <= 0)"""
        thresholds = self.stage_thresholds.get(stage, self.stage_thresholds["pre_seed"])
        
        return {
            'basic_months': float('inf'),
            'months_with_growth': float('inf'),
            'cash_balance': cash,
            'burn_rate': burn,
            'status': 'good',
            'warning_threshold': thresholds['warning'],
            'critical_threshold': thresholds['critical'],
            'recommendations': ['Вы достигли безубыточности! Отлично!'],
            'stage_specific_advice': 'Фокусируйтесь на росте и масштабировании'
        }
    
    def _get_status(self, months: float, thresholds: Dict) -> str:
        """Определение статуса runway"""
        if months <= thresholds['critical']:
            return 'critical'
        elif months <= thresholds['warning']:
            return 'warning'
        else:
            return 'good'
    
    def _get_recommendations(self, months: float, stage: str, thresholds: Dict) -> List[str]:
        """Получение рекомендаций на основе runway"""
        recommendations = []
        
        if months <= thresholds['critical']:
            recommendations.extend([
                "🔴 КРИТИЧЕСКИ! Немедленно сократите расходы на 30%",
                "🔴 Срочно начинайте переговоры с инвесторами",
                "🔴 Заморозьте найм и отложите неключевые проекты"
            ])
        elif months <= thresholds['warning']:
            recommendations.extend([
                "🟡 Оптимизируйте расходы, найдите 15% для сокращения",
                "🟡 Активизируйте фандрайзинг",
                "🟡 Сфокусируйтесь на росте MRR"
            ])
        else:
            recommendations.extend([
                "🟢 Инвестируйте в рост",
                "🟢 Рассмотрите возможность найма",
                "🟢 Тестируйте новые каналы привлечения"
            ])
        
        return recommendations
    
    def _get_stage_advice(self, stage: str, months: float) -> str:
        """Получение совета с учетом стадии"""
        advice = {
            "idea": f"На стадии идеи runway {months:.1f} месяцев - {'маловато' if months < 6 else 'достаточно'} для валидации. Сфокусируйтесь на быстрой проверке гипотез.",
            "pre_seed": f"Для pre-seed компании нужно минимум 6-9 месяцев. У вас {months:.1f} месяцев. {'Срочно работайте над первыми продажами' if months < 6 else 'Хороший запас для поиска product-market fit'}.",
            "seed": f"На seed стадии runway должен быть 12+ месяцев. У вас {months:.1f} месяцев. {'Ускоряйте фандрайзинг' if months < 12 else 'Можете фокусироваться на росте'}.",
            "series_a": f"Series A компании нужен runway 18+ месяцев. У вас {months:.1f} месяцев. {'Срочно выходите на инвесторов' if months < 15 else 'Планомерно готовьтесь к следующему раунду'}.",
            "series_b": f"Runway {months:.1f} месяцев для Series B {'нормален' if months > 18 else 'требует внимания'}. Фокус на unit-экономику и масштабирование.",
            "series_c": f"Runway {months:.1f} месяцев. На этой стадии важна не только длина, но и эффективность использования капитала.",
            "series_d": f"Runway {months:.1f} месяцев. При подготовке к IPO важно показать стабильность и прогнозируемость.",
            "public": f"Как публичная компания, вы должны иметь runway не менее {self.stage_thresholds['public']['good']} месяцев для уверенности рынка."
        }
        
        return advice.get(stage, advice["pre_seed"])
    
    def get_runway_health(self, company_data: Dict, stage: str) -> Dict:
        """Комплексная оценка здоровья runway"""
        runway_data = self.calculate(company_data, stage)
        
        return {
            'score': self._calculate_health_score(runway_data, stage),
            'status': runway_data['status'],
            'months': runway_data['months_with_growth'],
            'recommendations': runway_data['recommendations'],
            'next_milestone': self._get_next_milestone(stage, runway_data['months_with_growth'])
        }
    
    def _calculate_health_score(self, runway_data: Dict, stage: str) -> int:
        """Расчет оценки здоровья (0-100)"""
        months = runway_data['months_with_growth']
        thresholds = self.stage_thresholds.get(stage, self.stage_thresholds["pre_seed"])
        
        if months >= thresholds['good']:
            return 100
        elif months >= thresholds['warning']:
            # Линейная шкала от warning до good
            return int(60 + 40 * (months - thresholds['warning']) / (thresholds['good'] - thresholds['warning']))
        elif months >= thresholds['critical']:
            # Линейная шкала от critical до warning
            return int(30 + 30 * (months - thresholds['critical']) / (thresholds['warning'] - thresholds['critical']))
        else:
            # Ниже critical
            return int(30 * months / thresholds['critical'])
    
    def _get_next_milestone(self, stage: str, months: float) -> str:
        """Получение следующего ключевого этапа"""
        milestones = {
            "idea": "Запустить MVP и получить первые反馈",
            "pre_seed": "Достичь MRR $10k и подготовить seed раунд",
            "seed": "Достичь MRR $100k и подготовить Series A",
            "series_a": "Достичь MRR $1M и выйти на новые рынки",
            "series_b": "Достичь прибыльности и подготовить Series C",
            "series_c": "Подготовиться к IPO или стратегической сделке",
            "series_d": "Провести IPO",
            "public": "Показать устойчивый квартальный рост"
        }
        
        base_milestone = milestones.get(stage, milestones["pre_seed"])
        
        if months < 6:
            return f"СРОЧНО: {base_milestone}"
        else:
            return base_milestone