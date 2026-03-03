"""
Тесты для data.repository
С поддержкой множества компаний и всех типов данных
"""

import pytest
import os
import tempfile
import json
import uuid
from datetime import datetime, timedelta

from data.repository import Repository


class TestRepository:
    """Тесты репозитория с поддержкой множества компаний"""
    
    def setup_method(self):
        """Подготовка перед каждым тестом"""
        self.temp_dir = tempfile.mkdtemp()
        self.repo = Repository(self.temp_dir)
        self.test_company_id = str(uuid.uuid4())
    
    def test_initialization(self):
        """Тест инициализации репозитория"""
        assert os.path.exists(self.temp_dir)
        assert os.path.exists(os.path.join(self.temp_dir, "companies"))
        assert os.path.exists(os.path.join(self.temp_dir, "history"))
        assert os.path.exists(os.path.join(self.temp_dir, "tasks"))
        assert os.path.exists(os.path.join(self.temp_dir, "plans"))
        assert os.path.exists(os.path.join(self.temp_dir, "cohorts"))
        assert os.path.exists(os.path.join(self.temp_dir, "advice"))
    
    # === ТЕСТЫ ДЛЯ КОМПАНИЙ ===
    
    def test_save_and_load_companies_index(self):
        """Тест сохранения и загрузки индекса компаний"""
        test_companies = [
            {'id': '1', 'name': 'Company 1', 'stage': 'pre_seed'},
            {'id': '2', 'name': 'Company 2', 'stage': 'seed'}
        ]
        
        self.repo.save_companies(test_companies)
        loaded = self.repo.load_companies()
        
        assert len(loaded) == 2
        assert loaded[0]['name'] == 'Company 1'
        assert loaded[1]['stage'] == 'seed'
    
    def test_save_and_load_company(self):
        """Тест сохранения и загрузки данных компании"""
        company_data = {
            'id': self.test_company_id,
            'name': 'Test Company',
            'stage': 'seed',
            'mrr': 50000,
            'customers': 300,
            'cash_balance': 500000
        }
        
        self.repo.save_company(self.test_company_id, company_data)
        loaded = self.repo.load_company(self.test_company_id)
        
        assert loaded['id'] == self.test_company_id
        assert loaded['name'] == 'Test Company'
        assert loaded['mrr'] == 50000
    
    def test_delete_company(self):
        """Тест удаления компании"""
        # Создаем компанию
        company_data = {'id': self.test_company_id, 'name': 'To Delete'}
        self.repo.save_company(self.test_company_id, company_data)
        
        # Добавляем в индекс
        self.repo.save_companies([{'id': self.test_company_id, 'name': 'To Delete'}])
        
        # Создаем связанные данные
        self.repo.save_company_history(self.test_company_id, [{'mrr': 1000}])
        self.repo.save_tasks(self.test_company_id, [{'title': 'Task 1'}])
        
        # Удаляем компанию
        self.repo.delete_company(self.test_company_id)
        
        # Проверяем, что все удалено
        assert self.repo.load_company(self.test_company_id) == {}
        assert self.repo.load_company_history(self.test_company_id) == []
        assert self.repo.load_tasks(self.test_company_id) == []
        
        # Проверяем индекс
        companies = self.repo.load_companies()
        assert all(c['id'] != self.test_company_id for c in companies)
    
    # === ТЕСТЫ ДЛЯ ИСТОРИИ ===
    
    def test_save_and_load_history(self):
        """Тест сохранения и загрузки истории"""
        history = [
            {'date': '2026-01-01', 'mrr': 1000, 'customers': 10},
            {'date': '2026-02-01', 'mrr': 1200, 'customers': 12},
            {'date': '2026-03-01', 'mrr': 1500, 'customers': 15}
        ]
        
        self.repo.save_company_history(self.test_company_id, history)
        loaded = self.repo.load_company_history(self.test_company_id)
        
        assert len(loaded) == 3
        assert loaded[0]['mrr'] == 1000
        assert loaded[2]['customers'] == 15
    
    def test_add_history_entry(self):
        """Тест добавления записи в историю"""
        entry = {'date': '2026-01-01', 'mrr': 1000}
        
        self.repo.add_history_entry(self.test_company_id, entry)
        history = self.repo.load_company_history(self.test_company_id)
        
        assert len(history) == 1
        assert history[0]['mrr'] == 1000
        assert 'id' in history[0]
        assert 'timestamp' in history[0]
    
    # === ТЕСТЫ ДЛЯ ЗАДАЧ ===
    
    def test_save_and_load_tasks(self):
        """Тест сохранения и загрузки задач"""
        tasks = [
            {'id': '1', 'title': 'Task 1', 'priority': 'high'},
            {'id': '2', 'title': 'Task 2', 'priority': 'medium'}
        ]
        
        self.repo.save_tasks(self.test_company_id, tasks)
        loaded = self.repo.load_tasks(self.test_company_id)
        
        assert len(loaded) == 2
        assert loaded[0]['title'] == 'Task 1'
        assert loaded[1]['priority'] == 'medium'
    
    def test_add_task(self):
        """Тест добавления задачи"""
        task = {'title': 'New Task', 'priority': 'critical'}
        
        self.repo.add_task(self.test_company_id, task)
        tasks = self.repo.load_tasks(self.test_company_id)
        
        assert len(tasks) == 1
        assert tasks[0]['title'] == 'New Task'
        assert 'id' in tasks[0]
    
    def test_update_task(self):
        """Тест обновления задачи"""
        task = {'id': '123', 'title': 'Old Title', 'status': 'pending'}
        self.repo.add_task(self.test_company_id, task)
        
        self.repo.update_task(self.test_company_id, '123', {
            'title': 'New Title',
            'status': 'completed'
        })
        
        tasks = self.repo.load_tasks(self.test_company_id)
        assert len(tasks) == 1
        assert tasks[0]['title'] == 'New Title'
        assert tasks[0]['status'] == 'completed'
        assert 'updated_at' in tasks[0]
    
    def test_delete_task(self):
        """Тест удаления задачи"""
        task = {'id': '123', 'title': 'To Delete'}
        self.repo.add_task(self.test_company_id, task)
        
        self.repo.delete_task(self.test_company_id, '123')
        tasks = self.repo.load_tasks(self.test_company_id)
        
        assert len(tasks) == 0
    
    # === ТЕСТЫ ДЛЯ ПЛАНОВ ===
    
    def test_save_and_load_plans(self):
        """Тест сохранения и загрузки планов"""
        plans = [
            {'id': 'p1', 'name': 'Plan 1', 'period': 'quarter'},
            {'id': 'p2', 'name': 'Plan 2', 'period': 'year'}
        ]
        
        self.repo.save_plans(self.test_company_id, plans)
        loaded = self.repo.load_plans(self.test_company_id)
        
        assert len(loaded) == 2
        assert loaded[0]['name'] == 'Plan 1'
        assert loaded[1]['period'] == 'year'
    
    def test_add_plan(self):
        """Тест добавления плана"""
        plan = {'name': 'New Plan', 'period': 'month', 'goals': ['Goal 1']}
        
        self.repo.add_plan(self.test_company_id, plan)
        plans = self.repo.load_plans(self.test_company_id)
        
        assert len(plans) == 1
        assert plans[0]['name'] == 'New Plan'
        assert 'id' in plans[0]
    
    def test_update_plan(self):
        """Тест обновления плана"""
        plan = {'id': 'p123', 'name': 'Old Plan', 'status': 'active'}
        self.repo.add_plan(self.test_company_id, plan)
        
        self.repo.update_plan(self.test_company_id, 'p123', {
            'name': 'Updated Plan',
            'status': 'completed'
        })
        
        plans = self.repo.load_plans(self.test_company_id)
        assert plans[0]['name'] == 'Updated Plan'
        assert plans[0]['status'] == 'completed'
    
    def test_delete_plan(self):
        """Тест удаления плана"""
        plan = {'id': 'p123', 'name': 'To Delete'}
        self.repo.add_plan(self.test_company_id, plan)
        
        self.repo.delete_plan(self.test_company_id, 'p123')
        plans = self.repo.load_plans(self.test_company_id)
        
        assert len(plans) == 0
    
    # === ТЕСТЫ ДЛЯ КОГОРТ ===
    
    def test_save_and_load_cohorts(self):
        """Тест сохранения и загрузки когорт"""
        cohorts = [
            {'cohort_month': '2026-01', 'size': 50, 'retention': {1: 0.8}},
            {'cohort_month': '2026-02', 'size': 45, 'retention': {1: 0.82}}
        ]
        
        self.repo.save_cohorts(self.test_company_id, cohorts)
        loaded = self.repo.load_cohorts(self.test_company_id)
        
        assert len(loaded) == 2
        assert loaded[0]['cohort_month'] == '2026-01'
        assert loaded[1]['size'] == 45
    
    # === ТЕСТЫ ДЛЯ AI СОВЕТОВ ===
    
    def test_save_and_load_advice(self):
        """Тест сохранения и загрузки AI советов"""
        advice = [
            {'title': 'Advice 1', 'content': 'Content 1'},
            {'title': 'Advice 2', 'content': 'Content 2'}
        ]
        
        self.repo.save_advice(self.test_company_id, advice)
        loaded = self.repo.load_advice(self.test_company_id)
        
        assert len(loaded) == 2
        assert loaded[0]['title'] == 'Advice 1'
        assert loaded[1]['content'] == 'Content 2'
    
    def test_add_advice(self):
        """Тест добавления AI совета"""
        advice_item = {'title': 'New Advice', 'content': 'Important tip'}
        
        self.repo.add_advice(self.test_company_id, advice_item)
        advice = self.repo.load_advice(self.test_company_id)
        
        assert len(advice) == 1
        assert advice[0]['title'] == 'New Advice'
        assert 'id' in advice[0]
        assert 'created_at' in advice[0]
    
    # === ТЕСТЫ ДЛЯ ПОЛЬЗОВАТЕЛЕЙ ===
    
    def test_save_and_load_users(self):
        """Тест сохранения и загрузки пользователей"""
        users = {
            '79991234567': {
                'phone': '79991234567',
                'name': 'Test User',
                'companies': ['comp1', 'comp2']
            }
        }
        
        self.repo.save_users(users)
        loaded = self.repo.load_users()
        
        assert '79991234567' in loaded
        assert loaded['79991234567']['name'] == 'Test User'
        assert len(loaded['79991234567']['companies']) == 2
    
    def test_get_user_companies(self):
        """Тест получения компаний пользователя"""
        users = {
            '79991234567': {
                'phone': '79991234567',
                'companies': ['comp1', 'comp2', 'comp3']
            }
        }
        self.repo.save_users(users)
        
        companies = self.repo.get_user_companies('79991234567')
        assert len(companies) == 3
        assert 'comp1' in companies
    
    def test_add_company_to_user(self):
        """Тест добавления компании пользователю"""
        users = {'79991234567': {'companies': ['comp1']}}
        self.repo.save_users(users)
        
        self.repo.add_company_to_user('79991234567', 'comp2')
        updated = self.repo.load_users()
        
        assert len(updated['79991234567']['companies']) == 2
        assert 'comp2' in updated['79991234567']['companies']
    
    # === ТЕСТЫ ДЛЯ БЭКАПОВ ===
    
    def test_create_backup(self):
        """Тест создания бэкапа"""
        # Создаем тестовые данные
        company_data = {'id': self.test_company_id, 'name': 'Test'}
        self.repo.save_company(self.test_company_id, company_data)
        self.repo.save_companies([{'id': self.test_company_id, 'name': 'Test'}])
        
        backup_path = self.repo.create_backup()
        
        assert os.path.exists(backup_path)
        assert os.path.isdir(backup_path)
    
    def test_list_backups(self):
        """Тест списка бэкапов"""
        # Создаем несколько бэкапов
        self.repo.create_backup('_test1')
        self.repo.create_backup('_test2')
        
        backups = self.repo.list_backups()
        assert len(backups) >= 2
    
    def test_restore_backup(self):
        """Тест восстановления из бэкапа"""
        # Создаем данные
        company_data = {'id': self.test_company_id, 'name': 'Original'}
        self.repo.save_company(self.test_company_id, company_data)
        
        # Создаем бэкап
        backup_path = self.repo.create_backup('_restore_test')
        
        # Изменяем данные
        self.repo.save_company(self.test_company_id, {'name': 'Changed'})
        
        # Восстанавливаем
        backup_name = os.path.basename(backup_path)
        self.repo.restore_backup(backup_name)
        
        # Проверяем
        restored = self.repo.load_company(self.test_company_id)
        assert restored['name'] == 'Original'
    
    # === ТЕСТЫ ДЛЯ РАЗНЫХ КОМПАНИЙ ===
    
    def test_multiple_companies_isolation(self):
        """Тест изоляции данных разных компаний"""
        company1_id = str(uuid.uuid4())
        company2_id = str(uuid.uuid4())
        
        # Сохраняем данные для первой компании
        self.repo.save_company(company1_id, {'name': 'Company 1'})
        self.repo.save_tasks(company1_id, [{'title': 'Task for Company 1'}])
        
        # Сохраняем данные для второй компании
        self.repo.save_company(company2_id, {'name': 'Company 2'})
        self.repo.save_tasks(company2_id, [{'title': 'Task for Company 2'}])
        
        # Проверяем, что данные не перемешались
        assert self.repo.load_company(company1_id)['name'] == 'Company 1'
        assert self.repo.load_company(company2_id)['name'] == 'Company 2'
        
        tasks1 = self.repo.load_tasks(company1_id)
        tasks2 = self.repo.load_tasks(company2_id)
        
        assert len(tasks1) == 1
        assert len(tasks2) == 1
        assert tasks1[0]['title'] == 'Task for Company 1'
        assert tasks2[0]['title'] == 'Task for Company 2'