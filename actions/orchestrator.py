"""
Оркестратор действий - связывает рекомендации с задачами
С учетом стадии стартапа и контекста компании
"""

from typing import Dict, List, Optional
from datetime import datetime
from .tasks import TaskManager
from .templates import ActionTemplates
from config.constants import StartupStage, STAGE_THRESHOLDS


class ActionOrchestrator:
    """Оркестратор действий с учетом стадии стартапа"""
    
    def __init__(self):
        self.task_manager = TaskManager()
        self.templates = ActionTemplates()
        self.action_history = []
    
    def process_recommendations(self, recommendations: List[Dict], company_data: Dict) -> List[Dict]:
        """
        Обработка рекомендаций и создание задач с учетом контекста компании
        
        Args:
            recommendations: Список рекомендаций
            company_data: Данные компании (включая стадию)
        
        Returns:
            Список созданных задач
        """
        created_tasks = []
        stage = company_data.get('stage', 'pre_seed')
        
        for rec in recommendations:
            if self._should_create_task(rec, company_data):
                # Адаптируем рекомендацию под стадию
                adapted_rec = self._adapt_recommendation_to_stage(rec, stage)
                task = self.task_manager.create_from_recommendation(adapted_rec, company_data)
                created_tasks.append(task)
                
                # Логируем создание задачи
                self.action_history.append({
                    'timestamp': datetime.now().isoformat(),
                    'recommendation_id': rec.get('id'),
                    'task_id': task['id'],
                    'stage': stage
                })
        
        return created_tasks
    
    def _should_create_task(self, recommendation: Dict, company_data: Dict) -> bool:
        """Проверка, нужно ли создавать задачу с учетом контекста"""
        # Не создаем задачу, если рекомендация уже обработана
        if recommendation.get('processed', False):
            return False
        
        # Всегда создаем задачи для критических рекомендаций
        if recommendation.get('priority') == 'critical':
            return True
        
        # Учитываем стадию для приоритетов
        stage = company_data.get('stage', 'pre_seed')
        priority = recommendation.get('priority', 'medium')
        
        # Для ранних стадий более агрессивно создаем задачи
        if stage in ['idea', 'pre_seed'] and priority in ['high', 'critical']:
            return True
        
        # Для зрелых стадий более избирательно
        if stage in ['series_c', 'series_d', 'public'] and priority != 'critical':
            return False
        
        return True
    
    def _adapt_recommendation_to_stage(self, recommendation: Dict, stage: str) -> Dict:
        """Адаптация рекомендации под конкретную стадию"""
        adapted = recommendation.copy()
        
        # Адаптируем описание под стадию
        stage_descriptions = {
            "idea": " (на стадии идеи важно быстро проверять гипотезы)",
            "pre_seed": " (фокус на первых продажах и валидации)",
            "seed": " (ищем product-market fit)",
            "series_a": " (масштабируемся)",
            "series_b": " (ускоряем рост)",
            "series_c": " (оптимизируем операции)",
            "series_d": " (готовимся к IPO)",
            "public": " (работаем с публичным рынком)"
        }
        
        suffix = stage_descriptions.get(stage, "")
        adapted['description'] = recommendation.get('description', '') + suffix
        
        # Адаптируем дедлайн под стадию
        if 'due_date' in adapted:
            # Для ранних стадий дедлайны короче
            if stage in ['idea', 'pre_seed']:
                # Уже установлено в 3 дня
                pass
            elif stage in ['seed', 'series_a']:
                # Немного длиннее
                pass
            elif stage in ['series_b', 'series_c']:
                # Еще длиннее для сложных задач
                pass
        
        return adapted
    
    def get_next_actions(self, company_data: Dict) -> List[Dict]:
        """
        Получение следующих действий на основе контекста компании и стадии
        
        Args:
            company_data: Данные компании
        
        Returns:
            Список рекомендуемых действий
        """
        actions = []
        stage = company_data.get('stage', 'pre_seed')
        
        # Проверяем различные метрики и добавляем соответствующие действия
        metrics_checkers = [
            self._check_runway,
            self._check_churn,
            self._check_cac,
            self._check_growth,
            self._check_stage_specific
        ]
        
        for checker in metrics_checkers:
            actions.extend(checker(company_data))
        
        # Сортируем по приоритету
        return self._prioritize_actions(actions, stage)
    
    def _check_runway(self, company_data: Dict) -> List[Dict]:
        """Проверка runway и добавление действий"""
        actions = []
        runway = company_data.get('runway', 12)
        stage = company_data.get('stage', 'pre_seed')
        
        # Получаем пороги для стадии
        thresholds = STAGE_THRESHOLDS.get(stage, STAGE_THRESHOLDS['pre_seed'])['runway']
        
        if runway <= thresholds['critical']:
            actions.extend(self.templates.get_critical_runway_actions(stage))
        elif runway <= thresholds['warning']:
            actions.extend(self.templates.get_warning_runway_actions(stage))
        
        return actions
    
    def _check_churn(self, company_data: Dict) -> List[Dict]:
        """Проверка churn и добавление действий"""
        actions = []
        churn = company_data.get('churn', 0)
        stage = company_data.get('stage', 'pre_seed')
        
        thresholds = STAGE_THRESHOLDS.get(stage, STAGE_THRESHOLDS['pre_seed'])['churn']
        
        if thresholds['critical'] and churn > thresholds['critical']:
            actions.extend(self.templates.get_critical_churn_actions(stage))
        elif thresholds['warning'] and churn > thresholds['warning']:
            actions.extend(self.templates.get_warning_churn_actions(stage))
        
        return actions
    
    def _check_cac(self, company_data: Dict) -> List[Dict]:
        """Проверка CAC и добавление действий"""
        actions = []
        cac = company_data.get('cac', 0)
        ltv = company_data.get('ltv', 1)
        stage = company_data.get('stage', 'pre_seed')
        
        if ltv > 0 and cac / ltv > 0.3:  # CAC больше 30% от LTV
            actions.extend(self.templates.get_cac_actions(stage))
        
        return actions
    
    def _check_growth(self, company_data: Dict) -> List[Dict]:
        """Проверка роста и добавление действий"""
        actions = []
        growth = company_data.get('mrr_growth', 0)
        stage = company_data.get('stage', 'pre_seed')
        
        if growth < 10:  # Меньше 10% роста в месяц
            actions.extend(self.templates.get_growth_actions(stage))
        
        return actions
    
    def _check_stage_specific(self, company_data: Dict) -> List[Dict]:
        """Проверка стадия-специфичных метрик"""
        actions = []
        stage = company_data.get('stage', 'pre_seed')
        
        # Стадия-специфичные проверки
        if stage == "idea":
            if company_data.get('interviews', 0) < 30:
                actions.extend(self.templates.get_idea_interview_actions())
        
        elif stage == "pre_seed":
            if company_data.get('customers', 0) < 10:
                actions.extend(self.templates.get_pre_seed_sales_actions())
        
        elif stage == "seed":
            if company_data.get('ltv_cac_ratio', 0) < 3:
                actions.extend(self.templates.get_seed_unit_economics_actions())
        
        elif stage == "series_a":
            if company_data.get('team_size', 0) < 20:
                actions.extend(self.templates.get_series_a_team_actions())
        
        return actions
    
    def _prioritize_actions(self, actions: List[Dict], stage: str) -> List[Dict]:
        """Приоритизация действий с учетом стадии"""
        # Базовая сортировка по приоритету
        priority_order = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3}
        
        # Для ранних стадий поднимаем приоритет действий по продукту
        if stage in ['idea', 'pre_seed']:
            for action in actions:
                if action.get('category') in ['product', 'validation']:
                    action['_sort_priority'] = -1
        
        # Для зрелых стадий поднимаем приоритет операционных действий
        elif stage in ['series_b', 'series_c', 'series_d']:
            for action in actions:
                if action.get('category') in ['operations', 'optimization']:
                    action['_sort_priority'] = -1
        
        return sorted(actions, 
                     key=lambda x: (
                         x.get('_sort_priority', 0),
                         priority_order.get(x.get('priority', 'medium'), 2)
                     ))
    
    def get_action_history(self, limit: int = 10) -> List[Dict]:
        """Получение истории действий"""
        return sorted(self.action_history, 
                     key=lambda x: x['timestamp'], 
                     reverse=True)[:limit]