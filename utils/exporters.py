"""
Экспорт данных в различные форматы
С поддержкой множества компаний и всех стадий
"""

import json
import csv
import io
from typing import Dict, List, Any, Optional
from datetime import datetime
import pandas as pd
import plotly.graph_objects as go
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
import io as python_io

from config.constants import StartupStage, STAGE_THRESHOLDS


class ExportGenerator:
    """Генератор экспортов с поддержкой всех стадий"""
    
    @staticmethod
    def to_json(data: Dict) -> str:
        """Экспорт в JSON с поддержкой datetime"""
        def json_serializer(obj):
            if isinstance(obj, datetime):
                return obj.isoformat()
            raise TypeError(f"Type {type(obj)} not serializable")
        
        return json.dumps(data, indent=2, default=json_serializer, ensure_ascii=False)
    
    @staticmethod
    def to_csv(data: List[Dict]) -> str:
        """Экспорт в CSV"""
        if not data:
            return ""
        
        output = io.StringIO()
        if data:
            # Получаем все возможные ключи
            fieldnames = set()
            for row in data:
                fieldnames.update(row.keys())
            fieldnames = sorted(list(fieldnames))
            
            writer = csv.DictWriter(output, fieldnames=fieldnames)
            writer.writeheader()
            
            for row in data:
                # Конвертируем datetime в строки
                row_copy = {}
                for k, v in row.items():
                    if isinstance(v, datetime):
                        row_copy[k] = v.isoformat()
                    elif isinstance(v, dict) or isinstance(v, list):
                        row_copy[k] = json.dumps(v, ensure_ascii=False)
                    else:
                        row_copy[k] = v
                writer.writerow(row_copy)
        
        return output.getvalue()
    
    @staticmethod
    def to_excel(data: Dict) -> bytes:
        """Экспорт в Excel с несколькими листами"""
        output = io.BytesIO()
        
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            for sheet_name, sheet_data in data.items():
                if isinstance(sheet_data, list) and sheet_data:
                    # Конвертируем datetime в строки для Excel
                    df_data = []
                    for row in sheet_data:
                        row_copy = {}
                        for k, v in row.items():
                            if isinstance(v, datetime):
                                row_copy[k] = v.isoformat()
                            else:
                                row_copy[k] = v
                        df_data.append(row_copy)
                    df = pd.DataFrame(df_data)
                elif isinstance(sheet_data, dict):
                    df = pd.DataFrame([sheet_data])
                else:
                    continue
                
                # Ограничиваем имя листа 31 символом
                safe_name = sheet_name[:31]
                df.to_excel(writer, sheet_name=safe_name, index=False)
        
        return output.getvalue()
    
    @staticmethod
    def to_pdf(data: Dict, filename: str = "report.pdf") -> bytes:
        """Экспорт в PDF"""
        buffer = python_io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        styles = getSampleStyleSheet()
        story = []
        
        # Заголовок
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#667eea'),
            alignment=1,  # center
            spaceAfter=30
        )
        
        title = Paragraph(f"Startup Engine Report", title_style)
        story.append(title)
        
        # Дата
        date_style = ParagraphStyle(
            'DateStyle',
            parent=styles['Normal'],
            fontSize=10,
            textColor=colors.gray,
            alignment=1,
            spaceAfter=20
        )
        date = Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", date_style)
        story.append(date)
        story.append(Spacer(1, 20))
        
        # Компания
        if 'company' in data:
            company = data['company']
            company_text = f"""
            <b>Company:</b> {company.get('name', 'N/A')}<br/>
            <b>Stage:</b> {company.get('stage', 'N/A')}<br/>
            <b>Description:</b> {company.get('description', 'N/A')}
            """
            story.append(Paragraph(company_text, styles['Normal']))
            story.append(Spacer(1, 20))
        
        # Метрики
        if 'metrics' in data:
            metrics = data['metrics']
            metrics_data = [[k.upper(), str(v)] for k, v in metrics.items()]
            metrics_table = Table([['Metric', 'Value']] + metrics_data)
            metrics_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            story.append(metrics_table)
        
        doc.build(story)
        pdf_bytes = buffer.getvalue()
        buffer.close()
        return pdf_bytes
    
    @staticmethod
    def create_investor_report(company_data: Dict, history: List[Dict], 
                               plans: List[Dict], stage: str) -> Dict:
        """Создание детального отчета для инвесторов с учетом стадии"""
        
        # Расчет ключевых метрик
        mrr = company_data.get('mrr', 0)
        customers = company_data.get('customers', 0)
        cac = company_data.get('cac', 1)
        ltv = company_data.get('ltv', 0)
        churn = company_data.get('churn', 0)
        cash = company_data.get('cash_balance', 0)
        burn = company_data.get('monthly_burn', 1)
        
        # Производные метрики
        arr = mrr * 12
        ltv_cac_ratio = ltv / cac if cac > 0 else 0
        payback_period = cac / (mrr / customers) if customers > 0 and mrr > 0 else 0
        runway = cash / burn if burn > 0 else 999
        
        # Расчет роста из истории
        growth_rate = 0
        if len(history) >= 2:
            first_mrr = history[0].get('mrr', 0)
            last_mrr = history[-1].get('mrr', 0)
            if first_mrr > 0:
                months = len(history)
                growth_rate = ((last_mrr / first_mrr) ** (1/months) - 1) * 100
        
        # Получаем информацию о стадии
        stage_info = StartupStage.get_metrics_for_stage(stage)
        next_stage = StartupStage.get_next_stage(stage)
        
        # Активный план
        active_plan = next((p for p in plans if p.get('status') == 'active'), None)
        
        return {
            'company_summary': {
                'name': company_data.get('name', ''),
                'stage': stage,
                'stage_description': StartupStage.get_stage_description(stage),
                'next_stage': next_stage,
                'focus_areas': stage_info.get('focus', []),
                'team_size': company_data.get('team_size', 1),
                'founded': company_data.get('created_at', ''),
            },
            'key_metrics': {
                'mrr': mrr,
                'arr': arr,
                'customers': customers,
                'cac': cac,
                'ltv': ltv,
                'churn': churn,
                'runway': runway,
                'burn_rate': burn,
                'cash_balance': cash,
                'gross_margin': company_data.get('gross_margin', 0),
            },
            'derived_metrics': {
                'ltv_cac_ratio': ltv_cac_ratio,
                'payback_period': payback_period,
                'magic_number': company_data.get('magic_number', 0),
                'net_dollar_retention': company_data.get('net_dollar_retention', 0),
                'monthly_growth_rate': f"{growth_rate:.1f}%",
            },
            'growth_analysis': {
                'historical_mrr': [h.get('mrr', 0) for h in history[-12:]] if history else [],
                'historical_customers': [h.get('customers', 0) for h in history[-12:]] if history else [],
                'projection_12_months': ExportGenerator._generate_projection(mrr, growth_rate/100),
            },
            'current_plan': active_plan,
            'investment_metrics': {
                'recommended_investment': ExportGenerator._calculate_recommended_investment(stage, mrr),
                'valuation_range': ExportGenerator._calculate_valuation_range(stage, mrr, growth_rate),
                'use_of_funds': ExportGenerator._get_use_of_funds(stage),
            },
            'competitive_analysis': {
                'advantages': ExportGenerator._get_competitive_advantages(company_data),
                'risks': ExportGenerator._get_risk_analysis(company_data, stage),
                'market_position': company_data.get('market_position', 'Growing'),
            },
            'generated_at': datetime.now().isoformat(),
        }
    
    @staticmethod
    def create_weekly_digest(company_data: Dict, metrics_history: List[Dict], 
                             tasks: List[Dict], plans: List[Dict]) -> str:
        """Создание еженедельного дайджеста"""
        week_number = datetime.now().isocalendar()[1]
        stage = company_data.get('stage', 'pre_seed')
        
        digest = []
        digest.append("=" * 70)
        digest.append(f"📊 ЕЖЕНЕДЕЛЬНЫЙ ДАЙДЖЕСТ #{week_number}")
        digest.append(f"📅 {datetime.now().strftime('%d %B %Y')}")
        digest.append(f"🏢 {company_data.get('name', 'Компания')} | Стадия: {stage.upper()}")
        digest.append("=" * 70)
        digest.append("")
        
        # Текущие метрики
        digest.append("📊 ТЕКУЩИЕ МЕТРИКИ:")
        metrics = [
            ("MRR", f"${company_data.get('mrr', 0):,.0f}"),
            ("Клиенты", f"{company_data.get('customers', 0):,d}"),
            ("CAC", f"${company_data.get('cac', 0):,.0f}"),
            ("LTV", f"${company_data.get('ltv', 0):,.0f}"),
            ("Churn", f"{company_data.get('churn', 0)*100:.1f}%"),
            ("Runway", f"{company_data.get('runway', 0):.1f} мес"),
        ]
        
        for i in range(0, len(metrics), 2):
            left = f"   {metrics[i][0]}: {metrics[i][1]:>12}"
            if i + 1 < len(metrics):
                right = f"   {metrics[i+1][0]}: {metrics[i+1][1]:>12}"
                digest.append(left + right)
            else:
                digest.append(left)
        digest.append("")
        
        # Изменения за неделю
        if len(metrics_history) >= 2:
            prev = metrics_history[-2]
            curr = metrics_history[-1]
            
            digest.append("📈 ИЗМЕНЕНИЯ ЗА НЕДЕЛЮ:")
            mrr_change = curr.get('mrr', 0) - prev.get('mrr', 0)
            mrr_pct = (mrr_change / prev.get('mrr', 1)) * 100
            arrow = "▲" if mrr_change > 0 else "▼" if mrr_change < 0 else "→"
            digest.append(f"   {arrow} MRR: {mrr_change:+,.0f} ({mrr_pct:+.1f}%)")
            
            cust_change = curr.get('customers', 0) - prev.get('customers', 0)
            if cust_change != 0:
                digest.append(f"   {arrow} Клиенты: {cust_change:+,d}")
            digest.append("")
        
        # Прогресс по плану
        active_plan = next((p for p in plans if p.get('status') == 'active'), None)
        if active_plan:
            digest.append("🎯 ПРОГРЕСС ПО ПЛАНУ:")
            targets = active_plan.get('targets', {})
            for metric, target in targets.items():
                if target > 0:
                    current = company_data.get(metric, 0)
                    progress = (current / target) * 100
                    bar = ExportGenerator._progress_bar(progress)
                    digest.append(f"   {metric.upper()}: {bar} {progress:.1f}%")
            digest.append("")
        
        # Активные задачи
        active_tasks = [t for t in tasks if t.get('status') in ['pending', 'in_progress']]
        if active_tasks:
            digest.append("📋 АКТИВНЫЕ ЗАДАЧИ:")
            for task in active_tasks[:5]:
                priority_color = {
                    'critical': '🔴',
                    'high': '🟡',
                    'medium': '🟢',
                    'low': '⚪'
                }.get(task.get('priority', 'medium'), '⚪')
                digest.append(f"   {priority_color} {task.get('title')}")
            if len(active_tasks) > 5:
                digest.append(f"   ... и еще {len(active_tasks) - 5} задач")
            digest.append("")
        
        # Совет недели
        digest.append("💡 СОВЕТ НЕДЕЛИ:")
        advice = ExportGenerator._get_stage_advice(stage)
        digest.append(f"   {advice}")
        digest.append("")
        
        digest.append("=" * 70)
        digest.append("Хорошей недели! 🚀")
        digest.append("=" * 70)
        
        return "\n".join(digest)
    
    @staticmethod
    def create_comparison_report(companies_data: List[Dict]) -> Dict:
        """Создание отчета сравнения нескольких компаний"""
        comparison = {
            'generated_at': datetime.now().isoformat(),
            'companies': [],
            'summary': {}
        }
        
        all_metrics = []
        for company in companies_data:
            metrics = {
                'name': company.get('name', ''),
                'stage': company.get('stage', ''),
                'mrr': company.get('mrr', 0),
                'customers': company.get('customers', 0),
                'cac': company.get('cac', 0),
                'ltv': company.get('ltv', 0),
                'churn': company.get('churn', 0),
                'runway': company.get('runway', 0),
                'growth_rate': company.get('mrr_growth', 0),
            }
            comparison['companies'].append(metrics)
            all_metrics.append(metrics)
        
        # Статистика по всем компаниям
        if all_metrics:
            comparison['summary'] = {
                'total_companies': len(all_metrics),
                'avg_mrr': sum(m['mrr'] for m in all_metrics) / len(all_metrics),
                'total_customers': sum(m['customers'] for m in all_metrics),
                'avg_churn': sum(m['churn'] for m in all_metrics) / len(all_metrics),
                'companies_by_stage': {},
            }
            
            # Группировка по стадиям
            for m in all_metrics:
                stage = m['stage']
                if stage not in comparison['summary']['companies_by_stage']:
                    comparison['summary']['companies_by_stage'][stage] = 0
                comparison['summary']['companies_by_stage'][stage] += 1
        
        return comparison
    
    @staticmethod
    def _generate_projection(current_mrr: float, growth_rate: float, months: int = 12) -> List[float]:
        """Генерация прогноза на 12 месяцев"""
        projection = []
        mrr = current_mrr
        for i in range(months):
            mrr *= (1 + growth_rate)
            projection.append(mrr)
        return projection
    
    @staticmethod
    def _calculate_recommended_investment(stage: str, mrr: float) -> Dict:
        """Расчет рекомендуемой инвестиции"""
        multipliers = {
            "idea": 0.5,
            "pre_seed": 1.0,
            "seed": 2.0,
            "series_a": 3.0,
            "series_b": 4.0,
            "series_c": 5.0,
        }
        
        multiplier = multipliers.get(stage, 1.0)
        arr = mrr * 12
        
        return {
            'amount': arr * multiplier,
            'valuation': arr * multiplier * 5,  # примерная оценка
            'rationale': f"Рекомендуемая инвестиция: {multiplier}x ARR для стадии {stage}"
        }
    
    @staticmethod
    def _calculate_valuation_range(stage: str, mrr: float, growth_rate: float) -> Dict:
        """Расчет диапазона оценки"""
        arr = mrr * 12
        
        # Мультипликаторы в зависимости от стадии и роста
        base_multiplier = {
            "idea": 3,
            "pre_seed": 5,
            "seed": 8,
            "series_a": 10,
            "series_b": 12,
            "series_c": 15,
        }.get(stage, 5)
        
        # Корректировка на рост
        growth_multiplier = 1 + (growth_rate / 100)
        
        low = int(arr * base_multiplier * 0.8)
        high = int(arr * base_multiplier * 1.2 * growth_multiplier)
        
        return {
            'low': low,
            'high': high,
            'median': (low + high) // 2,
        }
    
    @staticmethod
    def _get_use_of_funds(stage: str) -> Dict:
        """Рекомендуемое распределение средств"""
        allocations = {
            "idea": {'product': 60, 'research': 30, 'operations': 10},
            "pre_seed": {'product': 50, 'marketing': 30, 'sales': 20},
            "seed": {'product': 40, 'marketing': 30, 'sales': 30},
            "series_a": {'product': 30, 'marketing': 40, 'sales': 30},
            "series_b": {'product': 25, 'marketing': 40, 'sales': 35},
            "series_c": {'product': 20, 'marketing': 40, 'sales': 40},
        }
        return allocations.get(stage, allocations['pre_seed'])
    
    @staticmethod
    def _get_competitive_advantages(company_data: Dict) -> List[str]:
        """Получение конкурентных преимуществ"""
        advantages = []
        
        if company_data.get('ltv_cac_ratio', 0) > 3:
            advantages.append("Сильная unit-экономика")
        if company_data.get('churn', 1) < 0.03:
            advantages.append("Низкий отток")
        if company_data.get('gross_margin', 0) > 0.7:
            advantages.append("Высокая маржинальность")
        if company_data.get('magic_number', 0) > 1:
            advantages.append("Эффективный sales & marketing")
        
        return advantages or [
            "Опытная команда",
            "Растущий рынок",
            "Технологическое преимущество"
        ]
    
    @staticmethod
    def _get_risk_analysis(company_data: Dict, stage: str) -> List[Dict]:
        """Анализ рисков"""
        risks = []
        
        runway = company_data.get('runway', 12)
        if runway < 6:
            risks.append({
                'risk': 'Короткий runway',
                'severity': 'HIGH',
                'mitigation': 'Срочный фандрайзинг'
            })
        
        churn = company_data.get('churn', 0)
        if churn > 0.05:
            risks.append({
                'risk': 'Высокий отток',
                'severity': 'HIGH',
                'mitigation': 'Улучшение продукта'
            })
        
        ltv_cac = company_data.get('ltv_cac_ratio', 0)
        if ltv_cac < 3 and ltv_cac > 0:
            risks.append({
                'risk': 'Слабая unit-экономика',
                'severity': 'MEDIUM',
                'mitigation': 'Оптимизация CAC'
            })
        
        return risks
    
    @staticmethod
    def _get_stage_advice(stage: str) -> str:
        """Совет для стадии"""
        advice = {
            "idea": "Фокус на валидации гипотез через интервью. Не пиши код, пока не проверишь спрос.",
            "pre_seed": "Ищи repeatable sales process. Один работающий канал лучше десяти неработающих.",
            "seed": "Retention - главная метрика. Если клиенты не возвращаются, нет product-market fit.",
            "series_a": "Строй систему и процессы. Твоя задача - сделать рост предсказуемым.",
            "series_b": "Думай о международной экспансии. Ищи M&A возможности.",
            "series_c": "Фокус на прибыльности и подготовке к IPO.",
        }
        return advice.get(stage, advice['pre_seed'])
    
    @staticmethod
    def _progress_bar(percent: float, width: int = 20) -> str:
        """Создание прогресс-бара"""
        filled = int(width * percent / 100)
        return "█" * filled + "░" * (width - filled)


def export_report(data: Dict, format: str = 'json') -> Any:
    """Экспорт отчета в разных форматах"""
    generator = ExportGenerator()
    
    if format == 'json':
        return generator.to_json(data)
    elif format == 'csv':
        if isinstance(data, dict) and 'history' in data:
            return generator.to_csv(data['history'])
        return generator.to_csv([data])
    elif format == 'excel':
        return generator.to_excel(data)
    elif format == 'pdf':
        return generator.to_pdf(data)
    else:
        return generator.to_json(data)