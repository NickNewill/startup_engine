"""
Еженедельный дайджест для команды
С поддержкой всех стадий и множества компаний
"""

from typing import Dict, List, Optional
from datetime import datetime, timedelta
import json


class WeeklyDigest:
    """Генератор еженедельного дайджеста с учетом стадии"""
    
    def __init__(self, company_id: str, company_data: Dict, 
                 metrics_history: List[Dict], tasks: List[Dict] = None,
                 plans: List[Dict] = None):
        """
        Args:
            company_id: ID компании
            company_data: Данные компании
            metrics_history: История метрик
            tasks: Активные задачи
            plans: Планы компании
        """
        self.company_id = company_id
        self.company_data = company_data
        self.metrics_history = metrics_history
        self.tasks = tasks or []
        self.plans = plans or []
        self.stage = company_data.get('stage', 'pre_seed')
    
    def generate_digest(self) -> str:
        """Генерация еженедельного дайджеста"""
        week_number = datetime.now().isocalendar()[1]
        
        digest = []
        digest.append("=" * 70)
        digest.append(f"📊 ЕЖЕНЕДЕЛЬНЫЙ ДАЙДЖЕСТ #{week_number}")
        digest.append(f"📅 {datetime.now().strftime('%d %B %Y')}")
        digest.append(f"🏢 {self.company_data.get('name', 'Компания')} | Стадия: {self.stage.upper()}")
        digest.append("=" * 70)
        digest.append("")
        
        # Текущие метрики
        digest.extend(self._format_current_metrics())
        
        # Изменения за неделю
        digest.extend(self._format_weekly_changes())
        
        # Прогресс по плану
        digest.extend(self._format_plan_progress())
        
        # Активные задачи
        digest.extend(self._format_active_tasks())
        
        # Ключевые достижения
        digest.extend(self._format_achievements())
        
        # Проблемы и риски
        digest.extend(self._format_risks())
        
        # Планы на следующую неделю
        digest.extend(self._format_next_week_plans())
        
        # Стадия-специфичный совет
        digest.extend(self._format_stage_advice())
        
        digest.append("")
        digest.append("=" * 70)
        digest.append("Хорошей недели! 🚀")
        digest.append("=" * 70)
        
        return "\n".join(digest)
    
    def _format_current_metrics(self) -> List[str]:
        """Форматирование текущих метрик"""
        lines = []
        lines.append("📊 ТЕКУЩИЕ МЕТРИКИ:")
        
        # Основные метрики
        metrics = [
            ("MRR", f"${self.company_data.get('mrr', 0):,.0f}"),
            ("Клиенты", f"{self.company_data.get('customers', 0):,d}"),
            ("CAC", f"${self.company_data.get('cac', 0):,.0f}"),
            ("LTV", f"${self.company_data.get('ltv', 0):,.0f}"),
            ("Churn", f"{self.company_data.get('churn', 0)*100:.1f}%"),
            ("Runway", f"{self.company_data.get('runway', 0):.1f} мес"),
            ("Cash", f"${self.company_data.get('cash_balance', 0):,.0f}"),
            ("Burn", f"${self.company_data.get('monthly_burn', 0):,.0f}/мес"),
        ]
        
        # Стадия-специфичные метрики
        if self.stage == "idea":
            metrics.extend([
                ("Интервью", str(self.company_data.get('interviews', 0))),
                ("Гипотезы", str(self.company_data.get('hypotheses_tested', 0))),
            ])
        elif self.stage in ["pre_seed", "seed"]:
            ltv_cac = self.company_data.get('ltv_cac_ratio', 0)
            metrics.append(("LTV/CAC", f"{ltv_cac:.1f}x"))
        elif self.stage in ["series_a", "series_b"]:
            metrics.append(("Gross Margin", f"{self.company_data.get('gross_margin', 0)*100:.1f}%"))
            metrics.append(("Magic Number", f"{self.company_data.get('magic_number', 0):.2f}"))
        
        # Форматируем в две колонки
        for i in range(0, len(metrics), 2):
            left = f"   {metrics[i][0]}: {metrics[i][1]:>12}"
            if i + 1 < len(metrics):
                right = f"   {metrics[i+1][0]}: {metrics[i+1][1]:>12}"
                lines.append(left + right)
            else:
                lines.append(left)
        
        lines.append("")
        return lines
    
    def _format_weekly_changes(self) -> List[str]:
        """Форматирование изменений за неделю"""
        lines = []
        lines.append("📈 ИЗМЕНЕНИЯ ЗА НЕДЕЛЮ:")
        
        if len(self.metrics_history) >= 2:
            prev = self.metrics_history[-2]
            curr = self.metrics_history[-1]
            
            changes = [
                ("MRR", curr.get('mrr', 0), prev.get('mrr', 1)),
                ("Клиенты", curr.get('customers', 0), prev.get('customers', 1)),
            ]
            
            for name, current, previous in changes:
                change = current - previous
                change_pct = (change / previous) * 100 if previous > 0 else 0
                arrow = "▲" if change > 0 else "▼" if change < 0 else "→"
                color = "🟢" if change > 0 else "🔴" if change < 0 else "⚪"
                
                if name == "MRR":
                    lines.append(f"   {color} {arrow} {name}: ${current:,.0f} ({change:+,.0f} / {change_pct:+.1f}%)")
                elif name == "Клиенты":
                    lines.append(f"   {color} {arrow} {name}: {current:,.0f} ({change:+,.0f} / {change_pct:+.1f}%)")
            
            # Churn change
            curr_churn = curr.get('churn', 0)
            prev_churn = prev.get('churn', 0)
            if curr_churn > 0:
                churn_change = curr_churn - prev_churn
                churn_color = "🔴" if churn_change > 0 else "🟢" if churn_change < 0 else "⚪"
                churn_arrow = "▲" if churn_change > 0 else "▼" if churn_change < 0 else "→"
                lines.append(f"   {churn_color} {churn_arrow} Churn: {curr_churn*100:.1f}% ({churn_change*100:+.1f}%)")
        else:
            lines.append("   Недостаточно данных для анализа динамики")
        
        lines.append("")
        return lines
    
    def _format_plan_progress(self) -> List[str]:
        """Форматирование прогресса по плану"""
        lines = []
        
        # Ищем активный план
        active_plan = next((p for p in self.plans if p.get('status') == 'active'), None)
        
        if active_plan:
            lines.append("🎯 ПРОГРЕСС ПО ПЛАНУ:")
            lines.append(f"   План: {active_plan.get('name')}")
            
            targets = active_plan.get('targets', {})
            for metric, target in targets.items():
                if target > 0:
                    current = self.company_data.get(metric, 0)
                    progress = (current / target) * 100
                    bar = self._progress_bar(progress)
                    lines.append(f"   {metric.upper()}: {bar} {progress:.1f}% ({current:,.0f} / {target:,.0f})")
            
            lines.append("")
        else:
            # Если нет активного плана, предлагаем создать
            lines.append("📋 Нет активного плана. Создайте план в разделе Планирование.")
            lines.append("")
        
        return lines
    
    def _format_active_tasks(self) -> List[str]:
        """Форматирование активных задач"""
        lines = []
        
        # Фильтруем активные задачи
        active_tasks = [t for t in self.tasks if t.get('status') in ['pending', 'in_progress']]
        
        if active_tasks:
            lines.append("📋 АКТИВНЫЕ ЗАДАЧИ:")
            
            # Сортируем по приоритету
            priority_order = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3}
            sorted_tasks = sorted(active_tasks, 
                                 key=lambda x: priority_order.get(x.get('priority', 'medium'), 2))
            
            for task in sorted_tasks[:5]:  # Показываем топ-5 задач
                priority_color = {
                    'critical': '🔴',
                    'high': '🟡',
                    'medium': '🟢',
                    'low': '⚪'
                }.get(task.get('priority', 'medium'), '⚪')
                
                due = task.get('due_date', '')
                due_text = f"(до {due[:10]})" if due else ""
                
                lines.append(f"   {priority_color} {task.get('title')} {due_text}")
            
            if len(active_tasks) > 5:
                lines.append(f"   ... и еще {len(active_tasks) - 5} задач")
            
            lines.append("")
        else:
            lines.append("✅ Нет активных задач")
            lines.append("")
        
        return lines
    
    def _format_achievements(self) -> List[str]:
        """Форматирование достижений"""
        lines = []
        lines.append("🏆 КЛЮЧЕВЫЕ ДОСТИЖЕНИЯ:")
        
        achievements = []
        
        # Анализируем историю для поиска достижений
        if len(self.metrics_history) >= 2:
            last = self.metrics_history[-1]
            prev = self.metrics_history[-2]
            
            # Рост MRR
            mrr_growth = ((last.get('mrr', 0) - prev.get('mrr', 1)) / prev.get('mrr', 1)) * 100
            if mrr_growth > 10:
                achievements.append(f"Рост MRR на {mrr_growth:.1f}%")
            
            # Новые клиенты
            cust_growth = last.get('customers', 0) - prev.get('customers', 0)
            if cust_growth > 0:
                achievements.append(f"+{cust_growth} новых клиентов")
            
            # Снижение churn
            churn_change = prev.get('churn', 0) - last.get('churn', 0)
            if churn_change > 0:
                achievements.append(f"Снижение churn на {churn_change*100:.1f}%")
        
        # Достижения из выполненных задач
        completed_tasks = [t for t in self.tasks if t.get('status') == 'completed' 
                          and self._is_this_week(t.get('completed_at', ''))]
        
        if completed_tasks:
            achievements.append(f"Выполнено {len(completed_tasks)} задач")
        
        if achievements:
            for achievement in achievements[:3]:  # Топ-3 достижения
                lines.append(f"   ✅ {achievement}")
        else:
            lines.append("   Нет значимых достижений на этой неделе")
        
        lines.append("")
        return lines
    
    def _format_risks(self) -> List[str]:
        """Форматирование проблем и рисков"""
        lines = []
        lines.append("⚠️ ПРОБЛЕМЫ И РИСКИ:")
        
        risks = []
        
        # Анализ метрик
        runway = self.company_data.get('runway', 12)
        if runway < 6:
            risks.append(f"🔴 Критический runway: {runway:.1f} месяцев")
        elif runway < 12:
            risks.append(f"🟡 Runway требует внимания: {runway:.1f} месяцев")
        
        churn = self.company_data.get('churn', 0)
        if churn > 0.05:
            risks.append(f"🔴 Высокий отток: {churn*100:.1f}%")
        
        ltv_cac = self.company_data.get('ltv_cac_ratio', 0)
        if ltv_cac < 3 and ltv_cac > 0:
            risks.append(f"🟡 Слабая unit-экономика: LTV/CAC = {ltv_cac:.1f}x")
        
        # Просроченные задачи
        overdue_tasks = [t for t in self.tasks if self._is_overdue(t)]
        if overdue_tasks:
            risks.append(f"⚠️ {len(overdue_tasks)} просроченных задач")
        
        if risks:
            for risk in risks[:3]:
                lines.append(f"   {risk}")
        else:
            lines.append("   Критических проблем не обнаружено")
        
        lines.append("")
        return lines
    
    def _format_next_week_plans(self) -> List[str]:
        """Форматирование планов на следующую неделю"""
        lines = []
        lines.append("📋 ПЛАНЫ НА СЛЕДУЮЩУЮ НЕДЕЛЮ:")
        
        # Получаем задачи с высоким приоритетом
        high_priority_tasks = [t for t in self.tasks 
                               if t.get('status') == 'pending' 
                               and t.get('priority') in ['critical', 'high']]
        
        if high_priority_tasks:
            for task in high_priority_tasks[:3]:
                lines.append(f"   • {task.get('title')}")
        else:
            # Генерируем рекомендации на основе стадии
            recommendations = self._get_stage_recommendations()
            for rec in recommendations[:3]:
                lines.append(f"   • {rec}")
        
        lines.append("")
        return lines
    
    def _format_stage_advice(self) -> List[str]:
        """Форматирование совета для стадии"""
        lines = []
        lines.append("💡 СОВЕТ НЕДЕЛИ:")
        
        advice = {
            "idea": "Проведи 5 интервью с потенциальными клиентами. Не пиши код, пока не проверишь гипотезы.",
            "pre_seed": "Сфокусируйся на одном канале привлечения. Добейся repeatable sales.",
            "seed": "Анализируй retention. Если клиенты не возвращаются - нет product-market fit.",
            "series_a": "Строй систему и процессы. Твоя задача - сделать рост предсказуемым.",
            "series_b": "Думай о международной экспансии. Ищи M&A возможности.",
            "series_c": "Фокус на прибыльности и подготовке к IPO.",
            "series_d": "Готовься к публичности. Усиливай корпоративное управление.",
            "public": "Работай с аналитиками и выполняй прогнозы."
        }
        
        lines.append(f"   {advice.get(self.stage, advice['pre_seed'])}")
        lines.append("")
        
        return lines
    
    def generate_slack_message(self) -> str:
        """Генерация сообщения для Slack"""
        week_number = datetime.now().isocalendar()[1]
        
        # Текущие метрики
        mrr = self.company_data.get('mrr', 0)
        customers = self.company_data.get('customers', 0)
        runway = self.company_data.get('runway', 0)
        churn = self.company_data.get('churn', 0)
        
        # Изменения за неделю
        changes = ""
        if len(self.metrics_history) >= 2:
            prev = self.metrics_history[-2]
            curr = self.metrics_history[-1]
            
            mrr_change = curr.get('mrr', 0) - prev.get('mrr', 0)
            mrr_pct = (mrr_change / prev.get('mrr', 1)) * 100
            mrr_arrow = "📈" if mrr_change > 0 else "📉" if mrr_change < 0 else "➡️"
            
            changes = f"{mrr_arrow} MRR: {mrr_change:+,.0f} ({mrr_pct:+.1f}%)"
        
        # Активные задачи
        active_tasks = len([t for t in self.tasks if t.get('status') == 'pending'])
        
        # Достижения
        achievements = []
        if len(self.metrics_history) >= 2:
            last = self.metrics_history[-1]
            prev = self.metrics_history[-2]
            
            if last.get('customers', 0) > prev.get('customers', 0):
                achievements.append(f"👥 Новые клиенты: +{last.get('customers', 0) - prev.get('customers', 0)}")
            
            if last.get('churn', 1) < prev.get('churn', 0):
                achievements.append(f"📉 Churn снижен")
        
        achievements_text = "\n".join([f"  {a}" for a in achievements]) if achievements else "  Пока нет"

        return f"""
*🚀 Еженедельный дайджест #{week_number}*
*{self.company_data.get('name', 'Компания')}* | Стадия: `{self.stage}`

*📊 Метрики*
• MRR: `${mrr:,.0f}`
• Клиенты: `{customers:,d}`
• Runway: `{runway:.1f} мес`
• Churn: `{churn*100:.1f}%`
{changes}

*📋 Задачи*
• Активных задач: `{active_tasks}`

*🏆 Достижения*
{achievements_text}

*🎯 Фокус недели*
{self._get_stage_focus()}

#startup #{self.stage} #metrics
"""

    def generate_email(self) -> str:
        """Генерация email-рассылки"""
        return f"""
<html>
<head>
    <style>
        body {{ font-family: Arial, sans-serif; }}
        .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px; text-align: center; }}
        .section {{ margin: 20px; padding: 20px; background: #f5f5f5; border-radius: 10px; }}
        .metric {{ display: inline-block; margin: 10px; padding: 10px; background: white; border-radius: 5px; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>🚀 Startup Engine Weekly</h1>
        <h2>{self.company_data.get('name', 'Компания')} - Неделя {datetime.now().isocalendar()[1]}</h2>
    </div>
    
    <div class="section">
        <h3>📊 Ключевые метрики</h3>
        <div class="metric">MRR: ${self.company_data.get('mrr', 0):,.0f}</div>
        <div class="metric">Клиенты: {self.company_data.get('customers', 0):,d}</div>
        <div class="metric">Runway: {self.company_data.get('runway', 0):.1f} мес</div>
    </div>
    
    <div class="section">
        <h3>🎯 Фокус на этой неделе</h3>
        <p>{self._get_stage_focus()}</p>
    </div>
    
    <div class="section">
        <h3>📋 Задачи</h3>
        <ul>
            {self._format_tasks_html()}
        </ul>
    </div>
    
    <div class="section">
        <h3>💡 Совет недели</h3>
        <p>{self._get_stage_advice_text()}</p>
    </div>
</body>
</html>
"""
    
    def _progress_bar(self, percent: float, width: int = 20) -> str:
        """Создание прогресс-бара"""
        filled = int(width * percent / 100)
        bar = "█" * filled + "░" * (width - filled)
        return bar
    
    def _is_this_week(self, date_str: str) -> bool:
        """Проверка, была ли дата на этой неделе"""
        if not date_str:
            return False
        
        try:
            date = datetime.fromisoformat(date_str)
            this_week = datetime.now().isocalendar()[1]
            return date.isocalendar()[1] == this_week
        except:
            return False
    
    def _is_overdue(self, task: Dict) -> bool:
        """Проверка, просрочена ли задача"""
        due = task.get('due_date')
        if not due or task.get('status') == 'completed':
            return False
        
        try:
            due_date = datetime.fromisoformat(due)
            return due_date < datetime.now() and task.get('status') != 'completed'
        except:
            return False
    
    def _get_stage_recommendations(self) -> List[str]:
        """Получение рекомендаций для стадии"""
        recs = {
            "idea": [
                "Проведи 5 интервью с потенциальными клиентами",
                "Сформулируй 3 ключевые гипотезы для проверки",
                "Найди 10 email'ов потенциальных клиентов"
            ],
            "pre_seed": [
                "Сфокусируйся на одном канале привлечения",
                "Позвони 3 клиентам лично",
                "Улучши онбординг на основе обратной связи"
            ],
            "seed": [
                "Проанализируй retention когорт",
                "Проведи A/B тест ценообразования",
                "Запусти реферальную программу"
            ],
            "series_a": [
                "Найми первого sales-менеджера",
                "Внедри CRM и систему отчетности",
                "Запусти платное привлечение"
            ],
            "series_b": [
                "Исследуй новый рынок",
                "Рассмотри M&A возможности",
                "Оптимизируй unit-экономику"
            ],
        }
        
        return recs.get(self.stage, recs['pre_seed'])
    
    def _get_stage_focus(self) -> str:
        """Получение фокуса для стадии"""
        focuses = {
            "idea": "Валидация гипотез через интервью",
            "pre_seed": "Первые продажи и поиск каналов",
            "seed": "Улучшение retention и unit-экономики",
            "series_a": "Масштабирование и построение команды",
            "series_b": "Международная экспансия",
            "series_c": "Подготовка к IPO",
        }
        return focuses.get(self.stage, "Рост и развитие")
    
    def _get_stage_advice_text(self) -> str:
        """Получение текста совета для стадии"""
        advice = {
            "idea": "Не пиши код, пока не проверишь гипотезы. Лучший способ проверки - интервью.",
            "pre_seed": "Ищи repeatable sales process. Один работающий канал лучше десяти неработающих.",
            "seed": "Retention - главная метрика. Если клиенты не возвращаются, нет product-market fit.",
            "series_a": "Строй систему. Без процессов масштабирование невозможно.",
            "series_b": "Думай глобально. Локальный рынок может быть слишком мал.",
            "series_c": "Фокус на прибыльности и предсказуемости.",
        }
        return advice.get(self.stage, advice['pre_seed'])
    
    def _format_tasks_html(self) -> str:
        """Форматирование задач для HTML"""
        active_tasks = [t for t in self.tasks if t.get('status') in ['pending', 'in_progress']]
        
        if not active_tasks:
            return "<li>Нет активных задач</li>"
        
        html = ""
        for task in active_tasks[:5]:
            priority_color = {
                'critical': 'red',
                'high': 'orange',
                'medium': 'blue',
                'low': 'gray'
            }.get(task.get('priority', 'medium'), 'black')
            
            html += f'<li style="color: {priority_color};">{task.get("title")}</li>'
        
        return html