"""
Визуализация данных
С поддержкой всех стадий и множества компаний
"""

import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np
from typing import List, Dict, Optional, Tuple
from datetime import datetime, timedelta

from config.constants import StartupStage, COLORS


def create_dashboard(history: List[Dict], company_data: Optional[Dict] = None) -> go.Figure:
    """
    Создание дашборда с графиками
    
    Args:
        history: История метрик
        company_data: Данные компании (для контекста)
    
    Returns:
        Figure Plotly
    """
    if not history:
        fig = go.Figure()
        fig.add_annotation(
            text="Нет данных для отображения",
            showarrow=False,
            font=dict(size=20, color="gray")
        )
        fig.update_layout(
            template='plotly_dark',
            height=400
        )
        return fig
    
    df = pd.DataFrame(history)
    if 'date' in df.columns:
        df['date'] = pd.to_datetime(df['date'])
    
    # Создаем фигуру с двумя Y осями
    fig = go.Figure()
    
    # MRR график
    if 'mrr' in df.columns:
        fig.add_trace(go.Scatter(
            x=df['date'] if 'date' in df else df.index,
            y=df['mrr'],
            name='MRR',
            line=dict(color=COLORS['primary'], width=3),
            mode='lines+markers',
            marker=dict(size=8),
            hovertemplate='MRR: $%{y:,.0f}<br>%{x}<extra></extra>'
        ))
    
    # Клиенты (на второй оси)
    if 'customers' in df.columns:
        fig.add_trace(go.Scatter(
            x=df['date'] if 'date' in df else df.index,
            y=df['customers'],
            name='Клиенты',
            line=dict(color=COLORS['secondary'], width=2, dash='dot'),
            mode='lines+markers',
            marker=dict(size=6),
            yaxis='y2',
            hovertemplate='Клиенты: %{y:,.0f}<br>%{x}<extra></extra>'
        ))
    
    # Добавляем линию тренда
    if 'mrr' in df.columns and len(df) >= 3:
        x_numeric = np.arange(len(df))
        z = np.polyfit(x_numeric, df['mrr'], 1)
        trend = np.poly1d(z)(x_numeric)
        
        fig.add_trace(go.Scatter(
            x=df['date'] if 'date' in df else df.index,
            y=trend,
            name='Тренд MRR',
            line=dict(color='rgba(255,255,255,0.3)', width=1, dash='dash'),
            hovertemplate='Тренд: $%{y:,.0f}<extra></extra>'
        ))
    
    # Добавляем аннотации с ключевыми событиями
    if company_data:
        stage = company_data.get('stage', '')
        if stage:
            fig.add_annotation(
                x=0.02,
                y=0.98,
                xref="paper",
                yref="paper",
                text=f"Стадия: {stage}",
                showarrow=False,
                font=dict(size=12, color=COLORS['secondary']),
                bgcolor="rgba(0,0,0,0.5)",
                bordercolor=COLORS['secondary'],
                borderwidth=1,
                borderpad=4
            )
    
    # Настройка layout
    fig.update_layout(
        title=dict(
            text='Динамика роста',
            font=dict(size=24, color=COLORS['text']),
            x=0.5
        ),
        xaxis=dict(
            title='Дата',
            gridcolor='rgba(128,128,128,0.2)',
            tickformat='%b %Y'
        ),
        yaxis=dict(
            title='MRR ($)',
            gridcolor='rgba(128,128,128,0.2)',
            tickformat='$,.0f'
        ),
        yaxis2=dict(
            title='Клиенты',
            overlaying='y',
            side='right',
            gridcolor='rgba(128,128,128,0.1)',
            tickformat=',.0f'
        ),
        hovermode='x unified',
        template='plotly_dark',
        showlegend=True,
        legend=dict(
            x=0.02,
            y=0.88,
            bgcolor='rgba(0,0,0,0.5)'
        ),
        height=500,
        margin=dict(l=60, r=60, t=80, b=40)
    )
    
    return fig


def create_cohort_heatmap(cohorts: pd.DataFrame, stage: Optional[str] = None) -> go.Figure:
    """
    Создание тепловой карты когорт
    
    Args:
        cohorts: DataFrame с когортным анализом
        stage: Стадия для контекста
    
    Returns:
        Figure Plotly
    """
    if cohorts.empty:
        fig = go.Figure()
        fig.add_annotation(
            text="Нет данных для отображения",
            showarrow=False,
            font=dict(size=20, color="gray")
        )
        fig.update_layout(template='plotly_dark', height=400)
        return fig
    
    # Подготовка данных
    numeric_cols = cohorts.select_dtypes(include=[float, int]).columns
    data_matrix = cohorts[numeric_cols].values
    
    # Определяем цвета в зависимости от значений
    colorscale = [
        [0.0, '#d73027'],  # красный для низких
        [0.25, '#fc8d59'],
        [0.5, '#fee090'],
        [0.75, '#e0f3f8'],
        [1.0, '#4575b4']    # синий для высоких
    ]
    
    fig = go.Figure(data=go.Heatmap(
        z=data_matrix,
        x=[f'Месяц {i+1}' for i in range(len(numeric_cols))],
        y=cohorts['Когорта'] if 'Когорта' in cohorts.columns else cohorts.index,
        colorscale=colorscale,
        text=data_matrix.round(2),
        texttemplate='%{text}',
        textfont={"size": 10, "color": "white"},
        hovertemplate='Когорта: %{y}<br>%{x}<br>Удержание: %{z:.1%}<extra></extra>'
    ))
    
    # Добавляем заголовок с контекстом стадии
    title = 'Когортный анализ удержания'
    if stage:
        title += f' | Стадия: {stage}'
    
    fig.update_layout(
        title=dict(
            text=title,
            font=dict(size=20, color=COLORS['text']),
            x=0.5
        ),
        xaxis_title='Месяцы',
        yaxis_title='Когорта',
        template='plotly_dark',
        height=500,
        margin=dict(l=60, r=40, t=80, b=60)
    )
    
    return fig


def create_runway_gauge(runway_months: float, stage: str, max_months: float = 24) -> go.Figure:
    """
    Создание индикатора Runway с учетом стадии
    
    Args:
        runway_months: Текущий runway в месяцах
        stage: Стадия для пороговых значений
        max_months: Максимальное значение для шкалы
    
    Returns:
        Figure Plotly
    """
    # Определяем пороги в зависимости от стадии
    from config.constants import STAGE_THRESHOLDS
    thresholds = STAGE_THRESHOLDS.get(stage, STAGE_THRESHOLDS['pre_seed'])['runway']
    
    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=runway_months,
        domain={'x': [0, 1], 'y': [0, 1]},
        title={
            'text': f"Runway (месяцев)<br><span style='font-size:0.8em; color:gray'>Стадия: {stage}</span>",
            'font': {'size': 16}
        },
        delta={'reference': thresholds['warning'], 'increasing': {'color': "red"}},
        gauge={
            'axis': {
                'range': [None, max_months],
                'tickwidth': 1,
                'tickcolor': "darkgray"
            },
            'bar': {'color': COLORS['primary'] if runway_months > thresholds['good'] else COLORS['warning']},
            'bgcolor': "rgba(0,0,0,0)",
            'borderwidth': 2,
            'bordercolor': "gray",
            'steps': [
                {'range': [0, thresholds['critical']], 'color': 'rgba(255,0,0,0.3)'},
                {'range': [thresholds['critical'], thresholds['warning']], 'color': 'rgba(255,165,0,0.3)'},
                {'range': [thresholds['warning'], thresholds['good']], 'color': 'rgba(255,255,0,0.2)'},
                {'range': [thresholds['good'], max_months], 'color': 'rgba(0,255,0,0.2)'}
            ],
            'threshold': {
                'line': {'color': "red", 'width': 4},
                'thickness': 0.75,
                'value': thresholds['critical']
            }
        }
    ))
    
    fig.update_layout(
        template='plotly_dark',
        height=300,
        margin=dict(l=30, r=30, t=80, b=30)
    )
    
    return fig


def create_growth_chart(history: List[Dict], metric: str = 'mrr') -> go.Figure:
    """
    Создание графика роста с аномалиями
    
    Args:
        history: История метрик
        metric: Метрика для отображения
    
    Returns:
        Figure Plotly
    """
    if not history or metric not in history[0]:
        fig = go.Figure()
        fig.add_annotation(text=f"Нет данных для {metric}", showarrow=False)
        return fig
    
    df = pd.DataFrame(history)
    if 'date' in df.columns:
        df['date'] = pd.to_datetime(df['date'])
    
    # Вычисляем скользящее среднее
    df['ma_3'] = df[metric].rolling(window=3, min_periods=1).mean()
    
    # Находим аномалии (отклонение > 20% от MA)
    df['deviation'] = abs(df[metric] - df['ma_3']) / df['ma_3']
    anomalies = df[df['deviation'] > 0.2]
    
    fig = go.Figure()
    
    # Основной график
    fig.add_trace(go.Scatter(
        x=df['date'] if 'date' in df.columns else df.index,
        y=df[metric],
        name=metric.upper(),
        line=dict(color=COLORS['primary'], width=2),
        mode='lines+markers'
    ))
    
    # Скользящее среднее
    fig.add_trace(go.Scatter(
        x=df['date'] if 'date' in df.columns else df.index,
        y=df['ma_3'],
        name='Скользящее среднее (3 мес)',
        line=dict(color='rgba(255,255,255,0.5)', width=1, dash='dash')
    ))
    
    # Аномалии
    if not anomalies.empty:
        fig.add_trace(go.Scatter(
            x=anomalies['date'] if 'date' in anomalies.columns else anomalies.index,
            y=anomalies[metric],
            name='Аномалии',
            mode='markers',
            marker=dict(
                color=COLORS['danger'],
                size=12,
                symbol='x'
            )
        ))
    
    fig.update_layout(
        title=f'Анализ {metric.upper()} с обнаружением аномалий',
        xaxis_title='Дата',
        yaxis_title=metric.upper(),
        template='plotly_dark',
        hovermode='x unified',
        height=400,
        showlegend=True
    )
    
    return fig


def create_stage_comparison(companies_data: List[Dict]) -> go.Figure:
    """
    Создание графика сравнения компаний по стадиям
    
    Args:
        companies_data: Данные компаний
    
    Returns:
        Figure Plotly
    """
    if not companies_data:
        fig = go.Figure()
        fig.add_annotation(text="Нет данных для сравнения", showarrow=False)
        return fig
    
    # Группируем по стадиям
    stages = {}
    for company in companies_data:
        stage = company.get('stage', 'unknown')
        if stage not in stages:
            stages[stage] = []
        stages[stage].append(company)
    
    fig = go.Figure()
    
    colors = px.colors.qualitative.Set3
    
    for i, (stage, companies) in enumerate(stages.items()):
        mrr_values = [c.get('mrr', 0) for c in companies]
        
        fig.add_trace(go.Box(
            y=mrr_values,
            name=stage,
            boxmean='sd',
            marker_color=colors[i % len(colors)],
            boxpoints='all',
            jitter=0.3,
            pointpos=-1.8
        ))
    
    fig.update_layout(
        title='Сравнение компаний по стадиям',
        yaxis_title='MRR ($)',
        template='plotly_dark',
        height=500,
        showlegend=False,
        yaxis=dict(tickformat='$,.0f')
    )
    
    return fig


def create_plan_progress(plan_targets: Dict, current_metrics: Dict) -> go.Figure:
    """
    Создание графика прогресса по плану
    
    Args:
        plan_targets: Целевые значения
        current_metrics: Текущие метрики
    
    Returns:
        Figure Plotly
    """
    if not plan_targets:
        fig = go.Figure()
        fig.add_annotation(text="Нет данных о плане", showarrow=False)
        return fig
    
    metrics = []
    current_values = []
    target_values = []
    colors = []
    
    for metric, target in plan_targets.items():
        if target > 0:
            current = current_metrics.get(metric, 0)
            progress = min(current / target, 1.0)
            
            metrics.append(metric.upper())
            current_values.append(current)
            target_values.append(target)
            
            if progress >= 1.0:
                colors.append(COLORS['success'])
            elif progress >= 0.7:
                colors.append(COLORS['warning'])
            else:
                colors.append(COLORS['danger'])
    
    fig = go.Figure()
    
    # Текущие значения
    fig.add_trace(go.Bar(
        name='Текущее',
        x=metrics,
        y=current_values,
        marker_color=colors,
        text=[f"${v:,.0f}" if 'mrr' in m.lower() else f"{v:,.0f}" for m, v in zip(metrics, current_values)],
        textposition='outside'
    ))
    
    # Целевые значения (пунктиром)
    fig.add_trace(go.Scatter(
        name='Цель',
        x=metrics,
        y=target_values,
        mode='markers+lines',
        line=dict(color='white', width=2, dash='dash'),
        marker=dict(size=8, color='white'),
        text=[f"Цель: ${v:,.0f}" if 'mrr' in m.lower() else f"Цель: {v:,.0f}" for m, v in zip(metrics, target_values)],
        textposition='top center'
    ))
    
    fig.update_layout(
        title='Прогресс по плану',
        yaxis_title='Значение',
        template='plotly_dark',
        height=400,
        barmode='group',
        showlegend=True
    )
    
    return fig


def create_financial_forecast(history: List[Dict], months: int = 12) -> go.Figure:
    """
    Создание графика финансового прогноза
    
    Args:
        history: История метрик
        months: Количество месяцев для прогноза
    
    Returns:
        Figure Plotly
    """
    if not history or len(history) < 3:
        fig = go.Figure()
        fig.add_annotation(text="Недостаточно данных для прогноза", showarrow=False)
        return fig
    
    df = pd.DataFrame(history[-6:])  # Берем последние 6 месяцев
    if 'date' in df.columns:
        df['date'] = pd.to_datetime(df['date'])
    
    # Строим прогноз (простая линейная регрессия)
    if 'mrr' in df.columns:
        x = np.arange(len(df))
        y = df['mrr'].values
        
        # Линейная регрессия
        z = np.polyfit(x, y, 1)
        
        # Прогноз на будущее
        future_x = np.arange(len(df), len(df) + months)
        forecast = np.poly1d(z)(future_x)
        
        # Даты для прогноза
        last_date = df['date'].iloc[-1] if 'date' in df.columns else datetime.now()
        future_dates = [last_date + timedelta(days=30 * i) for i in range(1, months + 1)]
        
        fig = go.Figure()
        
        # Исторические данные
        fig.add_trace(go.Scatter(
            x=df['date'] if 'date' in df.columns else df.index,
            y=df['mrr'],
            name='Исторические данные',
            line=dict(color=COLORS['primary'], width=3),
            mode='lines+markers'
        ))
        
        # Прогноз
        fig.add_trace(go.Scatter(
            x=future_dates,
            y=forecast,
            name='Прогноз',
            line=dict(color=COLORS['warning'], width=2, dash='dash'),
            mode='lines+markers'
        ))
        
        # Доверительный интервал (упрощенно)
        std_err = np.std(df['mrr'].values) * 1.96
        fig.add_trace(go.Scatter(
            x=future_dates + future_dates[::-1],
            y=list(forecast + std_err) + list(forecast[::-1] - std_err),
            fill='toself',
            fillcolor='rgba(255,165,0,0.1)',
            line=dict(color='rgba(255,255,255,0)'),
            name='Доверительный интервал',
            showlegend=True
        ))
        
        fig.update_layout(
            title='Финансовый прогноз на 12 месяцев',
            xaxis_title='Дата',
            yaxis_title='MRR ($)',
            template='plotly_dark',
            height=500,
            hovermode='x unified',
            yaxis=dict(tickformat='$,.0f')
        )
        
        return fig
    
    return go.Figure()