"""
Тесты для core.engine
С поддержкой множества компаний, планов и всех стадий
"""

import pytest
import os
import tempfile
import uuid
from datetime import datetime, timedelta
from unittest.mock import Mock, patch

from core.engine import StartupEngine
from data.repository import Repository
from config.constants import StartupStage


class TestStartupEngine:
    """Тесты главного движка с поддержкой всех стадий"""
    
    def setup_method(self):
        """Подготовка перед каждым тестом"""
        # Создаем временную директорию для тестовых данных
        self.temp_dir = tempfile.mkdtemp()
        self.engine = StartupEngine()
        
        # Мокаем репозиторий для использования временной директории
        self.engine.repo = Repository(self.temp_dir)
    
    def test_initialization(self):
        """Тест инициализации"""
        assert self.engine is not None
        assert self.engine.current_company_id is None
        assert self.engine.current_plan_id is None
        assert isinstance(self.engine.company_data, dict)
        assert isinstance(self.engine.history, list)
    
    def test_create_company(self):
        """Тест создания компании"""
        company_id = self.engine.create_company(
            name="Тестовая компания",
            stage="pre_seed",
            initial_mrr=5000,
            initial_cash=100000,
            initial_customers=50,
            team_size=3
        )
        
        assert company_id is not None
        assert isinstance(company_id, str)
        assert len(company_id) > 0
        
        # Проверяем, что компания создалась
        companies = self.engine.get_all_companies()
        assert len(companies) == 1
        assert companies[0]['id'] == company_id
        assert companies[0]['name'] == "Тестовая компания"
    
    def test_create_company_all_stages(self):
        """Тест создания компаний на всех стадиях"""
        stages = [s.value for s in StartupStage]
        
        for stage in stages:
            company_id = self.engine.create_company(
                name=f"Компания {stage}",
                stage=stage,
                initial_mrr=1000,
                initial_cash=50000
            )
            
            assert company_id is not None
            
            # Загружаем компанию и проверяем стадию
            self.engine.load_company(company_id)
            assert self.engine.company_data['stage'] == stage
            assert 'stage_description' in self.engine.company_data
    
    def test_load_company(self):
        """Тест загрузки компании"""
        # Создаем компанию
        company_id = self.engine.create_company(
            name="Тестовая компания",
            stage="seed",
            initial_mrr=10000
        )
        
        # Загружаем компанию
        self.engine.load_company(company_id)
        
        assert self.engine.current_company_id == company_id
        assert self.engine.company_data['name'] == "Тестовая компания"
        assert self.engine.company_data['stage'] == "seed"
        assert self.engine.company_data['mrr'] == 10000
    
    def test_update_company(self):
        """Тест обновления компании"""
        company_id = self.engine.create_company(name="Тест")
        
        # Обновляем данные
        self.engine.update_company(company_id, {
            'mrr': 15000,
            'customers': 100,
            'description': 'Обновленное описание'
        })
        
        # Загружаем и проверяем
        self.engine.load_company(company_id)
        assert self.engine.company_data['mrr'] == 15000
        assert self.engine.company_data['customers'] == 100
        assert self.engine.company_data['description'] == 'Обновленное описание'
    
    def test_update_company_stage(self):
        """Тест обновления стадии компании"""
        company_id = self.engine.create_company(name="Тест", stage="idea")
        
        # Обновляем стадию
        self.engine.update_company_stage(company_id, "seed")
        
        # Проверяем
        self.engine.load_company(company_id)
        assert self.engine.company_data['stage'] == "seed"
        assert "product-market fit" in self.engine.company_data['stage_description']
    
    def test_delete_company(self):
        """Тест удаления компании"""
        company_id = self.engine.create_company(name="Для удаления")
        
        # Создаем план для компании
        plan_id = self.engine.create_plan(
            company_id=company_id,
            name="Тестовый план",
            period="quarter",
            goals=["Цель 1", "Цель 2"],
            targets={'mrr': 10000}
        )
        
        # Удаляем компанию
        self.engine.delete_company(company_id)
        
        # Проверяем, что компания удалена
        companies = self.engine.get_all_companies()
        assert len(companies) == 0
        
        # Проверяем, что план тоже удален
        assert self.engine.get_plan(plan_id) is None
    
    def test_get_all_companies(self):
        """Тест получения всех компаний"""
        # Создаем несколько компаний
        ids = []
        for i in range(3):
            company_id = self.engine.create_company(name=f"Компания {i}")
            ids.append(company_id)
        
        companies = self.engine.get_all_companies()
        assert len(companies) == 3
        assert all(c['id'] in ids for c in companies)
    
    def test_create_plan(self):
        """Тест создания плана"""
        company_id = self.engine.create_company(name="Тест")
        
        plan_id = self.engine.create_plan(
            company_id=company_id,
            name="План Q1 2026",
            period="quarter",
            goals=["Увеличить MRR", "Снизить CAC"],
            targets={'mrr': 20000, 'cac': 500}
        )
        
        assert plan_id is not None
        
        # Проверяем план
        plan = self.engine.get_plan(plan_id)
        assert plan['name'] == "План Q1 2026"
        assert plan['period'] == "quarter"
        assert len(plan['goals']) == 2
        assert plan['targets']['mrr'] == 20000
    
    def test_get_company_plans(self):
        """Тест получения планов компании"""
        company_id = self.engine.create_company(name="Тест")
        
        # Создаем несколько планов
        plan1_id = self.engine.create_plan(company_id, "План 1", "quarter", ["Goal1"], {})
        plan2_id = self.engine.create_plan(company_id, "План 2", "year", ["Goal2"], {})
        
        plans = self.engine.get_company_plans(company_id)
        assert len(plans) == 2
        assert any(p['id'] == plan1_id for p in plans)
        assert any(p['id'] == plan2_id for p in plans)
    
    def test_update_plan(self):
        """Тест обновления плана"""
        company_id = self.engine.create_company(name="Тест")
        plan_id = self.engine.create_plan(company_id, "Старый план", "month", ["Goal"], {})
        
        # Обновляем план
        self.engine.update_plan(
            plan_id=plan_id,
            name="Новый план",
            period="quarter",
            goals=["Новая цель 1", "Новая цель 2"],
            targets={'mrr': 50000}
        )
        
        # Проверяем
        plan = self.engine.get_plan(plan_id)
        assert plan['name'] == "Новый план"
        assert plan['period'] == "quarter"
        assert len(plan['goals']) == 2
        assert plan['targets']['mrr'] == 50000
    
    def test_delete_plan(self):
        """Тест удаления плана"""
        company_id = self.engine.create_company(name="Тест")
        plan_id = self.engine.create_plan(company_id, "Для удаления", "month", ["Goal"], {})
        
        self.engine.delete_plan(plan_id)
        assert self.engine.get_plan(plan_id) is None
    
    def test_calculate_runway(self):
        """Тест расчета Runway для разных стадий"""
        test_cases = [
            ("idea", 50000, 5000, 10.0),
            ("pre_seed", 100000, 30000, 3.3),
            ("seed", 500000, 40000, 12.5),
            ("series_a", 2000000, 150000, 13.3),
        ]
        
        for stage, cash, burn, expected_runway in test_cases:
            company_id = self.engine.create_company(
                name=f"Тест {stage}",
                stage=stage,
                initial_cash=cash
            )
            
            self.engine.update_company(company_id, {'monthly_burn': burn})
            self.engine.load_company(company_id)
            
            runway = self.engine.calculate_runway()
            assert abs(runway['months'] - expected_runway) < 0.2
            assert 'status' in runway
            assert runway['status'] in ['good', 'warning', 'critical']
    
    def test_get_stage_metrics(self):
        """Тест получения метрик для стадии"""
        for stage in [s.value for s in StartupStage]:
            metrics = self.engine.get_stage_metrics(stage)
            assert isinstance(metrics, dict)
            assert 'focus' in metrics
            assert 'key_questions' in metrics
            assert isinstance(metrics['focus'], list)
            assert isinstance(metrics['key_questions'], list)
    
    def test_analyze_cohorts(self):
        """Тест когортного анализа для разных стадий"""
        stages_with_expected_columns = {
            "idea": ['Когорта', 'Интервью', 'Гипотез проверено'],
            "pre_seed": ['Когорта', 'Новых клиентов', 'Пробные'],
            "seed": ['Когорта', 'Клиентов', 'Месяц 1', 'Месяц 2'],
            "series_a": ['Когорта', 'Клиентов', 'Месяц 1', 'Месяц 2', 'LTV'],
        }
        
        for stage, expected_cols in stages_with_expected_columns.items():
            company_id = self.engine.create_company(name=f"Тест {stage}", stage=stage)
            self.engine.load_company(company_id)
            
            cohorts = self.engine.analyze_cohorts()
            assert not cohorts.empty
            
            # Проверяем, что ожидаемые колонки присутствуют
            for col in expected_cols:
                assert col in cohorts.columns
    
    def test_get_roadmap(self):
        """Тест получения roadmap для разных стадий"""
        stages = ["idea", "pre_seed", "seed", "series_a"]
        
        for stage in stages:
            company_id = self.engine.create_company(
                name=f"Тест {stage}",
                stage=stage,
                initial_mrr=10000
            )
            self.engine.load_company(company_id)
            
            roadmap = self.engine.get_roadmap()
            assert isinstance(roadmap, list)
            assert len(roadmap) > 0
            assert 'quarter' in roadmap[0]
            assert 'goals' in roadmap[0]
    
    def test_get_ai_advice(self):
        """Тест получения AI советов"""
        company_id = self.engine.create_company(
            name="Тест",
            stage="seed",
            initial_mrr=50000,
            initial_cash=200000
        )
        self.engine.load_company(company_id)
        
        advice = self.engine.get_ai_advice("diagnostics")
        assert isinstance(advice, str)
        assert len(advice) > 0
    
    def test_get_recommendations(self):
        """Тест получения рекомендаций"""
        company_id = self.engine.create_company(
            name="Тест",
            stage="pre_seed",
            initial_mrr=5000
        )
        self.engine.load_company(company_id)
        
        recs = self.engine.get_recommendations(limit=5)
        assert isinstance(recs, list)
        assert len(recs) <= 5
        
        if recs:
            assert 'id' in recs[0]
            assert 'title' in recs[0]
            assert 'priority' in recs[0]
    
    def test_detect_anomalies(self):
        """Тест обнаружения аномалий"""
        company_id = self.engine.create_company(name="Тест")
        
        # Создаем историю с аномалией
        history = [
            {'mrr': 1000, 'customers': 10},
            {'mrr': 1500, 'customers': 15},
            {'mrr': 3000, 'customers': 30},  # скачок
        ]
        self.engine.history = history
        
        anomalies = self.engine.detect_anomalies()
        assert isinstance(anomalies, list)
    
    def test_run_scenario(self):
        """Тест запуска сценариев"""
        company_id = self.engine.create_company(
            name="Тест",
            stage="seed",
            initial_cash=100000,
            initial_mrr=10000
        )
        self.engine.load_company(company_id)
        
        scenarios = [
            "нанять разработчика (+$5000/мес)",
            "сократить маркетинг (-30%)",
            "привлечь инвестиции $200k"
        ]
        
        for scenario in scenarios:
            result = self.engine.run_scenario(scenario)
            assert isinstance(result, str)
            assert len(result) > 0
    
    def test_tasks_management(self):
        """Тест управления задачами"""
        company_id = self.engine.create_company(name="Тест")
        self.engine.load_company(company_id)
        
        # Создаем задачу из рекомендации
        self.engine.create_task_from_recommendation(1)
        
        # Получаем задачи
        tasks = self.engine.get_pending_tasks()
        assert len(tasks) >= 1
        
        if tasks:
            # Завершаем задачу
            task_id = tasks[0]['id']
            self.engine.complete_task(task_id)
            
            # Проверяем, что задача завершена
            updated_tasks = self.engine.get_pending_tasks()
            assert all(t['id'] != task_id for t in updated_tasks)
    
    def test_get_financial_plan(self):
        """Тест получения финансового плана"""
        stages = ["idea", "pre_seed", "seed", "series_a"]
        
        for stage in stages:
            company_id = self.engine.create_company(
                name=f"Тест {stage}",
                stage=stage,
                initial_mrr=10000
            )
            self.engine.load_company(company_id)
            
            plan = self.engine.get_financial_plan()
            assert not plan.empty
            assert 'month' in plan.columns
            assert 'revenue' in plan.columns or 'expenses' in plan.columns
    
    def test_load_demo_data(self):
        """Тест загрузки демо-данных"""
        self.engine.load_demo_data()
        
        companies = self.engine.get_all_companies()
        assert len(companies) > 0
        
        # Проверяем, что созданы компании разных стадий
        stages = {c['stage'] for c in companies}
        assert 'idea' in stages
        assert 'pre_seed' in stages
        assert 'seed' in stages
    
    def test_get_all_data(self):
        """Тест получения всех данных для экспорта"""
        company_id = self.engine.create_company(name="Тест")
        self.engine.load_company(company_id)
        
        data = self.engine.get_all_data()
        assert 'company' in data
        assert 'history' in data
        assert 'runway' in data
        assert 'tasks' in data
        assert 'plans' in data
        assert 'stage_metrics' in data