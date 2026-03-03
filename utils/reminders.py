"""
Система напоминаний для регулярного ввода данных
"""

from typing import Dict, List, Optional
from datetime import datetime, timedelta
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import streamlit as st

from data.repository import Repository
from config.settings import Settings


class ReminderManager:
    """Менеджер напоминаний о вводе данных"""
    
    def __init__(self):
        self.settings = Settings()
        self.repo = Repository()
        self.reminders = {}
    
    def check_and_send_reminders(self) -> List[Dict]:
        """Проверка и отправка напоминаний"""
        sent = []
        companies = self.repo.load_companies()
        
        for company in companies:
            company_id = company['id']
            history = self.repo.load_company_history(company_id)
            
            # Проверяем, когда были введены последние данные
            last_entry = self._get_last_entry_date(history)
            reminder = self._should_remind(company, last_entry)
            
            if reminder:
                self._send_reminder(company, reminder)
                sent.append({
                    'company_id': company_id,
                    'company_name': company['name'],
                    'reminder_type': reminder['type'],
                    'sent_at': datetime.now().isoformat()
                })
        
        return sent
    
    def _get_last_entry_date(self, history: List[Dict]) -> Optional[datetime]:
        """Получение даты последней записи"""
        if not history:
            return None
        
        # Ищем записи от пользователя (не автоматические)
        user_entries = [h for h in history if h.get('recorded_by') == 'user']
        if not user_entries:
            return None
        
        last = user_entries[-1]
        return datetime.fromisoformat(last['date'])
    
    def _should_remind(self, company: Dict, last_entry: Optional[datetime]) -> Optional[Dict]:
        """Проверка, нужно ли напоминание"""
        if not last_entry:
            # Никогда не было ввода данных
            return {
                'type': 'first_time',
                'message': 'Добро пожаловать! Пора ввести первые данные о компании.'
            }
        
        now = datetime.now()
        days_since = (now - last_entry).days
        
        # Настройки периодичности
        if days_since >= 1:
            return {
                'type': 'daily',
                'days': days_since,
                'message': f'Не вводили данные {days_since} дней. Пора обновить метрики!'
            }
        
        return None
    
    def _send_reminder(self, company: Dict, reminder: Dict):
        """Отправка напоминания (в демо-режиме - в st.info)"""
        # В демо-режиме просто показываем в интерфейсе
        message = f"🔔 Напоминание для {company['name']}: {reminder['message']}"
        
        # Здесь можно добавить реальную отправку email/SMS
        if self.settings.ENABLE_EMAIL_NOTIFICATIONS:
            self._send_email(company, reminder)
        
        # Временно сохраняем в st.session_state
        if 'reminders' not in st.session_state:
            st.session_state.reminders = []
        st.session_state.reminders.append({
            'company': company['name'],
            'message': reminder['message'],
            'timestamp': datetime.now().isoformat()
        })
    
    def _send_email(self, company: Dict, reminder: Dict):
        """Отправка email (заглушка)"""
        # Реальная реализация требует SMTP настроек
        pass


class DataEntryScheduler:
    """Планировщик ввода данных"""
    
    def __init__(self):
        self.frequencies = {
            'daily': 1,
            'weekly': 7,
            'biweekly': 14,
            'monthly': 30,
            'quarterly': 90,
            'yearly': 365
        }
    
    def get_next_entry_date(self, last_entry: datetime, frequency: str) -> datetime:
        """Получение следующей даты ввода"""
        days = self.frequencies.get(frequency, 7)
        return last_entry + timedelta(days=days)
    
    def is_due(self, last_entry: datetime, frequency: str) -> bool:
        """Проверка, пора ли вводить данные"""
        next_date = self.get_next_entry_date(last_entry, frequency)
        return datetime.now() >= next_date
    
    def get_recommended_frequency(self, stage: str) -> str:
        """Рекомендуемая частота ввода в зависимости от стадии"""
        frequencies = {
            "idea": "weekly",      # Идея - раз в неделю
            "pre_seed": "weekly",   # Pre-seed - раз в неделю
            "seed": "biweekly",     # Seed - раз в 2 недели
            "series_a": "monthly",  # Series A - раз в месяц
            "series_b": "monthly",  # Series B - раз в месяц
            "series_c": "quarterly", # Series C - раз в квартал
            "series_d": "quarterly",
            "public": "quarterly"
        }
        return frequencies.get(stage, "monthly")