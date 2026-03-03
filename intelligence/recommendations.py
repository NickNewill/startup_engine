"""
Генератор рекомендаций на основе данных
С поддержкой всех стадий и множества компаний
"""

from typing import Dict, List, Optional, Any
from datetime import datetime
import uuid
from enum import Enum

from config.constants import StartupStage, STAGE_THRESHOLDS
from data.repository import Repository


class Priority(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class Category(str, Enum):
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
    STRATEGY = "strategy"


class RecommendationsGenerator:
    """Генератор рекомендаций с учетом стадии и контекста"""
    
    def __init__(self, company_id: Optional[str] = None):
        self.company_id = company_id
        self.repo = Repository()
        self.recommendations_history = []
        
        # Шаблоны рекомендаций для разных стадий
        self.stage_templates = {
            "idea": self._generate_idea_recommendations,
            "pre_seed": self._generate_pre_seed_recommendations,
            "seed": self._generate_seed_recommendations,
            "series_a": self._generate_series_a_recommendations,
            "series_b": self._generate_series_b_recommendations,
            "series_c": self._generate_series_c_recommendations,
            "series_d": self._generate_series_d_recommendations,
            "public": self._generate_public_recommendations
        }
    
    def set_company(self, company_id: str):
        """Установка текущей компании"""
        self.company_id = company_id
    
    def generate_from_metrics(self, metrics: Dict, stage: Optional[str] = None) -> List[Dict]:
        """
        Генерация рекомендаций на основе метрик и стадии
        
        Args:
            metrics: Метрики компании
            stage: Стадия (если не указана, берется из метрик)
        
        Returns:
            Список рекомендаций
        """
        if not metrics:
            return []
        
        stage = stage or metrics.get('stage', 'pre_seed')
        
        # Получаем генератор для стадии
        generator = self.stage_templates.get(stage, self._generate_pre_seed_recommendations)
        
        # Генерируем рекомендации
        recommendations = generator(metrics)
        
        # Добавляем общие рекомендации по метрикам
        recommendations.extend(self._generate_metric_based_recommendations(metrics, stage))
        
        # Сохраняем в историю
        for rec in recommendations:
            self._save_recommendation(rec)
        
        return recommendations
    
    def _generate_metric_based_recommendations(self, metrics: Dict, stage: str) -> List[Dict]:
        """Генерация рекомендаций на основе пороговых значений метрик"""
        recommendations = []
        thresholds = STAGE_THRESHOLDS.get(stage, STAGE_THRESHOLDS['pre_seed'])
        
        # Проверка Runway
        runway = metrics.get('runway', 12)
        runway_thresholds = thresholds.get('runway', {})
        if runway <= runway_thresholds.get('critical', 3):
            recommendations.append({
                'id': str(uuid.uuid4()),
                'title': '🔴 КРИТИЧЕСКИ: Runway на исходе',
                'description': f'У вас всего {runway:.1f} месяцев. Срочно: сократите расходы на 30%, заморозьте найм, начните фандрайзинг.',
                'category': Category.RUNWAY.value,
                'priority': Priority.CRITICAL.value,
                'action_plan': [
                    'Провести аудит всех расходов',
                    'Сократить неключевые затраты',
                    'Подготовить обновленный питч-дек',
                    'Начать переговоры с инвесторами'
                ],
                'metrics_to_track': ['runway', 'burn_rate'],
                'created_at': datetime.now().isoformat()
            })
        elif runway <= runway_thresholds.get('warning', 6):
            recommendations.append({
                'id': str(uuid.uuid4()),
                'title': '🟡 Runway требует внимания',
                'description': f'Runway {runway:.1f} месяцев. Пора начинать подготовку к следующему раунду.',
                'category': Category.RUNWAY.value,
                'priority': Priority.HIGH.value,
                'action_plan': [
                    'Обновить финансовую модель',
                    'Собрать ключевые метрики',
                    'Начать подготовку питч-дека'
                ],
                'metrics_to_track': ['runway', 'mrr_growth'],
                'created_at': datetime.now().isoformat()
            })
        
        # Проверка Churn
        churn = metrics.get('churn', 0)
        churn_thresholds = thresholds.get('churn', {})
        if churn_thresholds.get('critical') and churn > churn_thresholds['critical']:
            recommendations.append({
                'id': str(uuid.uuid4()),
                'title': '🔴 Критически высокий отток',
                'description': f'Отток {churn*100:.1f}% - это угроза для бизнеса.',
                'category': Category.CHURN.value,
                'priority': Priority.CRITICAL.value,
                'action_plan': [
                    'Позвонить 10 ушедшим клиентам',
                    'Проанализировать причины оттока',
                    'Улучшить онбординг',
                    'Внедрить систему удержания'
                ],
                'metrics_to_track': ['churn', 'retention'],
                'created_at': datetime.now().isoformat()
            })
        elif churn_thresholds.get('warning') and churn > churn_thresholds['warning']:
            recommendations.append({
                'id': str(uuid.uuid4()),
                'title': '🟡 Отток выше нормы',
                'description': f'Отток {churn*100:.1f}% требует анализа и действий.',
                'category': Category.CHURN.value,
                'priority': Priority.HIGH.value,
                'action_plan': [
                    'Провести опрос уходящих клиентов',
                    'Проанализировать воронку',
                    'Улучшить коммуникацию'
                ],
                'metrics_to_track': ['churn', 'nps'],
                'created_at': datetime.now().isoformat()
            })
        
        # Проверка LTV/CAC
        ltv = metrics.get('ltv', 0)
        cac = metrics.get('cac', 1)
        if ltv > 0 and cac > 0:
            ltv_cac = ltv / cac
            ltv_thresholds = thresholds.get('ltv_cac_ratio', {})
            if ltv_thresholds.get('critical') and ltv_cac < ltv_thresholds['critical']:
                recommendations.append({
                    'id': str(uuid.uuid4()),
                    'title': '🔴 Критически плохая экономика',
                    'description': f'LTV/CAC = {ltv_cac:.1f} - бизнес убыточен.',
                    'category': Category.CAC.value,
                    'priority': Priority.CRITICAL.value,
                    'action_plan': [
                        'Срочно поднять цены',
                        'Найти более дешевые каналы',
                        'Улучшить удержание',
                        'Пересмотреть бизнес-модель'
                    ],
                    'metrics_to_track': ['ltv', 'cac', 'ltv_cac_ratio'],
                    'created_at': datetime.now().isoformat()
                })
            elif ltv_thresholds.get('warning') and ltv_cac < ltv_thresholds['warning']:
                recommendations.append({
                    'id': str(uuid.uuid4()),
                    'title': '🟡 Unit-экономика слабая',
                    'description': f'LTV/CAC = {ltv_cac:.1f}. Нужно улучшать.',
                    'category': Category.CAC.value,
                    'priority': Priority.HIGH.value,
                    'action_plan': [
                        'Оптимизировать маркетинговые каналы',
                        'Работать над удержанием',
                        'Тестировать новые каналы'
                    ],
                    'metrics_to_track': ['ltv', 'cac', 'ltv_cac_ratio'],
                    'created_at': datetime.now().isoformat()
                })
        
        return recommendations
    
    def _generate_idea_recommendations(self, metrics: Dict) -> List[Dict]:
        """Рекомендации для стадии идеи"""
        recommendations = []
        interviews = metrics.get('interviews', 0)
        
        if interviews < 30:
            recommendations.append({
                'id': str(uuid.uuid4()),
                'title': '💡 Нужно больше клиентских интервью',
                'description': f'Проведено {interviews} интервью из 30 необходимых.',
                'category': Category.PRODUCT.value,
                'priority': Priority.HIGH.value,
                'action_plan': [
                    'Составить список из 50 потенциальных клиентов',
                    'Подготовить скрипт интервью',
                    'Проводить по 3 интервью в день',
                    'Записывать все инсайты'
                ],
                'metrics_to_track': ['interviews', 'hypotheses'],
                'created_at': datetime.now().isoformat()
            })
        
        if not metrics.get('mvp_ready'):
            recommendations.append({
                'id': str(uuid.uuid4()),
                'title': '🎯 Определите MVP',
                'description': 'Пора определить минимальный продукт для теста.',
                'category': Category.PRODUCT.value,
                'priority': Priority.CRITICAL.value,
                'action_plan': [
                    'Выделить 3 ключевые функции',
                    'Создать прототип',
                    'Найти 5 первых тестировщиков',
                    'Собрать обратную связь'
                ],
                'metrics_to_track': ['mvp_progress', 'feedback'],
                'created_at': datetime.now().isoformat()
            })
        
        return recommendations
    
    def _generate_pre_seed_recommendations(self, metrics: Dict) -> List[Dict]:
        """Рекомендации для pre-seed стадии"""
        recommendations = []
        customers = metrics.get('customers', 0)
        
        if customers < 10:
            recommendations.append({
                'id': str(uuid.uuid4()),
                'title': '🎯 Фокус на первых продажах',
                'description': f'У вас {customers} клиентов. Нужно 10 для валидации.',
                'category': Category.SALES.value,
                'priority': Priority.CRITICAL.value,
                'action_plan': [
                    'Продавать лично каждый день',
                    'Использовать один канал привлечения',
                    'Собирать обратную связь после каждой продажи',
                    'Итерировать продукт'
                ],
                'metrics_to_track': ['customers', 'mrr', 'feedback'],
                'created_at': datetime.now().isoformat()
            })
        
        return recommendations
    
    def _generate_seed_recommendations(self, metrics: Dict) -> List[Dict]:
        """Рекомендации для seed стадии"""
        recommendations = []
        
        if metrics.get('churn', 0) > 0.05:
            recommendations.append({
                'id': str(uuid.uuid4()),
                'title': '📊 Анализ retention',
                'description': 'Высокий отток мешает найти product-market fit.',
                'category': Category.CHURN.value,
                'priority': Priority.HIGH.value,
                'action_plan': [
                    'Построить когортный анализ',
                    'Найти ключевые точки отвала',
                    'Улучшить онбординг',
                    'Внедрить систему удержания'
                ],
                'metrics_to_track': ['churn', 'retention', 'nps'],
                'created_at': datetime.now().isoformat()
            })
        
        return recommendations
    
    def _generate_series_a_recommendations(self, metrics: Dict) -> List[Dict]:
        """Рекомендации для Series A стадии"""
        recommendations = []
        team_size = metrics.get('team_size', 1)
        
        if team_size < 15:
            recommendations.append({
                'id': str(uuid.uuid4()),
                'title': '👥 Пора строить команду',
                'description': f'Команда из {team_size} человек мала для масштабирования.',
                'category': Category.TEAM.value,
                'priority': Priority.HIGH.value,
                'action_plan': [
                    'Определить ключевые роли',
                    'Нанять Head of Sales',
                    'Нанять Head of Marketing',
                    'Построить систему найма'
                ],
                'metrics_to_track': ['team_size', 'time_to_hire'],
                'created_at': datetime.now().isoformat()
            })
        
        return recommendations
    
    def _generate_series_b_recommendations(self, metrics: Dict) -> List[Dict]:
        """Рекомендации для Series B стадии"""
        recommendations = []
        
        if metrics.get('international_revenue', 0) == 0:
            recommendations.append({
                'id': str(uuid.uuid4()),
                'title': '🌍 Международная экспансия',
                'description': 'Пора выходить на новые рынки.',
                'category': Category.GROWTH.value,
                'priority': Priority.HIGH.value,
                'action_plan': [
                    'Исследовать 3 новых рынка',
                    'Выбрать первый приоритетный',
                    'Нанять local team',
                    'Адаптировать продукт'
                ],
                'metrics_to_track': ['international_revenue', 'market_share'],
                'created_at': datetime.now().isoformat()
            })
        
        return recommendations
    
    def _generate_series_c_recommendations(self, metrics: Dict) -> List[Dict]:
        """Рекомендации для Series C стадии"""
        recommendations = []
        
        if metrics.get('ebitda', 0) <= 0:
            recommendations.append({
                'id': str(uuid.uuid4()),
                'title': '💰 Фокус на прибыльность',
                'description': 'Пора выходить на операционную прибыль.',
                'category': Category.OPERATIONS.value,
                'priority': Priority.CRITICAL.value,
                'action_plan': [
                    'Оптимизировать операционные расходы',
                    'Повысить эффективность sales',
                    'Автоматизировать процессы',
                    'Улучшить gross margin'
                ],
                'metrics_to_track': ['ebitda', 'gross_margin', 'burn_rate'],
                'created_at': datetime.now().isoformat()
            })
        
        return recommendations
    
    def _generate_series_d_recommendations(self, metrics: Dict) -> List[Dict]:
        """Рекомендации для Series D стадии"""
        recommendations = []
        
        recommendations.append({
            'id': str(uuid.uuid4()),
            'title': '📋 Подготовка к IPO',
            'description': 'Пора готовиться к публичному размещению.',
            'category': Category.STRATEGY.value,
            'priority': Priority.HIGH.value,
            'action_plan': [
                'Усилить корпоративное управление',
                'Подготовить финансовую отчетность',
                'Выбрать инвестиционные банки',
                'Начать road show'
            ],
            'metrics_to_track': ['eps', 'revenue_growth', 'market_position'],
            'created_at': datetime.now().isoformat()
        })
        
        return recommendations
    
    def _generate_public_recommendations(self, metrics: Dict) -> List[Dict]:
        """Рекомендации для публичной компании"""
        recommendations = []
        
        recommendations.append({
            'id': str(uuid.uuid4()),
            'title': '📊 Квартальные результаты',
            'description': 'Фокус на предсказуемость и выполнение прогнозов.',
            'category': Category.OPERATIONS.value,
            'priority': Priority.HIGH.value,
            'action_plan': [
                'Подготовить квартальный отчет',
                'Провести встречу с аналитиками',
                'Обновить годовой прогноз',
                'Коммуницировать стратегию'
            ],
            'metrics_to_track': ['eps', 'revenue', 'guidance'],
            'created_at': datetime.now().isoformat()
        })
        
        return recommendations
    
    def _save_recommendation(self, recommendation: Dict):
        """Сохранение рекомендации в историю"""
        if self.company_id:
            self.repo.add_advice(self.company_id, {
                'id': recommendation['id'],
                'company_id': self.company_id,
                'date': recommendation['created_at'],
                'category': 'recommendation',
                'title': recommendation['title'],
                'content': recommendation['description'],
                'priority': recommendation['priority'],
                'metrics_context': {'action_plan': recommendation.get('action_plan', [])},
                'applied': False
            })
    
    def prioritize_recommendations(self, recommendations: List[Dict]) -> List[Dict]:
        """Приоритизация рекомендаций"""
        priority_order = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3}
        
        # Сначала по приоритету, затем по дате
        return sorted(
            recommendations,
            key=lambda x: (
                priority_order.get(x.get('priority', 'medium'), 2),
                x.get('created_at', ''),
            )
        )
    
    def get_recommendations_by_category(self, category: str) -> List[Dict]:
        """Получение рекомендаций по категории"""
        if not self.company_id:
            return []
        
        all_advice = self.repo.load_advice(self.company_id)
        return [
            a for a in all_advice
            if a.get('category') == 'recommendation' and a.get('metrics_context', {}).get('category') == category
        ]
    
    def mark_as_applied(self, recommendation_id: str):
        """Отметка рекомендации как выполненной"""
        if not self.company_id:
            return
        
        advice = self.repo.load_advice(self.company_id)
        for a in advice:
            if a.get('id') == recommendation_id:
                a['applied'] = True
                a['applied_at'] = datetime.now().isoformat()
                break
        
        self.repo.save_advice(self.company_id, advice)