"""
Утилиты для работы с JSON данными
Инициализация демо-данных для всех стадий
"""

import json
import shutil
import uuid
from datetime import datetime, timedelta
from typing import Dict, List
import os
from .models import Company, Plan, Task
from .repository import Repository


class JSONBackup:
    """Класс для создания бэкапов JSON файлов"""
    
    def __init__(self, data_dir: str = "data/storage"):
        self.repo = Repository(data_dir)
        self.data_dir = data_dir
    
    def create_backup(self, suffix: str = "") -> str:
        """Создание бэкапа всех данных"""
        return self.repo.create_backup(suffix)
    
    def restore_backup(self, backup_name: str):
        """Восстановление из бэкапа"""
        self.repo.restore_backup(backup_name)
    
    def list_backups(self) -> List[str]:
        """Список доступных бэкапов"""
        return self.repo.list_backups()


def init_demo_data(user_phone: str = "79991234567"):
    """
    Инициализация демо-данных для всех стадий
    
    Args:
        user_phone: Телефон пользователя, которому принадлежат компании
    """
    repo = Repository()
    
    # Создаем компании разных стадий для демо
    demo_companies = [
        {
            "name": "💡 Идея: AI для здоровья",
            "stage": "idea",
            "mrr": 0,
            "customers": 0,
            "cash": 50000,
            "burn": 5000,
            "interviews": 15,
            "hypotheses": 8,
            "potential_clients": 25,
            "description": "Стартап на стадии идеи. Создаем AI-помощника для персонализированных рекомендаций по здоровью. Провели 15 интервью, проверяем гипотезы."
        },
        {
            "name": "🚀 Pre-seed: Финтех для фрилансеров",
            "stage": "pre_seed",
            "mrr": 5000,
            "customers": 50,
            "cash": 100000,
            "burn": 30000,
            "cac": 600,
            "ltv": 3000,
            "churn": 0.10,
            "trials": 100,
            "trial_to_paid": 0.5,
            "description": "Первые продажи, ищем product-market fit. Платформа для автоматизации финансов фрилансеров."
        },
        {
            "name": "🌱 Seed: CRM для малого бизнеса",
            "stage": "seed",
            "mrr": 50000,
            "customers": 300,
            "cash": 500000,
            "burn": 40000,
            "cac": 800,
            "ltv": 4000,
            "churn": 0.05,
            "gross_margin": 0.75,
            "description": "Растем, готовимся к Series A. Простая CRM для микробизнеса с AI-помощником."
        },
        {
            "name": "📈 Series A: Маркетплейс услуг",
            "stage": "series_a",
            "mrr": 250000,
            "customers": 1500,
            "cash": 2000000,
            "burn": 150000,
            "cac": 1200,
            "ltv": 6000,
            "churn": 0.03,
            "gross_margin": 0.78,
            "magic_number": 0.9,
            "team_size": 25,
            "description": "Масштабируемся на новые регионы. Платформа для поиска локальных услуг."
        },
        {
            "name": "⚡ Series B: Образовательная платформа",
            "stage": "series_b",
            "mrr": 1000000,
            "customers": 8000,
            "cash": 10000000,
            "burn": 400000,
            "cac": 2000,
            "ltv": 12000,
            "churn": 0.02,
            "gross_margin": 0.82,
            "net_dollar_retention": 115,
            "team_size": 80,
            "description": "Быстрый рост, международная экспансия. B2B платформа для корпоративного обучения."
        },
        {
            "name": "🏢 Series C: SaaS аналитика",
            "stage": "series_c",
            "mrr": 5000000,
            "customers": 25000,
            "cash": 50000000,
            "burn": 1500000,
            "cac": 5000,
            "ltv": 25000,
            "churn": 0.015,
            "gross_margin": 0.85,
            "ebitda": 10000000,
            "team_size": 200,
            "description": "Зрелый бизнес, подготовка к IPO. Платформа для бизнес-аналитики."
        }
    ]
    
    for demo in demo_companies:
        # Создаем компанию
        company_id = str(uuid.uuid4())
        company = Company(
            id=company_id,
            name=demo["name"],
            stage=demo["stage"],
            owner_phone=user_phone,
            created_at=datetime.now(),
            description=demo.get("description", ""),
            mrr=demo["mrr"],
            customers=demo["customers"],
            cash_balance=demo["cash"],
            monthly_burn=demo["burn"],
            cac=demo.get("cac", 0),
            ltv=demo.get("ltv", 0),
            churn_rate=demo.get("churn", 0),
            gross_margin=demo.get("gross_margin", 0),
            interviews=demo.get("interviews", 0),
            hypotheses_tested=demo.get("hypotheses", 0),
            potential_clients=demo.get("potential_clients", 0),
            trials=demo.get("trials", 0),
            trial_to_paid_rate=demo.get("trial_to_paid", 0),
            magic_number=demo.get("magic_number", 0),
            net_dollar_retention=demo.get("net_dollar_retention", 0),
            ebitda=demo.get("ebitda", 0),
            team_size=demo.get("team_size", 1)
        )
        
        # Рассчитываем производные метрики
        company.calculate_derived_metrics()
        
        # Сохраняем компанию
        repo.save_company(company_id, company.to_dict())
        
        # Добавляем в индекс
        companies = repo.load_companies()
        companies.append({
            'id': company_id,
            'name': company.name,
            'stage': company.stage,
            'owner_phone': company.owner_phone,
            'created_at': company.created_at.isoformat()
        })
        repo.save_companies(companies)
        
        # Добавляем компанию пользователю
        repo.add_company_to_user(user_phone, company_id)
        
        # Генерируем историю
        history = []
        for i in range(12):
            date = datetime.now() - timedelta(days=30*(12-i))
            growth_factor = 1 + (0.1 * i)  # 10% рост в месяц
            history.append({
                'id': str(uuid.uuid4()),
                'date': date.isoformat(),
                'mrr': demo["mrr"] * growth_factor,
                'customers': int(demo["customers"] * growth_factor),
                'cash': demo["cash"] - demo["burn"] * i,
                'burn': demo["burn"]
            })
        repo.save_company_history(company_id, history)
        
        # Создаем план для компании
        from config.constants import StartupStage
        stage_metrics = StartupStage.get_metrics_for_stage(demo["stage"])
        
        plan = Plan(
            id=str(uuid.uuid4()),
            company_id=company_id,
            name=f"План развития {demo['stage']}",
            period="quarter",
            start_date=datetime.now(),
            end_date=datetime.now() + timedelta(days=90),
            goals=[
                f"Достичь MRR ${stage_metrics['target_mrr']:,}" if stage_metrics['target_mrr'] else "Валидировать гипотезы",
                f"Привлечь {stage_metrics['target_customers']} клиентов" if stage_metrics['target_customers'] else "Найти первых клиентов",
                *stage_metrics['focus']
            ],
            targets={
                'mrr': stage_metrics['target_mrr'] or 0,
                'customers': stage_metrics['target_customers'] or 0,
                'churn': stage_metrics['target_churn'] or 0
            },
            status='active'
        )
        repo.add_plan(company_id, plan.to_dict())
        
        # Создаем задачи для компании
        tasks = [
            {
                'id': str(uuid.uuid4()),
                'company_id': company_id,
                'title': f"Анализ метрик для {demo['stage']}",
                'description': f"Провести анализ ключевых метрик с учетом стадии {demo['stage']}",
                'category': 'analytics',
                'priority': 'high',
                'status': 'pending',
                'created_at': datetime.now().isoformat(),
                'due_date': (datetime.now() + timedelta(days=7)).isoformat(),
                'metrics_to_track': StartupStage.get_metrics_for_stage(demo["stage"]).get('focus', [])
            },
            {
                'id': str(uuid.uuid4()),
                'company_id': company_id,
                'title': f"Подготовка к следующей стадии",
                'description': f"Определить шаги для перехода на {StartupStage.get_next_stage(demo['stage'])}",
                'category': 'strategy',
                'priority': 'medium',
                'status': 'pending',
                'created_at': datetime.now().isoformat(),
                'due_date': (datetime.now() + timedelta(days=14)).isoformat(),
                'metrics_to_track': []
            }
        ]
        
        for task in tasks:
            repo.add_task(company_id, task)
    
    # Создаем тестового пользователя, если его нет
    users = repo.load_users()
    if user_phone not in users:
        users[user_phone] = {
            'phone': user_phone,
            'name': 'Демо-пользователь',
            'created_at': datetime.now().isoformat(),
            'companies': [c['id'] for c in repo.load_companies() if c.get('owner_phone') == user_phone]
        }
        repo.save_users(users)
    
    print("✅ Демо-данные инициализированы")
    print(f"   Создано {len(demo_companies)} компаний для всех стадий")
    print(f"   Телефон пользователя: {user_phone}")


def migrate_to_multi_company():
    """Миграция со старой структуры (одна компания) на новую"""
    old_repo = Repository()  # старая структура
    new_repo = Repository()  # новая структура будет использовать другие директории
    
    # Проверяем, есть ли старая компания
    old_company = old_repo.load_company()
    if not old_company:
        print("Нет данных для миграции")
        return
    
    # Создаем новую компанию
    company_id = str(uuid.uuid4())
    old_company['id'] = company_id
    old_company['owner_phone'] = 'default_user'
    
    new_repo.save_company(company_id, old_company)
    
    # Добавляем в индекс
    companies = new_repo.load_companies()
    companies.append({
        'id': company_id,
        'name': old_company.get('name', 'Мигрированная компания'),
        'stage': old_company.get('stage', 'pre_seed'),
        'owner_phone': 'default_user',
        'created_at': datetime.now().isoformat()
    })
    new_repo.save_companies(companies)
    
    # Мигрируем историю
    history = old_repo.load_history()
    if history:
        new_repo.save_company_history(company_id, history)
    
    # Мигрируем задачи
    tasks = old_repo.load_tasks()
    if tasks:
        for task in tasks:
            task['company_id'] = company_id
        new_repo.save_tasks(company_id, tasks)
    
    print(f"✅ Миграция завершена. Создана компания с ID: {company_id}")


if __name__ == "__main__":
    # При запуске как скрипт - инициализируем демо-данные
    init_demo_data()