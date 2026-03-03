"""
Расчет ключевых метрик с учетом стадии стартапа
Поддержка MRR, CAC, LTV, Churn и других метрик для всех стадий
"""

from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import numpy as np


class MetricsCalculator:
    """Калькулятор метрик с учетом стадии стартапа"""
    
    def __init__(self):
        self.metrics_history = []
        self.stage_specific_metrics = {
            "idea": ["interviews", "hypotheses_tested", "potential_clients"],
            "pre_seed": ["mrr", "cac", "trials", "trial_to_paid"],
            "seed": ["mrr", "cac", "ltv", "churn", "gross_margin"],
            "series_a": ["mrr", "cac", "ltv", "churn", "gross_margin", "payback_period"],
            "series_b": ["mrr", "cac", "ltv", "churn", "gross_margin", "payback_period", "burn_rate"],
            "series_c": ["mrr", "cac", "ltv", "churn", "gross_margin", "payback_period", "burn_rate", "arr"],
            "series_d": ["mrr", "cac", "ltv", "churn", "gross_margin", "payback_period", "burn_rate", "arr", "ebitda"],
            "public": ["mrr", "cac", "ltv", "churn", "gross_margin", "payback_period", "burn_rate", "arr", "ebitda", "eps"]
        }
    
    def calculate_metrics(self, company_data: Dict, stage: str) -> Dict[str, Any]:
        """
        Расчет всех метрик для компании с учетом стадии
        
        Args:
            company_data: Данные компании
            stage: Стадия развития
        
        Returns:
            Словарь со всеми рассчитанными метриками
        """
        metrics = {}
        
        # Базовые метрики для всех стадий
        metrics.update(self._calculate_base_metrics(company_data))
        
        # Метрики в зависимости от стадии
        if stage in ["idea"]:
            metrics.update(self._calculate_idea_metrics(company_data))
        elif stage in ["pre_seed"]:
            metrics.update(self._calculate_pre_seed_metrics(company_data))
        elif stage in ["seed"]:
            metrics.update(self._calculate_seed_metrics(company_data))
        elif stage in ["series_a", "series_b"]:
            metrics.update(self._calculate_series_a_metrics(company_data))
        elif stage in ["series_c", "series_d"]:
            metrics.update(self._calculate_series_c_metrics(company_data))
        elif stage in ["public"]:
            metrics.update(self._calculate_public_metrics(company_data))
        
        return metrics
    
    def _calculate_base_metrics(self, data: Dict) -> Dict:
        """Базовые метрики для всех стадий"""
        return {
            'cash_balance': data.get('cash_balance', 0),
            'monthly_burn': data.get('monthly_burn', 0),
            'team_size': data.get('team_size', 1),
            'runway': self._calculate_runway(data),
            'last_updated': datetime.now().isoformat()
        }
    
    def _calculate_idea_metrics(self, data: Dict) -> Dict:
        """Метрики для стадии идеи"""
        return {
            'interviews_conducted': data.get('interviews', 0),
            'hypotheses_tested': data.get('hypotheses', 0),
            'potential_clients': data.get('potential_clients', 0),
            'validation_score': self._calculate_validation_score(data),
            'next_milestone': 'Провести 30 интервью с клиентами'
        }
    
    def _calculate_pre_seed_metrics(self, data: Dict) -> Dict:
        """Метрики для pre-seed стадии"""
        mrr = data.get('mrr', 0)
        customers = data.get('customers', 0)
        marketing_cost = data.get('marketing_cost', 0)
        new_customers = data.get('new_customers', 0)
        
        cac = self.calculate_cac(marketing_cost, new_customers) if new_customers > 0 else 0
        trial_to_paid = self._calculate_trial_to_paid(data)
        
        return {
            'mrr': mrr,
            'arr': mrr * 12,
            'customers': customers,
            'cac': cac,
            'trial_to_paid': trial_to_paid,
            'avg_revenue_per_customer': mrr / customers if customers > 0 else 0,
            'mrr_growth': data.get('mrr_growth', 0),
            'next_milestone': 'Достичь MRR $10k и найти product-market fit'
        }
    
    def _calculate_seed_metrics(self, data: Dict) -> Dict:
        """Метрики для seed стадии"""
        mrr = data.get('mrr', 0)
        customers = data.get('customers', 0)
        churn = data.get('churn', 0)
        cac = data.get('cac', 0)
        
        ltv = self.calculate_ltv(mrr / customers if customers > 0 else 0, churn)
        gross_margin = self._calculate_gross_margin(data)
        
        return {
            'mrr': mrr,
            'arr': mrr * 12,
            'customers': customers,
            'cac': cac,
            'ltv': ltv,
            'ltv_cac_ratio': ltv / cac if cac > 0 else 0,
            'churn': churn,
            'gross_margin': gross_margin,
            'payback_period': cac / (mrr / customers) if customers > 0 and mrr > 0 else 0,
            'mrr_growth': data.get('mrr_growth', 0),
            'next_milestone': 'Достичь MRR $100k и подготовить Series A'
        }
    
    def _calculate_series_a_metrics(self, data: Dict) -> Dict:
        """Метрики для Series A стадии"""
        metrics = self._calculate_seed_metrics(data)
        metrics.update({
            'burn_rate': data.get('monthly_burn', 0),
            'runway_months': data.get('runway', 0),
            'fundraising_total': data.get('fundraising_total', 0),
            'valuation': data.get('valuation', 0),
            'magic_number': self._calculate_magic_number(data),
            'net_dollar_retention': self._calculate_ndr(data),
            'next_milestone': 'Масштабирование и выход на новые рынки'
        })
        return metrics
    
    def _calculate_series_c_metrics(self, data: Dict) -> Dict:
        """Метрики для Series C и D стадий"""
        metrics = self._calculate_series_a_metrics(data)
        metrics.update({
            'ebitda': self._calculate_ebitda(data),
            'ebitda_margin': self._calculate_ebitda_margin(data),
            'cash_flow': self._calculate_cash_flow(data),
            'next_milestone': 'Подготовка к IPO' if data.get('stage') == 'series_d' else 'Ускорение роста'
        })
        return metrics
    
    def _calculate_public_metrics(self, data: Dict) -> Dict:
        """Метрики для публичной компании"""
        metrics = self._calculate_series_c_metrics(data)
        metrics.update({
            'eps': self._calculate_eps(data),
            'pe_ratio': data.get('pe_ratio', 0),
            'market_cap': data.get('market_cap', 0),
            'dividend_yield': data.get('dividend_yield', 0),
            'next_milestone': 'Устойчивый рост и возврат акционерам'
        })
        return metrics
    
    def calculate_mrr(self, revenue_data: List[Dict]) -> float:
        """Расчет MRR из данных о доходах"""
        if not revenue_data:
            return 0
        return sum(d.get('amount', 0) for d in revenue_data)
    
    def calculate_cac(self, marketing_cost: float, new_customers: int) -> float:
        """Расчет CAC (Customer Acquisition Cost)"""
        if new_customers == 0:
            return 0
        return marketing_cost / new_customers
    
    def calculate_ltv(self, avg_revenue: float, churn_rate: float) -> float:
        """Расчет LTV (Lifetime Value)"""
        if churn_rate <= 0:
            return avg_revenue * 12 * 3  # Если нет churn, предполагаем 3 года
        return avg_revenue / churn_rate
    
    def calculate_churn(self, customers_start: int, customers_end: int, period_days: int = 30) -> float:
        """Расчет Churn rate с учетом периода"""
        if customers_start == 0:
            return 0
        
        # Нормализуем к месячному churn
        period_churn = (customers_start - customers_end) / customers_start
        monthly_churn = 1 - (1 - period_churn) ** (30 / period_days)
        
        return monthly_churn
    
    def _calculate_runway(self, data: Dict) -> float:
        """Расчет Runway в месяцах"""
        cash = data.get('cash_balance', 0)
        burn = data.get('monthly_burn', 0)
        
        if burn <= 0:
            return 999
        return cash / burn
    
    def _calculate_validation_score(self, data: Dict) -> float:
        """Оценка валидации для стадии идеи (0-100)"""
        interviews = data.get('interviews', 0)
        hypotheses = data.get('hypotheses', 0)
        potential = data.get('potential_clients', 0)
        
        score = min(interviews * 2, 30) + min(hypotheses * 5, 30) + min(potential, 40)
        return min(score, 100)
    
    def _calculate_trial_to_paid(self, data: Dict) -> float:
        """Конверсия из триала в платящих клиентов"""
        trials = data.get('trials', 0)
        paid = data.get('new_customers', 0)
        
        if trials == 0:
            return 0
        return paid / trials
    
    def _calculate_gross_margin(self, data: Dict) -> float:
        """Расчет валовой маржи"""
        revenue = data.get('mrr', 0) * 12
        cogs = data.get('cogs', 0)
        
        if revenue == 0:
            return 0
        return (revenue - cogs) / revenue
    
    def _calculate_magic_number(self, data: Dict) -> float:
        """Magic Number - эффективность sales & marketing"""
        # (Текущий квартальный MRR - Предыдущий квартальный MRR) * 4 / Расходы на S&M в предыдущем квартале
        # Упрощенная версия
        return data.get('magic_number', 0.8)
    
    def _calculate_ndr(self, data: Dict) -> float:
        """Net Dollar Retention"""
        # Упрощенная версия
        return data.get('ndr', 105) / 100
    
    def _calculate_ebitda(self, data: Dict) -> float:
        """Расчет EBITDA"""
        revenue = data.get('mrr', 0) * 12
        expenses = data.get('monthly_burn', 0) * 12
        return revenue - expenses
    
    def _calculate_ebitda_margin(self, data: Dict) -> float:
        """Маржа EBITDA"""
        ebitda = self._calculate_ebitda(data)
        revenue = data.get('mrr', 0) * 12
        
        if revenue == 0:
            return 0
        return ebitda / revenue
    
    def _calculate_cash_flow(self, data: Dict) -> float:
        """Денежный поток"""
        return data.get('cash_flow', 0)
    
    def _calculate_eps(self, data: Dict) -> float:
        """Earnings Per Share"""
        return data.get('eps', 0)
    
    def update_metrics(self, new_data: Dict, stage: str):
        """Обновление истории метрик с учетом стадии"""
        entry = {
            'date': datetime.now().isoformat(),
            'stage': stage,
            **new_data
        }
        self.metrics_history.append(entry)
        
        # Ограничиваем историю последними 100 записями
        if len(self.metrics_history) > 100:
            self.metrics_history = self.metrics_history[-100:]
    
    def get_metrics_history(self, metric_name: Optional[str] = None) -> List[Dict]:
        """Получение истории метрик"""
        if metric_name:
            return [{
                'date': entry['date'],
                metric_name: entry.get(metric_name, 0)
            } for entry in self.metrics_history]
        return self.metrics_history
    
    def get_stage_recommended_metrics(self, stage: str) -> List[str]:
        """Получение списка рекомендуемых метрик для стадии"""
        return self.stage_specific_metrics.get(stage, self.stage_specific_metrics["pre_seed"])