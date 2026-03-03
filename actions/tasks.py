"""
Управление задачами с учетом стадии стартапа
"""

from typing import Dict, List, Optional
from datetime import datetime, timedelta
import uuid
from config.constants import TaskPriority, TaskStatus, TaskCategory


class TaskManager:
    """Менеджер задач с поддержкой стадий стартапа"""
    
    def __init__(self):
        self.tasks = {}  # ID -> task
        self.company_tasks = {}  # company_id -> List[task_ids]
        self.stage_templates = self._init_stage_templates()
    
    def _init_stage_templates(self) -> Dict:
        """Инициализация шаблонов задач для разных стадий"""
        return {
            "idea": {
                "default_priority": "high",
                "default_due_days": 3,
                "categories": ["product", "validation", "research"]
            },
            "pre_seed": {
                "default_priority": "high",
                "default_due_days": 5,
                "categories": ["sales", "cac", "product"]
            },
            "seed": {
                "default_priority": "medium",
                "default_due_days": 7,
                "categories": ["growth", "churn", "fundraising"]
            },
            "series_a": {
                "default_priority": "medium",
                "default_due_days": 10,
                "categories": ["scaling", "team", "operations"]
            },
            "series_b": {
                "default_priority": "low",
                "default_due_days": 14,
                "categories": ["optimization", "international", "manda"]
            },
            "series_c": {
                "default_priority": "low",
                "default_due_days": 21,
                "categories": ["profitability", "compliance", "ipo"]
            }
        }
    
    def create_task(self, company_id: str, title: str, description: str, 
                   category: str, priority: str, stage: str,
                   due_date: Optional[datetime] = None,
                   metrics_to_track: Optional[List[str]] = None,
                   assignee: Optional[str] = None) -> Dict:
        """
        Создание новой задачи с учетом стадии компании
        
        Args:
            company_id: ID компании
            title: Название задачи
            description: Описание
            category: Категория
            priority: Приоритет
            stage: Стадия компании
            due_date: Срок выполнения
            metrics_to_track: Метрики для отслеживания
            assignee: Ответственный
        
        Returns:
            Созданная задача
        """
        task_id = str(uuid.uuid4())[:8]
        
        # Получаем шаблон для стадии
        stage_template = self.stage_templates.get(stage, self.stage_templates["pre_seed"])
        
        # Устанавливаем дедлайн по умолчанию, если не указан
        if not due_date:
            due_days = stage_template.get("default_due_days", 7)
            due_date = datetime.now() + timedelta(days=due_days)
        
        # Проверяем валидность категории
        valid_categories = [c.value for c in TaskCategory]
        if category not in valid_categories:
            category = "general"
        
        # Проверяем валидность приоритета
        valid_priorities = [p.value for p in TaskPriority]
        if priority not in valid_priorities:
            priority = stage_template.get("default_priority", "medium")
        
        task = {
            'id': task_id,
            'company_id': company_id,
            'title': title,
            'description': description,
            'category': category,
            'priority': priority,
            'stage_created': stage,
            'status': TaskStatus.PENDING.value,
            'created_at': datetime.now().isoformat(),
            'due_date': due_date.isoformat(),
            'metrics_to_track': metrics_to_track or [],
            'assignee': assignee,
            'completed_at': None,
            'completed_by': None,
            'comments': [],
            'attachments': [],
            'tags': self._generate_tags(category, priority, stage)
        }
        
        # Сохраняем задачу
        self.tasks[task_id] = task
        
        # Добавляем в список задач компании
        if company_id not in self.company_tasks:
            self.company_tasks[company_id] = []
        self.company_tasks[company_id].append(task_id)
        
        return task
    
    def _generate_tags(self, category: str, priority: str, stage: str) -> List[str]:
        """Генерация тегов для задачи"""
        tags = [category, f"stage:{stage}"]
        
        if priority == "critical":
            tags.append("urgent")
        
        return tags
    
    def create_from_recommendation(self, recommendation: Dict, company_data: Dict) -> Dict:
        """
        Создание задачи из рекомендации с учетом данных компании
        
        Args:
            recommendation: Рекомендация
            company_data: Данные компании
        
        Returns:
            Созданная задача
        """
        company_id = company_data.get('id')
        stage = company_data.get('stage', 'pre_seed')
        
        # Адаптируем дедлайн под срочность
        priority = recommendation.get('priority', 'medium')
        due_days = {
            'critical': 2,
            'high': 5,
            'medium': 7,
            'low': 14
        }.get(priority, 7)
        
        # Для ранних стадий делаем дедлайны короче
        if stage in ['idea', 'pre_seed']:
            due_days = max(1, due_days - 1)
        
        due_date = datetime.now() + timedelta(days=due_days)
        
        return self.create_task(
            company_id=company_id,
            title=recommendation.get('title', 'Новая задача'),
            description=recommendation.get('description', ''),
            category=recommendation.get('category', 'general'),
            priority=priority,
            stage=stage,
            due_date=due_date,
            metrics_to_track=recommendation.get('metrics_to_track', [])
        )
    
    def complete_task(self, task_id: str, completed_by: Optional[str] = None) -> bool:
        """Отметка задачи как выполненной"""
        if task_id in self.tasks:
            self.tasks[task_id]['status'] = TaskStatus.COMPLETED.value
            self.tasks[task_id]['completed_at'] = datetime.now().isoformat()
            self.tasks[task_id]['completed_by'] = completed_by
            return True
        return False
    
    def update_task(self, task_id: str, **updates) -> bool:
        """Обновление задачи"""
        if task_id in self.tasks:
            self.tasks[task_id].update(updates)
            return True
        return False
    
    def delete_task(self, task_id: str) -> bool:
        """Удаление задачи"""
        if task_id in self.tasks:
            company_id = self.tasks[task_id]['company_id']
            if company_id in self.company_tasks:
                self.company_tasks[company_id] = [t for t in self.company_tasks[company_id] if t != task_id]
            del self.tasks[task_id]
            return True
        return False
    
    def get_task(self, task_id: str) -> Optional[Dict]:
        """Получение задачи по ID"""
        return self.tasks.get(task_id)
    
    def get_company_tasks(self, company_id: str, 
                         status: Optional[str] = None,
                         priority: Optional[str] = None,
                         category: Optional[str] = None) -> List[Dict]:
        """
        Получение задач компании с фильтрацией
        
        Args:
            company_id: ID компании
            status: Статус для фильтрации
            priority: Приоритет для фильтрации
            category: Категория для фильтрации
        
        Returns:
            Список задач
        """
        if company_id not in self.company_tasks:
            return []
        
        tasks = [self.tasks[tid] for tid in self.company_tasks[company_id] if tid in self.tasks]
        
        # Применяем фильтры
        if status:
            tasks = [t for t in tasks if t['status'] == status]
        
        if priority:
            tasks = [t for t in tasks if t['priority'] == priority]
        
        if category:
            tasks = [t for t in tasks if t['category'] == category]
        
        return tasks
    
    def get_pending_tasks(self, company_id: Optional[str] = None, 
                         priority: Optional[str] = None) -> List[Dict]:
        """
        Получение активных задач
        
        Args:
            company_id: Опционально, для конкретной компании
            priority: Опционально, для фильтрации по приоритету
        """
        if company_id:
            tasks = self.get_company_tasks(company_id, status=TaskStatus.PENDING.value)
        else:
            tasks = [t for t in self.tasks.values() if t['status'] == TaskStatus.PENDING.value]
        
        if priority:
            tasks = [t for t in tasks if t['priority'] == priority]
        
        # Сортируем по приоритету и дедлайну
        priority_order = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3}
        
        return sorted(tasks, key=lambda x: (
            priority_order.get(x['priority'], 2),
            x.get('due_date', '')
        ))
    
    def get_overdue_tasks(self, company_id: Optional[str] = None) -> List[Dict]:
        """Получение просроченных задач"""
        now = datetime.now()
        tasks = self.get_pending_tasks(company_id)
        
        overdue = []
        for task in tasks:
            due_date = datetime.fromisoformat(task['due_date'])
            if due_date < now:
                task['days_overdue'] = (now - due_date).days
                overdue.append(task)
        
        return sorted(overdue, key=lambda x: x['days_overdue'], reverse=True)
    
    def get_task_stats(self, company_id: Optional[str] = None) -> Dict:
        """Статистика по задачам"""
        if company_id:
            tasks = self.get_company_tasks(company_id)
        else:
            tasks = list(self.tasks.values())
        
        stats = {
            'total': len(tasks),
            'pending': len([t for t in tasks if t['status'] == TaskStatus.PENDING.value]),
            'in_progress': len([t for t in tasks if t['status'] == TaskStatus.IN_PROGRESS.value]),
            'completed': len([t for t in tasks if t['status'] == TaskStatus.COMPLETED.value]),
            'cancelled': len([t for t in tasks if t['status'] == TaskStatus.CANCELLED.value]),
            'by_priority': {
                'critical': len([t for t in tasks if t['priority'] == 'critical']),
                'high': len([t for t in tasks if t['priority'] == 'high']),
                'medium': len([t for t in tasks if t['priority'] == 'medium']),
                'low': len([t for t in tasks if t['priority'] == 'low'])
            },
            'by_category': {}
        }
        
        # Статистика по категориям
        for task in tasks:
            cat = task['category']
            if cat not in stats['by_category']:
                stats['by_category'][cat] = 0
            stats['by_category'][cat] += 1
        
        return stats
    
    def reassign_task(self, task_id: str, new_assignee: str) -> bool:
        """Переназначение задачи"""
        if task_id in self.tasks:
            self.tasks[task_id]['assignee'] = new_assignee
            return True
        return False
    
    def add_comment(self, task_id: str, comment: str, author: str) -> bool:
        """Добавление комментария к задаче"""
        if task_id in self.tasks:
            if 'comments' not in self.tasks[task_id]:
                self.tasks[task_id]['comments'] = []
            
            self.tasks[task_id]['comments'].append({
                'text': comment,
                'author': author,
                'timestamp': datetime.now().isoformat()
            })
            return True
        return False