"""
Репозиторий для работы с данными (JSON хранилище)
Поддержка множества компаний, пользователей, планов и истории корректировок
"""

import json
import os
import shutil
import uuid
from typing import Dict, List, Optional, Any
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class Repository:
    """Репозиторий для работы с JSON файлами"""
    
    def __init__(self, data_dir: str = "data/storage"):
        self.data_dir = data_dir
        os.makedirs(self.data_dir, exist_ok=True)
        
        # Директории для разных типов данных
        self.companies_dir = os.path.join(self.data_dir, "companies")
        self.history_dir = os.path.join(self.data_dir, "history")
        self.tasks_dir = os.path.join(self.data_dir, "tasks")
        self.plans_dir = os.path.join(self.data_dir, "plans")
        self.cohorts_dir = os.path.join(self.data_dir, "cohorts")
        self.advice_dir = os.path.join(self.data_dir, "advice")
        self.adjustments_dir = os.path.join(self.data_dir, "adjustments")
        
        # Файлы метаданных
        self.companies_index = os.path.join(self.data_dir, "companies.json")
        self.users_file = os.path.join(self.data_dir, "users.json")
        self.plan_adjustments_file = os.path.join(self.data_dir, "plan_adjustments.json")
        
        # Создаем директории
        for dir_path in [self.companies_dir, self.history_dir, self.tasks_dir, 
                        self.plans_dir, self.cohorts_dir, self.advice_dir,
                        self.adjustments_dir]:
            os.makedirs(dir_path, exist_ok=True)
        
        self._init_files()
    
    def _init_files(self):
        """Инициализация файлов с пустыми данными"""
        if not os.path.exists(self.companies_index):
            self._save_json(self.companies_index, [])
        
        if not os.path.exists(self.users_file):
            self._save_json(self.users_file, {})
        
        if not os.path.exists(self.plan_adjustments_file):
            self._save_json(self.plan_adjustments_file, {})
    
    def _load_json(self, filepath: str) -> Any:
        """Загрузка данных из JSON файла"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return [] if 'companies' in filepath else {}
    
    def _save_json(self, filepath: str, data: Any):
        """Сохранение данных в JSON файл"""
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False, default=str)
    
    def _get_company_file(self, company_id: str) -> str:
        """Получение пути к файлу компании"""
        return os.path.join(self.companies_dir, f"{company_id}.json")
    
    def _get_history_file(self, company_id: str) -> str:
        """Получение пути к файлу истории компании"""
        return os.path.join(self.history_dir, f"{company_id}.json")
    
    def _get_tasks_file(self, company_id: str) -> str:
        """Получение пути к файлу задач компании"""
        return os.path.join(self.tasks_dir, f"{company_id}.json")
    
    def _get_plans_file(self, company_id: str) -> str:
        """Получение пути к файлу планов компании"""
        return os.path.join(self.plans_dir, f"{company_id}.json")
    
    def _get_cohorts_file(self, company_id: str) -> str:
        """Получение пути к файлу когорт компании"""
        return os.path.join(self.cohorts_dir, f"{company_id}.json")
    
    def _get_advice_file(self, company_id: str) -> str:
        """Получение пути к файлу советов AI"""
        return os.path.join(self.advice_dir, f"{company_id}.json")
    
    def _get_adjustments_file(self, company_id: str) -> str:
        """Получение пути к файлу корректировок планов"""
        return os.path.join(self.adjustments_dir, f"{company_id}.json")
    
    # === МЕТОДЫ ДЛЯ РАБОТЫ С КОМПАНИЯМИ ===
    
    def load_companies(self) -> List[Dict]:
        """Загрузка списка всех компаний"""
        return self._load_json(self.companies_index)
    
    def save_companies(self, companies: List[Dict]):
        """Сохранение списка компаний"""
        self._save_json(self.companies_index, companies)
    
    def load_company(self, company_id: str) -> Optional[Dict]:
        """Загрузка данных конкретной компании"""
        filepath = self._get_company_file(company_id)
        return self._load_json(filepath)
    
    def save_company(self, company_id: str, company_data: Dict):
        """Сохранение данных компании"""
        filepath = self._get_company_file(company_id)
        self._save_json(filepath, company_data)
    
    def delete_company(self, company_id: str):
        """Удаление компании и всех связанных данных"""
        # Удаляем файл компании
        company_file = self._get_company_file(company_id)
        if os.path.exists(company_file):
            os.remove(company_file)
        
        # Удаляем связанные файлы
        for file_func in [self._get_history_file, self._get_tasks_file, 
                         self._get_plans_file, self._get_cohorts_file, 
                         self._get_advice_file, self._get_adjustments_file]:
            filepath = file_func(company_id)
            if os.path.exists(filepath):
                os.remove(filepath)
        
        # Удаляем из индекса
        companies = self.load_companies()
        companies = [c for c in companies if c['id'] != company_id]
        self.save_companies(companies)
    
    # === МЕТОДЫ ДЛЯ РАБОТЫ С ИСТОРИЕЙ ===
    
    def load_company_history(self, company_id: str) -> List[Dict]:
        """Загрузка истории метрик компании"""
        filepath = self._get_history_file(company_id)
        data = self._load_json(filepath)
        return data if isinstance(data, list) else []
    
    def save_company_history(self, company_id: str, history: List[Dict]):
        """Сохранение истории метрик компании"""
        filepath = self._get_history_file(company_id)
        self._save_json(filepath, history)
    
    def add_history_entry(self, company_id: str, entry: Dict):
        """Добавление записи в историю"""
        history = self.load_company_history(company_id)
        entry['id'] = entry.get('id', str(uuid.uuid4()))
        entry['timestamp'] = datetime.now().isoformat()
        history.append(entry)
        self.save_company_history(company_id, history)
    
    def get_history_by_period(self, company_id: str, period: str, limit: int = 10) -> List[Dict]:
        """Получение истории за определенный период"""
        history = self.load_company_history(company_id)
        
        # Фильтруем по периоду
        filtered = [h for h in history if h.get('period') == period]
        
        return filtered[-limit:]
    
    # === МЕТОДЫ ДЛЯ РАБОТЫ С ЗАДАЧАМИ ===
    
    def load_tasks(self, company_id: str) -> List[Dict]:
        """Загрузка задач компании"""
        filepath = self._get_tasks_file(company_id)
        data = self._load_json(filepath)
        return data if isinstance(data, list) else []
    
    def save_tasks(self, company_id: str, tasks: List[Dict]):
        """Сохранение задач компании"""
        filepath = self._get_tasks_file(company_id)
        self._save_json(filepath, tasks)
    
    def add_task(self, company_id: str, task: Dict):
        """Добавление задачи"""
        tasks = self.load_tasks(company_id)
        task['id'] = task.get('id', str(uuid.uuid4()))
        tasks.append(task)
        self.save_tasks(company_id, tasks)
    
    def update_task(self, company_id: str, task_id: str, updates: Dict):
        """Обновление задачи"""
        tasks = self.load_tasks(company_id)
        for task in tasks:
            if task.get('id') == task_id:
                task.update(updates)
                task['updated_at'] = datetime.now().isoformat()
                break
        self.save_tasks(company_id, tasks)
    
    def delete_task(self, company_id: str, task_id: str):
        """Удаление задачи"""
        tasks = self.load_tasks(company_id)
        tasks = [t for t in tasks if t.get('id') != task_id]
        self.save_tasks(company_id, tasks)
    
    # === МЕТОДЫ ДЛЯ РАБОТЫ С ПЛАНАМИ ===
    
    def load_plans(self, company_id: str) -> List[Dict]:
        """Загрузка планов компании"""
        filepath = self._get_plans_file(company_id)
        data = self._load_json(filepath)
        
        logger.info(f"load_plans for company {company_id}: raw data type = {type(data)}")
        
        # Убеждаемся, что возвращаем список
        if isinstance(data, dict):
            # Если это словарь с ключом 'plans'
            if 'plans' in data:
                result = data['plans']
                logger.info(f"Found plans in 'plans' key: {len(result)} plans")
                return result
            # Если это словарь с планами по ID
            result = list(data.values()) if data else []
            logger.info(f"Converted dict to list: {len(result)} plans")
            return result
        # Если это список, возвращаем как есть
        result = data if isinstance(data, list) else []
        logger.info(f"load_plans returning {len(result)} plans")
        return result
    
    def save_plans(self, company_id: str, plans: List[Dict]):
        """Сохранение планов компании"""
        filepath = self._get_plans_file(company_id)
        logger.info(f"save_plans for company {company_id}: saving {len(plans)} plans")
        self._save_json(filepath, plans)
    
    def load_company_plans(self, company_id: str) -> List[Dict]:
        """Загрузка планов компании (алиас для load_plans)"""
        return self.load_plans(company_id)
    
    def add_plan(self, company_id: str, plan: Dict):
        """Добавление плана"""
        plans = self.load_plans(company_id)
        plan['id'] = plan.get('id', str(uuid.uuid4()))
        plans.append(plan)
        self.save_plans(company_id, plans)
    
    def update_plan(self, company_id: str, plan_id: str, updates: Dict):
        """Обновление плана"""
        plans = self.load_plans(company_id)
        for i, plan in enumerate(plans):
            if plan.get('id') == plan_id:
                plans[i].update(updates)
                plans[i]['updated_at'] = datetime.now().isoformat()
                break
        self.save_plans(company_id, plans)
    
    def delete_plan(self, company_id: str, plan_id: str):
        """Удаление плана"""
        plans = self.load_plans(company_id)
        plans = [p for p in plans if p.get('id') != plan_id]
        self.save_plans(company_id, plans)
    
    def get_plan_fact_comparison(self, company_id: str, plan_id: str) -> Dict:
        """Получение сравнения план-факт"""
        plan = None
        plans = self.load_plans(company_id)
        for p in plans:
            if p.get('id') == plan_id:
                plan = p
                break
        
        history = self.load_company_history(company_id)
        
        if not plan or not history:
            return {}
        
        return {
            'plan': plan,
            'actual': history[-1] if history else {},
            'history': history[-6:]  # последние 6 записей
        }
    
    # === МЕТОДЫ ДЛЯ РАБОТЫ С КОГОРТАМИ ===
    
    def load_cohorts(self, company_id: str) -> List[Dict]:
        """Загрузка когорт компании"""
        filepath = self._get_cohorts_file(company_id)
        data = self._load_json(filepath)
        return data if isinstance(data, list) else []
    
    def save_cohorts(self, company_id: str, cohorts: List[Dict]):
        """Сохранение когорт компании"""
        filepath = self._get_cohorts_file(company_id)
        self._save_json(filepath, cohorts)
    
    # === МЕТОДЫ ДЛЯ РАБОТЫ С AI СОВЕТАМИ ===
    
    def load_advice(self, company_id: str) -> List[Dict]:
        """Загрузка советов AI для компании"""
        filepath = self._get_advice_file(company_id)
        data = self._load_json(filepath)
        return data if isinstance(data, list) else []
    
    def save_advice(self, company_id: str, advice: List[Dict]):
        """Сохранение советов AI"""
        filepath = self._get_advice_file(company_id)
        self._save_json(filepath, advice)
    
    def add_advice(self, company_id: str, advice_item: Dict):
        """Добавление совета AI"""
        advice = self.load_advice(company_id)
        advice_item['id'] = advice_item.get('id', str(uuid.uuid4()))
        advice_item['created_at'] = datetime.now().isoformat()
        advice.append(advice_item)
        self.save_advice(company_id, advice)
    
    # === МЕТОДЫ ДЛЯ РАБОТЫ С КОРРЕКТИРОВКАМИ ПЛАНОВ ===
    
    def load_plan_adjustments(self, company_id: str) -> List[Dict]:
        """Загрузка истории корректировок плана"""
        filepath = self._get_adjustments_file(company_id)
        data = self._load_json(filepath)
        return data if isinstance(data, list) else []
    
    def save_plan_adjustments(self, company_id: str, adjustments: List[Dict]):
        """Сохранение истории корректировок плана"""
        filepath = self._get_adjustments_file(company_id)
        self._save_json(filepath, adjustments)
    
    def add_plan_adjustment(self, company_id: str, adjustment: Dict):
        """Добавление корректировки плана"""
        adjustments = self.load_plan_adjustments(company_id)
        adjustment['id'] = adjustment.get('id', str(uuid.uuid4()))
        adjustment['created_at'] = datetime.now().isoformat()
        adjustments.append(adjustment)
        
        # Ограничиваем историю последними 50 записями
        if len(adjustments) > 50:
            adjustments = adjustments[-50:]
        
        self.save_plan_adjustments(company_id, adjustments)
    
    # === МЕТОДЫ ДЛЯ РАБОТЫ С ПОЛЬЗОВАТЕЛЯМИ ===
    
    def load_users(self) -> Dict:
        """Загрузка данных пользователей"""
        return self._load_json(self.users_file)
    
    def save_users(self, users: Dict):
        """Сохранение данных пользователей"""
        self._save_json(self.users_file, users)
    
    def get_user_companies(self, user_phone: str) -> List[str]:
        """Получение списка компаний пользователя"""
        users = self.load_users()
        if user_phone in users:
            return users[user_phone].get('companies', [])
        return []
    
    def add_company_to_user(self, user_phone: str, company_id: str):
        """Добавление компании пользователю"""
        users = self.load_users()
        if user_phone in users:
            if 'companies' not in users[user_phone]:
                users[user_phone]['companies'] = []
            if company_id not in users[user_phone]['companies']:
                users[user_phone]['companies'].append(company_id)
            self.save_users(users)
    
    def remove_company_from_user(self, user_phone: str, company_id: str):
        """Удаление компании у пользователя"""
        users = self.load_users()
        if user_phone in users and 'companies' in users[user_phone]:
            users[user_phone]['companies'] = [c for c in users[user_phone]['companies'] if c != company_id]
            self.save_users(users)
    
    # === МЕТОДЫ ДЛЯ РАБОТЫ С БАЛАНСОМ ===
    
    def update_company_metrics(self, company_id: str, metrics: Dict):
        """Обновление метрик компании"""
        company = self.load_company(company_id)
        if company:
            company.update(metrics)
            company['updated_at'] = datetime.now().isoformat()
            self.save_company(company_id, company)
    
    # === МЕТОДЫ ДЛЯ ПОЛУЧЕНИЯ ВСЕХ ДАННЫХ ===
    
    def get_all_company_data(self, company_id: str) -> Dict:
        """Получение всех данных компании"""
        return {
            'company': self.load_company(company_id),
            'history': self.load_company_history(company_id),
            'plans': self.load_plans(company_id),
            'tasks': self.load_tasks(company_id),
            'advice': self.load_advice(company_id),
            'adjustments': self.load_plan_adjustments(company_id),
            'cohorts': self.load_cohorts(company_id)
        }
    
    # === МЕТОДЫ ДЛЯ УДАЛЕНИЯ ДАННЫХ КОМПАНИИ ===
    
    def delete_company_history(self, company_id: str):
        """Удаление истории компании"""
        filepath = self._get_history_file(company_id)
        if os.path.exists(filepath):
            os.remove(filepath)
    
    def delete_company_plans(self, company_id: str):
        """Удаление планов компании"""
        filepath = self._get_plans_file(company_id)
        if os.path.exists(filepath):
            os.remove(filepath)
    
    def delete_company_tasks(self, company_id: str):
        """Удаление задач компании"""
        filepath = self._get_tasks_file(company_id)
        if os.path.exists(filepath):
            os.remove(filepath)
    
    # === МЕТОДЫ ДЛЯ БЭКАПА ===
    
    def create_backup(self, suffix: str = "") -> str:
        """Создание бэкапа всех данных"""
        backup_dir = os.path.join(self.data_dir, "backups")
        os.makedirs(backup_dir, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = f"backup_{timestamp}{suffix}"
        backup_path = os.path.join(backup_dir, backup_name)
        os.makedirs(backup_path, exist_ok=True)
        
        # Копируем все директории
        for dir_name in ['companies', 'history', 'tasks', 'plans', 'cohorts', 'advice', 'adjustments']:
            src_dir = os.path.join(self.data_dir, dir_name)
            if os.path.exists(src_dir):
                dst_dir = os.path.join(backup_path, dir_name)
                shutil.copytree(src_dir, dst_dir)
        
        # Копируем индексные файлы
        for file_name in ['companies.json', 'users.json', 'plan_adjustments.json']:
            src = os.path.join(self.data_dir, file_name)
            if os.path.exists(src):
                dst = os.path.join(backup_path, file_name)
                shutil.copy2(src, dst)
        
        return backup_path
    
    def restore_backup(self, backup_name: str):
        """Восстановление из бэкапа"""
        backup_path = os.path.join(self.data_dir, "backups", backup_name)
        if not os.path.exists(backup_path):
            raise FileNotFoundError(f"Бэкап {backup_name} не найден")
        
        # Восстанавливаем директории
        for dir_name in ['companies', 'history', 'tasks', 'plans', 'cohorts', 'advice', 'adjustments']:
            src_dir = os.path.join(backup_path, dir_name)
            if os.path.exists(src_dir):
                dst_dir = os.path.join(self.data_dir, dir_name)
                if os.path.exists(dst_dir):
                    shutil.rmtree(dst_dir)
                shutil.copytree(src_dir, dst_dir)
        
        # Восстанавливаем индексные файлы
        for file_name in ['companies.json', 'users.json', 'plan_adjustments.json']:
            src = os.path.join(backup_path, file_name)
            if os.path.exists(src):
                dst = os.path.join(self.data_dir, file_name)
                shutil.copy2(src, dst)
    
    def list_backups(self) -> List[str]:
        """Список доступных бэкапов"""
        backup_dir = os.path.join(self.data_dir, "backups")
        if not os.path.exists(backup_dir):
            return []
        return [d for d in os.listdir(backup_dir) 
                if os.path.isdir(os.path.join(backup_dir, d))]