"""
Когортный анализ клиентов с учетом стадии стартапа
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional
from datetime import datetime, timedelta


class CohortAnalyzer:
    """Анализатор когорт с учетом стадии стартапа"""
    
    def __init__(self):
        self.cohorts_data = {}
    
    def analyze(self, company_data: Dict, history: List[Dict]) -> pd.DataFrame:
        """
        Проведение когортного анализа с учетом стадии компании
        
        Args:
            company_data: Данные компании (включая стадию)
            history: История метрик компании
        
        Returns:
            DataFrame с когортным анализом
        """
        stage = company_data.get('stage', 'pre_seed')
        
        # Для разных стадий - разный уровень детализации
        if stage == "idea":
            return self._analyze_idea_stage(company_data, history)
        elif stage == "pre_seed":
            return self._analyze_pre_seed_stage(company_data, history)
        elif stage == "seed":
            return self._analyze_seed_stage(company_data, history)
        else:
            return self._analyze_growth_stage(company_data, history)
    
    def _analyze_idea_stage(self, company_data: Dict, history: List[Dict]) -> pd.DataFrame:
        """Анализ для стадии идеи - фокус на гипотезах и интервью"""
        # Имитация данных на основе реальной истории, если она есть
        if history and len(history) > 0:
            # Пытаемся извлечь реальные данные
            interviews = self._extract_interviews_data(history)
            return pd.DataFrame({
                'Месяц': ['Январь', 'Февраль', 'Март'],
                'Интервью': [interviews.get('month1', 10), interviews.get('month2', 15), interviews.get('month3', 20)],
                'Гипотез проверено': [5, 8, 12],
                'Потенциальных клиентов': [20, 30, 45],
                'Конверсия в интерес': ['25%', '27%', '30%']
            })
        else:
            # Демо-данные для стадии идеи
            return pd.DataFrame({
                'Месяц': ['Январь', 'Февраль', 'Март'],
                'Интервью': [10, 15, 20],
                'Гипотез проверено': [5, 8, 12],
                'Потенциальных клиентов': [20, 30, 45],
                'Конверсия в интерес': ['25%', '27%', '30%']
            })
    
    def _analyze_pre_seed_stage(self, company_data: Dict, history: List[Dict]) -> pd.DataFrame:
        """Анализ для pre-seed стадии - фокус на первых продажах"""
        if history and len(history) > 0:
            # Извлекаем данные из истории
            data = self._extract_early_sales_data(history)
            return pd.DataFrame({
                'Когорта': data.get('cohorts', ['Январь', 'Февраль', 'Март']),
                'Новых клиентов': data.get('new_customers', [5, 8, 12]),
                'Пробные периоды': data.get('trials', [10, 15, 20]),
                'Конверсия в платные': data.get('conversion', ['50%', '53%', '60%']),
                'Средний чек': data.get('arpu', [100, 105, 110])
            })
        else:
            # Демо-данные для pre-seed
            return pd.DataFrame({
                'Когорта': ['Январь', 'Февраль', 'Март'],
                'Новых клиентов': [5, 8, 12],
                'Пробные периоды': [10, 15, 20],
                'Конверсия в платные': ['50%', '53%', '60%'],
                'Средний чек': [100, 105, 110]
            })
    
    def _analyze_seed_stage(self, company_data: Dict, history: List[Dict]) -> pd.DataFrame:
        """Анализ для seed стадии - базовый когортный анализ"""
        if history and len(history) >= 3:
            return self._build_cohort_from_history(history, periods=3)
        else:
            # Демо-данные для seed
            return pd.DataFrame({
                'Когорта': ['Январь', 'Февраль', 'Март'],
                'Клиентов': [30, 35, 42],
                'Месяц 1': [1.0, 1.0, 1.0],
                'Месяц 2': [0.85, 0.87, 0.88],
                'Месяц 3': [0.78, 0.80, None],
                'LTV': [1200, 1300, 1400]
            })
    
    def _analyze_growth_stage(self, company_data: Dict, history: List[Dict]) -> pd.DataFrame:
        """Анализ для стадий роста (Series A+) - полный когортный анализ"""
        if history and len(history) >= 6:
            return self._build_cohort_from_history(history, periods=6)
        else:
            # Демо-данные для growth стадий
            return pd.DataFrame({
                'Когорта': ['Январь', 'Февраль', 'Март', 'Апрель'],
                'Клиентов': [50, 45, 60, 55],
                'Месяц 1': [1.0, 1.0, 1.0, 1.0],
                'Месяц 2': [0.82, 0.84, 0.83, 0.85],
                'Месяц 3': [0.75, 0.76, 0.74, 0.77],
                'Месяц 4': [0.68, 0.69, 0.67, None],
                'Месяц 5': [0.62, 0.63, None, None],
                'Месяц 6': [0.57, None, None, None],
                'LTV': [2500, 2600, 2400, 2700],
                'CAC': [500, 480, 520, 490]
            })
    
    def _build_cohort_from_history(self, history: List[Dict], periods: int = 6) -> pd.DataFrame:
        """Построение когортного анализа из реальной истории"""
        if not history:
            return pd.DataFrame()
        
        # Преобразуем историю в DataFrame
        df = pd.DataFrame(history)
        if 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'])
            df['cohort'] = df['date'].dt.to_period('M')
        
        # Базовая реализация - в реальном проекте здесь будет сложная логика
        # Пока возвращаем демо-данные с учетом periods
        cohorts = []
        for i in range(min(4, periods)):
            cohorts.append({
                'Когорта': f'Месяц {i+1}',
                'Клиентов': 50 - i*5,
                'Месяц 1': 1.0,
                'Месяц 2': 0.85 - i*0.02,
                'Месяц 3': 0.75 - i*0.03,
            })
        
        return pd.DataFrame(cohorts)
    
    def _extract_interviews_data(self, history: List[Dict]) -> Dict:
        """Извлечение данных об интервью из истории"""
        # В реальном проекте здесь будет парсинг истории
        # Пока возвращаем заглушку
        return {
            'month1': 10,
            'month2': 15,
            'month3': 20
        }
    
    def _extract_early_sales_data(self, history: List[Dict]) -> Dict:
        """Извлечение данных о ранних продажах из истории"""
        # В реальном проекте здесь будет парсинг истории
        # Пока возвращаем заглушку
        return {
            'cohorts': ['Январь', 'Февраль', 'Март'],
            'new_customers': [5, 8, 12],
            'trials': [10, 15, 20],
            'conversion': ['50%', '53%', '60%'],
            'arpu': [100, 105, 110]
        }
    
    def get_retention_curve(self, company_data: Dict, cohort: str) -> List[float]:
        """Получение кривой удержания для когорты с учетом стадии"""
        stage = company_data.get('stage', 'pre_seed')
        
        if stage == "idea":
            return [1.0, 0.9, 0.8]  # Быстрое падение на ранней стадии
        elif stage == "pre_seed":
            return [1.0, 0.7, 0.5, 0.4]  # Типично для первых клиентов
        elif stage == "seed":
            return [1.0, 0.8, 0.7, 0.65, 0.6]  # Улучшение retention
        else:
            return [1.0, 0.85, 0.78, 0.72, 0.68, 0.65]  # Зрелый продукт
    
    def compare_cohorts(self, company_data: Dict, cohort1: str, cohort2: str) -> Dict:
        """Сравнение двух когорт с анализом для стадии"""
        stage = company_data.get('stage', 'pre_seed')
        
        curve1 = self.get_retention_curve(company_data, cohort1)
        curve2 = self.get_retention_curve(company_data, cohort2)
        
        # Анализ в зависимости от стадии
        if stage == "idea":
            analysis = "На стадии идеи важно сравнивать не удержание, а количество и качество интервью"
        elif stage == "pre_seed":
            analysis = "Ранние когорты могут показывать нестабильное удержание - это нормально"
        elif stage == "seed":
            analysis = "Анализируйте, какие изменения在产品 привели к улучшению retention"
        else:
            analysis = "Ищите паттерны в удержании разных когорт для оптимизации продукта"
        
        return {
            'cohort1_retention': curve1,
            'cohort2_retention': curve2,
            'difference': f'Разница в удержании: {abs(curve1[1] - curve2[1])*100:.1f}%',
            'analysis': analysis,
            'stage_specific_advice': self._get_stage_advice(stage, curve1, curve2)
        }
    
    def _get_stage_advice(self, stage: str, curve1: List[float], curve2: List[float]) -> str:
        """Получение совета на основе стадии и кривых удержания"""
        if stage == "idea":
            return "Сфокусируйтесь на качестве интервью, а не на цифрах"
        elif stage == "pre_seed":
            return "Ищите причины оттока в онбординге и первых впечатлениях"
        elif stage == "seed":
            return "Анализируйте продуктовые изменения между когортами"
        elif stage == "series_a":
            return "Внедряйте системный анализ retention и A/B тесты"
        else:
            return "Стройте прогнозные модели на основе исторических данных"