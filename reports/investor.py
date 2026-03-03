"""
Отчет для инвесторов
С поддержкой всех стадий и множества компаний
"""

from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import json
import uuid
from dataclasses import dataclass, asdict

from config.constants import StartupStage, STAGE_THRESHOLDS


@dataclass
class InvestorMetrics:
    """Ключевые метрики для инвесторов"""
    # Основные метрики
    mrr: float
    arr: float
    customers: int
    cac: float
    ltv: float
    churn: float
    runway: float
    burn_rate: float
    cash_balance: float
    
    # Производные метрики
    ltv_cac_ratio: float
    payback_period: float
    gross_margin: float
    magic_number: float = 0.0
    net_dollar_retention: float = 0.0
    
    # Метрики роста
    mrr_growth_monthly: float
    mrr_growth_quarterly: float
    customer_growth: float
    
    # Дата
    as_of_date: str = datetime.now().strftime("%Y-%m-%d")
    
    @classmethod
    def from_company_data(cls, company_data: Dict, history: List[Dict]) -> 'InvestorMetrics':
        """Создание метрик из данных компании и истории"""
        # Основные метрики
        mrr = company_data.get('mrr', 0)
        customers = company_data.get('customers', 0)
        cac = company_data.get('cac', 1)
        ltv = company_data.get('ltv', 0)
        churn = company_data.get('churn', 0)
        cash = company_data.get('cash_balance', 0)
        burn = company_data.get('monthly_burn', 0)
        
        # Расчет производных
        arr = mrr * 12
        ltv_cac_ratio = ltv / cac if cac > 0 else 0
        payback_period = cac / (mrr / customers) if customers > 0 and mrr > 0 else 0
        runway = cash / burn if burn > 0 else 999
        
        # Расчет роста из истории
        mrr_growth_monthly = 0
        mrr_growth_quarterly = 0
        customer_growth = 0
        
        if len(history) >= 2:
            last_month = history[-1]
            prev_month = history[-2]
            mrr_growth_monthly = ((last_month.get('mrr', 0) - prev_month.get('mrr', 0)) / 
                                 prev_month.get('mrr', 1)) * 100
        
        if len(history) >= 3:
            current = history[-1].get('mrr', 0)
            three_months_ago = history[-3].get('mrr', 1)
            mrr_growth_quarterly = ((current - three_months_ago) / three_months_ago) * 100
        
        if len(history) >= 2:
            last_cust = history[-1].get('customers', 0)
            prev_cust = history[-2].get('customers', 1)
            customer_growth = ((last_cust - prev_cust) / prev_cust) * 100
        
        return cls(
            mrr=mrr,
            arr=arr,
            customers=customers,
            cac=cac,
            ltv=ltv,
            churn=churn,
            runway=runway,
            burn_rate=burn,
            cash_balance=cash,
            ltv_cac_ratio=ltv_cac_ratio,
            payback_period=payback_period,
            gross_margin=company_data.get('gross_margin', 0) * 100,
            magic_number=company_data.get('magic_number', 0),
            net_dollar_retention=company_data.get('net_dollar_retention', 0),
            mrr_growth_monthly=mrr_growth_monthly,
            mrr_growth_quarterly=mrr_growth_quarterly,
            customer_growth=customer_growth
        )
    
    def to_dict(self) -> Dict:
        """Конвертация в словарь"""
        return {k: v for k, v in asdict(self).items()}


class InvestorReport:
    """Генератор отчетов для инвесторов с учетом стадии"""
    
    def __init__(self, company_id: str, company_data: Dict, 
                 history: List[Dict], plans: List[Dict] = None):
        """
        Args:
            company_id: ID компании
            company_data: Данные компании
            history: История метрик
            plans: Планы компании
        """
        self.company_id = company_id
        self.company_data = company_data
        self.history = history
        self.plans = plans or []
        self.metrics = InvestorMetrics.from_company_data(company_data, history)
        self.stage = company_data.get('stage', 'pre_seed')
        
    def generate_summary(self) -> str:
        """Генерация краткого саммари для инвесторов"""
        stage_desc = StartupStage.get_stage_description(self.stage)
        next_stage = StartupStage.get_next_stage(self.stage)
        
        # Получаем текущий активный план
        current_plan = next((p for p in self.plans if p.get('status') == 'active'), None)
        
        summary = f"""
╔══════════════════════════════════════════════════════════════════╗
║                    ИНВЕСТИЦИОННОЕ ПРЕДЛОЖЕНИЕ                    ║
║                         {self.company_data.get('name', 'Стартап').upper()}
╠══════════════════════════════════════════════════════════════════╣
║ СТАДИЯ: {self.stage.upper()} - {stage_desc}
║ ДАТА: {datetime.now().strftime('%d %B %Y')}
╠══════════════════════════════════════════════════════════════════╣
║                         КЛЮЧЕВЫЕ МЕТРИКИ                         ║
╠══════════════════════════════════════════════════════════════════╣
║ MRR: ${self.metrics.mrr:>12,.0f}      ARR: ${self.metrics.arr:>12,.0f}
║ Клиенты: {self.metrics.customers:>14,d}      CAC: ${self.metrics.cac:>13,.0f}
║ LTV: ${self.metrics.ltv:>14,.0f}      Churn: {self.metrics.churn*100:>11.1f}%
║ Runway: {self.metrics.runway:>11.1f} мес      Burn: ${self.metrics.burn_rate:>11,.0f}/мес
╠══════════════════════════════════════════════════════════════════╣
║                     ИНВЕСТИЦИОННЫЕ МЕТРИКИ                       ║
╠══════════════════════════════════════════════════════════════════╣
║ LTV/CAC: {self.metrics.ltv_cac_ratio:>12.1f}x      Payback: {self.metrics.payback_period:>10.1f} мес
║ Gross Margin: {self.metrics.gross_margin:>9.1f}%      Magic Number: {self.metrics.magic_number:>9.2f}
║ NDR: {self.metrics.net_dollar_retention:>15.1f}%
╠══════════════════════════════════════════════════════════════════╣
║                           ДИНАМИКА                               ║
╠══════════════════════════════════════════════════════════════════╣
║ Рост MRR (мес): {self.metrics.mrr_growth_monthly:>+8.1f}%      Рост MRR (квартал): {self.metrics.mrr_growth_quarterly:>+5.1f}%
║ Рост клиентов: {self.metrics.customer_growth:>+8.1f}%
╠══════════════════════════════════════════════════════════════════╣
║                           СЛЕДУЮЩИЕ ШАГИ                         ║
╠══════════════════════════════════════════════════════════════════╣
║ Следующая стадия: {next_stage.upper()}
"""
        
        if current_plan:
            summary += f"║ Текущий план: {current_plan.get('name')}\n"
        
        summary += "╚══════════════════════════════════════════════════════════════════╝"
        
        return summary
    
    def generate_pitch_deck_summary(self) -> Dict:
        """Генерация саммари для питч-дека"""
        
        # Анализ стадии для рекомендаций
        stage_advice = self._get_stage_specific_advice()
        
        # Прогноз на 12 месяцев
        forecast = self._generate_forecast()
        
        # Ключевые достижения из истории
        achievements = self._extract_achievements()
        
        return {
            'company': {
                'name': self.company_data.get('name', ''),
                'stage': self.stage,
                'stage_description': StartupStage.get_stage_description(self.stage),
                'founded': self.company_data.get('created_at', ''),
                'team_size': self.company_data.get('team_size', 1),
                'location': self.company_data.get('location', 'Россия'),
                'website': self.company_data.get('website', ''),
            },
            'metrics_snapshot': self.metrics.to_dict(),
            'growth_metrics': {
                'mrr_growth_monthly': f"{self.metrics.mrr_growth_monthly:+.1f}%",
                'mrr_growth_quarterly': f"{self.metrics.mrr_growth_quarterly:+.1f}%",
                'customer_growth': f"{self.metrics.customer_growth:+.1f}%",
                'months_to_double': self._calculate_months_to_double(),
            },
            'competitive_advantages': self._get_competitive_advantages(),
            'market_position': {
                'market_size': self.company_data.get('market_size', 'Более $1B'),
                'competitors': self.company_data.get('competitors', []),
                'differentiators': self.company_data.get('differentiators', []),
            },
            'key_achievements': achievements,
            'next_milestones': stage_advice['milestones'],
            'investment_request': self._generate_investment_request(),
            'use_of_funds': self._generate_use_of_funds(),
            'forecast': forecast,
            'risks': self._generate_risks_analysis(),
            'stage_specific_advice': stage_advice['advice'],
            'generated_at': datetime.now().isoformat()
        }
    
    def generate_detailed_report(self) -> Dict:
        """Генерация детального отчета для due diligence"""
        return {
            'executive_summary': self.generate_summary(),
            'company_overview': self._get_company_overview(),
            'financial_analysis': self._get_financial_analysis(),
            'customer_analysis': self._get_customer_analysis(),
            'market_analysis': self._get_market_analysis(),
            'team_analysis': self._get_team_analysis(),
            'competitor_analysis': self._get_competitor_analysis(),
            'risk_assessment': self._get_risk_assessment(),
            'growth_strategy': self._get_growth_strategy(),
            'exit_strategy': self._get_exit_strategy(),
            'appendix': self._get_appendix()
        }
    
    def _get_company_overview(self) -> Dict:
        """Обзор компании"""
        return {
            'name': self.company_data.get('name', ''),
            'legal_name': self.company_data.get('legal_name', ''),
            'stage': self.stage,
            'description': self.company_data.get('description', ''),
            'problem': self.company_data.get('problem', ''),
            'solution': self.company_data.get('solution', ''),
            'business_model': self.company_data.get('business_model', 'SaaS'),
            'founded_date': self.company_data.get('created_at', ''),
            'team_size': self.company_data.get('team_size', 1),
            'location': self.company_data.get('location', ''),
            'website': self.company_data.get('website', ''),
        }
    
    def _get_financial_analysis(self) -> Dict:
        """Финансовый анализ"""
        return {
            'current_metrics': self.metrics.to_dict(),
            'historical_performance': self._get_historical_performance(),
            'unit_economics': {
                'ltv_cac_ratio': self.metrics.ltv_cac_ratio,
                'payback_period': self.metrics.payback_period,
                'gross_margin': self.metrics.gross_margin,
                'magic_number': self.metrics.magic_number,
            },
            'runway_analysis': {
                'current_runway': self.metrics.runway,
                'cash_balance': self.metrics.cash_balance,
                'burn_rate': self.metrics.burn_rate,
                'runway_by_scenario': self._calculate_runway_scenarios(),
            },
            'projections': self._generate_detailed_forecast(),
        }
    
    def _get_customer_analysis(self) -> Dict:
        """Анализ клиентов"""
        return {
            'total_customers': self.metrics.customers,
            'customer_growth': self.metrics.customer_growth,
            'ltv': self.metrics.ltv,
            'churn': self.metrics.churn,
            'cac': self.metrics.cac,
            'customer_segments': self.company_data.get('customer_segments', []),
            'top_customers': self.company_data.get('top_customers', [])[:5],
            'retention_curve': self._calculate_retention_curve(),
        }
    
    def _get_market_analysis(self) -> Dict:
        """Анализ рынка"""
        return {
            'market_size': self.company_data.get('market_size', ''),
            'market_growth': self.company_data.get('market_growth', ''),
            'target_segment': self.company_data.get('target_segment', ''),
            'market_trends': self.company_data.get('market_trends', []),
            'regulatory_environment': self.company_data.get('regulatory', ''),
        }
    
    def _get_team_analysis(self) -> Dict:
        """Анализ команды"""
        return {
            'size': self.company_data.get('team_size', 1),
            'key_people': self.company_data.get('key_people', []),
            'advisors': self.company_data.get('advisors', []),
            'open_positions': self.company_data.get('open_positions', []),
            'team_strengths': self.company_data.get('team_strengths', []),
        }
    
    def _get_competitor_analysis(self) -> Dict:
        """Анализ конкурентов"""
        return {
            'direct_competitors': self.company_data.get('direct_competitors', []),
            'indirect_competitors': self.company_data.get('indirect_competitors', []),
            'competitive_advantages': self._get_competitive_advantages(),
            'barriers_to_entry': self.company_data.get('barriers', []),
            'moat': self.company_data.get('moat', ''),
        }
    
    def _get_risk_assessment(self) -> Dict:
        """Оценка рисков"""
        risks = []
        
        # Анализ рисков на основе метрик
        if self.metrics.runway < 6:
            risks.append({
                'risk': 'Короткий runway',
                'severity': 'HIGH',
                'mitigation': 'Срочный фандрайзинг или сокращение расходов'
            })
        
        if self.metrics.churn > 0.05:
            risks.append({
                'risk': 'Высокий отток',
                'severity': 'HIGH',
                'mitigation': 'Улучшение продукта и клиентского сервиса'
            })
        
        if self.metrics.ltv_cac_ratio < 3:
            risks.append({
                'risk': 'Слабая unit-экономика',
                'severity': 'MEDIUM',
                'mitigation': 'Оптимизация CAC и увеличение LTV'
            })
        
        # Стадия-специфичные риски
        stage_risks = self._get_stage_specific_risks()
        risks.extend(stage_risks)
        
        return risks
    
    def _get_growth_strategy(self) -> Dict:
        """Стратегия роста"""
        next_stage = StartupStage.get_next_stage(self.stage)
        
        strategies = {
            "idea": "Фокус на валидации гипотез и поиске первых клиентов",
            "pre_seed": "Поиск repeatable sales process и улучшение продукта",
            "seed": "Масштабирование продаж и улучшение retention",
            "series_a": "Географическая экспансия и построение отделов",
            "series_b": "Международная экспансия и M&A",
            "series_c": "Подготовка к IPO и выход на прибыльность",
            "series_d": "Pre-IPO подготовка",
            "public": "Устойчивый рост и работа с акционерами"
        }
        
        return {
            'current_focus': strategies.get(self.stage, ''),
            'next_stage': next_stage,
            'key_initiatives': self._get_key_initiatives(),
            'timeline': self._generate_timeline(),
        }
    
    def _get_exit_strategy(self) -> Dict:
        """Стратегия выхода"""
        possible_exits = ['IPO', 'M&A', 'Secondary sale']
        
        # В зависимости от стадии
        if self.stage in ['series_c', 'series_d']:
            primary_exit = 'IPO'
        elif self.stage in ['series_a', 'series_b']:
            primary_exit = 'M&A'
        else:
            primary_exit = 'M&A или Secondary'
        
        return {
            'possible_exits': possible_exits,
            'primary_exit': primary_exit,
            'expected_timeline': '3-5 лет',
            'comparable_exits': self.company_data.get('comparable_exits', []),
        }
    
    def _get_appendix(self) -> Dict:
        """Приложение с дополнительными данными"""
        return {
            'historical_data': self.history[-12:] if self.history else [],
            'plans': self.plans,
            'cap_table': self.company_data.get('cap_table', {}),
            'patents': self.company_data.get('patents', []),
            'partners': self.company_data.get('partners', []),
            'press': self.company_data.get('press', []),
        }
    
    def _get_historical_performance(self) -> List[Dict]:
        """Историческая динамика метрик"""
        if len(self.history) < 2:
            return []
        
        return [
            {
                'date': entry.get('date'),
                'mrr': entry.get('mrr', 0),
                'customers': entry.get('customers', 0),
                'cash': entry.get('cash', 0),
            }
            for entry in self.history[-6:]  # последние 6 месяцев
        ]
    
    def _calculate_retention_curve(self) -> List[float]:
        """Расчет кривой удержания"""
        # В реальном проекте здесь будет сложный расчет
        # Пока возвращаем демо-данные
        return [1.0, 0.85, 0.75, 0.68, 0.62, 0.57]
    
    def _calculate_months_to_double(self) -> float:
        """Расчет месяцев до удвоения MRR"""
        if self.metrics.mrr_growth_monthly <= 0:
            return 999
        
        # Правило 72
        return 72 / self.metrics.mrr_growth_monthly
    
    def _calculate_runway_scenarios(self) -> Dict:
        """Расчет runway по сценариям"""
        cash = self.metrics.cash_balance
        burn = self.metrics.burn_rate
        
        return {
            'current': cash / burn if burn > 0 else 999,
            'with_growth': self._calculate_runway_with_growth(),
            'with_cost_cut': cash / (burn * 0.7) if burn > 0 else 999,
            'with_investment': (cash + 500000) / burn if burn > 0 else 999,
        }
    
    def _calculate_runway_with_growth(self) -> float:
        """Расчет runway с учетом роста MRR"""
        cash = self.metrics.cash_balance
        burn = self.metrics.burn_rate
        mrr = self.metrics.mrr
        
        months = 0
        remaining = cash
        current_mrr = mrr
        
        while remaining > 0 and months < 60:
            remaining = remaining + current_mrr - burn
            months += 1
            current_mrr *= 1.1  # 10% рост в месяц
            
            if remaining <= 0:
                break
        
        return months
    
    def _generate_forecast(self) -> Dict:
        """Прогноз на 12 месяцев"""
        forecast = []
        mrr = self.metrics.mrr
        customers = self.metrics.customers
        
        growth_rate = 0.15 if self.stage in ['pre_seed', 'seed'] else 0.10
        
        for i in range(12):
            mrr *= (1 + growth_rate)
            customers = int(customers * (1 + growth_rate * 0.8))
            
            forecast.append({
                'month': i + 1,
                'mrr': mrr,
                'customers': customers,
                'arr': mrr * 12,
            })
        
        return forecast
    
    def _generate_detailed_forecast(self) -> Dict:
        """Детальный прогноз"""
        return {
            'year1': self._generate_forecast(),
            'year2': [],  # можно добавить
            'year3': [],  # можно добавить
            'assumptions': {
                'growth_rate': '15% monthly for pre-seed/seed, 10% for later stages',
                'churn': f'{self.metrics.churn*100:.1f}%',
                'cac': f'${self.metrics.cac:.0f}',
            }
        }
    
    def _get_competitive_advantages(self) -> List[str]:
        """Получение конкурентных преимуществ"""
        advantages = []
        
        if self.metrics.ltv_cac_ratio > 3:
            advantages.append(f"Отличная unit-экономика (LTV/CAC = {self.metrics.ltv_cac_ratio:.1f}x)")
        
        if self.metrics.churn < 0.03:
            advantages.append(f"Низкий отток ({self.metrics.churn*100:.1f}%)")
        
        if self.metrics.gross_margin > 70:
            advantages.append(f"Высокая маржинальность ({self.metrics.gross_margin:.1f}%)")
        
        if self.metrics.mrr_growth_monthly > 20:
            advantages.append(f"Быстрый рост ({self.metrics.mrr_growth_monthly:+.1f}% в месяц)")
        
        return advantages or [
            'Сильная команда',
            'Растущий рынок',
            'Технологическое преимущество'
        ]
    
    def _extract_achievements(self) -> List[str]:
        """Извлечение достижений из истории"""
        achievements = []
        
        if self.history and len(self.history) >= 2:
            last = self.history[-1]
            first = self.history[0]
            
            mrr_growth = ((last.get('mrr', 0) - first.get('mrr', 1)) / first.get('mrr', 1)) * 100
            if mrr_growth > 100:
                achievements.append(f"Рост MRR на {mrr_growth:.0f}% за период")
        
        if self.metrics.customers > 0:
            achievements.append(f"{self.metrics.customers} платящих клиентов")
        
        if self.metrics.arr > 100000:
            achievements.append(f"ARR достиг ${self.metrics.arr:,.0f}")
        
        return achievements or [
            "Запуск продукта",
            "Первые продажи",
            "Формирование команды"
        ]
    
    def _generate_investment_request(self) -> Dict:
        """Генерация инвестиционного запроса"""
        # В зависимости от стадии
        stage_multipliers = {
            "idea": 0.5,
            "pre_seed": 1.0,
            "seed": 2.0,
            "series_a": 5.0,
            "series_b": 10.0,
            "series_c": 20.0,
        }
        
        multiplier = stage_multipliers.get(self.stage, 1.0)
        base_amount = 500000
        
        amount = int(base_amount * multiplier)
        valuation = int(amount * (4 + multiplier))  # примерная оценка
        
        return {
            'amount': amount,
            'valuation': valuation,
            'type': 'equity',
            'expected_close': (datetime.now() + timedelta(days=90)).strftime('%Y-%m-%d'),
        }
    
    def _generate_use_of_funds(self) -> Dict:
        """Распределение средств"""
        stage_focus = {
            "idea": {'product': 60, 'marketing': 20, 'operations': 20},
            "pre_seed": {'product': 50, 'marketing': 30, 'sales': 20},
            "seed": {'product': 40, 'marketing': 30, 'sales': 30},
            "series_a": {'product': 30, 'marketing': 40, 'sales': 30},
            "series_b": {'product': 25, 'marketing': 40, 'sales': 35},
            "series_c": {'product': 20, 'marketing': 40, 'sales': 40},
        }
        
        return stage_focus.get(self.stage, stage_focus['pre_seed'])
    
    def _generate_risks_analysis(self) -> List[Dict]:
        """Анализ рисков"""
        risks = [
            {
                'risk': 'Конкуренция',
                'probability': 'MEDIUM',
                'impact': 'HIGH',
                'mitigation': 'Уникальная технология, быстрый захват рынка'
            },
            {
                'risk': 'Рыночные изменения',
                'probability': 'LOW',
                'impact': 'HIGH',
                'mitigation': 'Диверсификация, адаптивность'
            },
        ]
        
        if self.metrics.runway < 12:
            risks.append({
                'risk': 'Финансирование',
                'probability': 'HIGH',
                'impact': 'CRITICAL',
                'mitigation': 'Заблаговременный фандрайзинг'
            })
        
        return risks
    
    def _get_key_initiatives(self) -> List[str]:
        """Ключевые инициативы"""
        initiatives = {
            "idea": [
                "Проведение клиентских интервью",
                "Создание MVP",
                "Поиск первых клиентов"
            ],
            "pre_seed": [
                "Увеличение MRR до $10k",
                "Оптимизация CAC",
                "Улучшение онбординга"
            ],
            "seed": [
                "Достижение LTV/CAC > 3",
                "Снижение churn до 5%",
                "Подготовка к Series A"
            ],
            "series_a": [
                "Географическая экспансия",
                "Построение отдела продаж",
                "Автоматизация процессов"
            ],
            "series_b": [
                "Международная экспансия",
                "M&A opportunities",
                "Усиление команды"
            ],
            "series_c": [
                "IPO readiness",
                "Выход на прибыльность",
                "Корпоративное управление"
            ]
        }
        
        return initiatives.get(self.stage, initiatives['pre_seed'])
    
    def _generate_timeline(self) -> List[Dict]:
        """Генерация таймлайна"""
        today = datetime.now()
        
        return [
            {
                'quarter': 'Q1',
                'start': today.strftime('%Y-%m-%d'),
                'end': (today + timedelta(days=90)).strftime('%Y-%m-%d'),
                'milestones': self._get_key_initiatives()[:2]
            },
            {
                'quarter': 'Q2',
                'start': (today + timedelta(days=91)).strftime('%Y-%m-%d'),
                'end': (today + timedelta(days=180)).strftime('%Y-%m-%d'),
                'milestones': self._get_key_initiatives()[2:4] if len(self._get_key_initiatives()) > 3 else ['Рост метрик']
            }
        ]
    
    def _get_stage_specific_advice(self) -> Dict:
        """Получение совета для стадии"""
        advice = {
            "idea": {
                'advice': 'Фокус на валидации проблемы. Не пишите код, пока не проверите гипотезы.',
                'milestones': ['30 интервью', 'MVP', 'Первые 10 потенциальных клиентов']
            },
            "pre_seed": {
                'advice': 'Главное - первые продажи. Ищите repeatable sales process.',
                'milestones': ['MRR $10k', 'CAC < LTV/3', '10+ клиентов']
            },
            "seed": {
                'advice': 'Ищите product-market fit через retention. Стройте систему.',
                'milestones': ['LTV/CAC > 3', 'Churn < 5%', 'MRR $100k']
            },
            "series_a": {
                'advice': 'Масштабируйте то, что работает. Стройте отделы.',
                'milestones': ['MRR $500k', 'Gross margin > 70%', 'Team 20+']
            },
        }
        
        return advice.get(self.stage, advice['pre_seed'])
    
    def _get_stage_specific_risks(self) -> List[Dict]:
        """Риски для конкретной стадии"""
        risks = {
            "idea": [{
                'risk': 'Рыночный риск',
                'severity': 'HIGH',
                'mitigation': 'Быстрая валидация гипотез'
            }],
            "pre_seed": [{
                'risk': 'Продуктовый риск',
                'severity': 'HIGH',
                'mitigation': 'Итерации с первыми клиентами'
            }],
            "seed": [{
                'risk': 'Риск масштабирования',
                'severity': 'MEDIUM',
                'mitigation': 'Построение систем и процессов'
            }],
            "series_a": [{
                'risk': 'Операционный риск',
                'severity': 'MEDIUM',
                'mitigation': 'Автоматизация и делегирование'
            }],
        }
        
        return risks.get(self.stage, [])
    
    def export_to_pdf(self) -> bytes:
        """Экспорт в PDF (заглушка)"""
        # В реальном проекте здесь будет генерация PDF
        return json.dumps(self.generate_pitch_deck_summary(), indent=2).encode()