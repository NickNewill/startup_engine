"""
Startup Engine - Главный UI слой (Streamlit)
С поддержкой авторизации, управления компаниями, планами, план-факт анализа и демо-платежами
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta
import json
import logging

from core.engine import StartupEngine
from utils.visualizer import create_dashboard, create_cohort_heatmap, create_runway_gauge
from utils.exporters import export_report
from auth.auth import check_auth, logout
from config.constants import StartupStage
from core.plan_analyzer import PlanFactAnalyzer
from core.stage_data_validator import StageDataValidator, StageMetricsCalculator

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Конфигурация страницы
st.set_page_config(
    page_title="Startup Engine",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Проверка авторизации
if not check_auth():
    st.stop()

# Инициализация движка (один раз на сессию)
if 'engine' not in st.session_state:
    st.session_state.engine = StartupEngine()
    st.session_state.current_company_id = None
    st.session_state.current_plan_id = None
    st.session_state.show_new_company = False
    st.session_state.show_delete_company = False
    st.session_state.show_new_plan = False
    st.session_state.show_edit_plan = False
    st.session_state.show_delete_plan = False
    st.session_state.nav_page = "Главный дашборд"
    st.session_state.form_data = {}
    st.session_state.last_analysis = None  # Для хранения последнего анализа
    st.session_state.ai_analyses = []  # Для хранения истории AI-анализов

engine = st.session_state.engine

# Опции для стадий
stage_options = {
    "idea": "💡 Идея - проверка гипотез, нет продукта",
    "pre_seed": "🚀 Pre-seed - первые продажи, MRR до $10k",
    "seed": "🌱 Seed - product-market fit, MRR $10k-$100k",
    "series_a": "📈 Series A - масштабирование, MRR $100k-$500k",
    "series_b": "⚡ Series B - быстрый рост, MRR $500k-$2M",
    "series_c": "🏢 Series C - зрелый бизнес, MRR $2M-$10M",
    "series_d": "💎 Series D - pre-IPO, MRR > $10M"
}

# Опции для периодичности ввода данных
period_options_display = {
    'daily': {'name': 'Ежедневно', 'date_format': 'дд.мм.гггг'},
    'weekly': {'name': 'Еженедельно', 'date_format': 'дд.мм.гггг - дд.мм.гггг'},
    'biweekly': {'name': 'Раз в две недели', 'date_format': 'дд.мм.гггг - дд.мм.гггг'},
    'monthly': {'name': 'Ежемесячно', 'date_format': 'мм.гггг'},
    'quarterly': {'name': 'Ежеквартально', 'date_format': 'квартал YYYY'}
}

# Боковая панель с информацией о пользователе и навигацией
with st.sidebar:
    st.markdown("# 🚀 Startup Engine")
    
    # Информация о пользователе
    if st.session_state.user_data:
        user = st.session_state.user_data
        st.markdown(f"""
        <div style="
            background: linear-gradient(135deg, #667eea20 0%, #764ba220 100%);
            padding: 1rem;
            border-radius: 10px;
            margin-bottom: 1rem;
            border: 1px solid #667eea40;
        ">
            <p style="margin:0; color: #667eea;">👤 {user.get('name', 'Пользователь')}</p>
            <p style="margin:0; font-size:0.8rem; color: #666;">📱 {user.get('phone', '')}</p>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Кнопка выхода
    if st.button("🚪 Выйти", key="logout_btn"):
        logout()
    
    st.markdown("---")
    
    # Управление компаниями
    st.markdown("### 🏢 Компании")
    
    # Получаем список компаний пользователя
    companies = engine.get_all_companies()
    
    if companies:
        company_names = {c['id']: c['name'] for c in companies}
        selected_company = st.selectbox(
            "Выберите компанию",
            options=list(company_names.keys()),
            format_func=lambda x: company_names[x],
            key="company_selector"
        )
        
        if selected_company != st.session_state.current_company_id:
            st.session_state.current_company_id = selected_company
            engine.load_company(selected_company)
            st.rerun()
        
        # Кнопки управления компаниями
        col1, col2 = st.columns(2)
        with col1:
            if st.button("➕ Новая", key="new_company_btn"):
                st.session_state.show_new_company = True
        with col2:
            if st.button("🗑️ Удалить", key="delete_company_btn"):
                if st.session_state.current_company_id:
                    st.session_state.show_delete_company = True
    else:
        st.info("У вас пока нет компаний")
        st.session_state.current_company_id = None
        # Кнопка создания первой компании
        if st.button("➕ Создать первую компанию", key="create_first_company_btn"):
            st.session_state.show_new_company = True

    st.markdown("---")

    # Управление планами (доступно только при выбранной компании)
    if st.session_state.current_company_id:
        st.markdown("### 📅 Планы")
        
        # Получаем планы текущей компании
        plans = engine.get_company_plans(st.session_state.current_company_id)
        
        if plans:
            plan_options = {p['id']: f"{p['name']} ({p['period']})" for p in plans}
            selected_plan = st.selectbox(
                "Выберите план",
                options=list(plan_options.keys()),
                format_func=lambda x: plan_options[x],
                key="plan_selector"
            )
            
            if selected_plan != st.session_state.current_plan_id:
                st.session_state.current_plan_id = selected_plan
            
            # Кнопки управления планами
            col1, col2, col3 = st.columns(3)
            with col1:
                if st.button("➕", key="new_plan_btn", help="Новый план"):
                    st.session_state.show_new_plan = True
            with col2:
                if st.button("✏️", key="edit_plan_btn", help="Редактировать"):
                    if st.session_state.current_plan_id:
                        st.session_state.show_edit_plan = True
            with col3:
                if st.button("🗑️", key="delete_plan_btn", help="Удалить"):
                    if st.session_state.current_plan_id:
                        st.session_state.show_delete_plan = True
        else:
            st.info("Нет планов")
            st.session_state.current_plan_id = None
            # Кнопка создания первого плана
            if st.button("➕ Создать первый план", key="create_first_plan_btn"):
                st.session_state.show_new_plan = True

    st.markdown("---")
    
    # ========== НАВИГАЦИЯ ПО РАЗДЕЛАМ ==========
    st.markdown("### 📍 Навигация")
    
    # Создаем радиокнопки для навигации
    nav_options = [
        "🏠 Главный дашборд",
        "🗺️ Планирование",
        "📝 Ввод данных",
        "📊 План-факт анализ",
        "💰 Cash Runway",
        "🔍 Диагностика",
        "🤖 AI Рекомендации",
        "💳 Платежи (демо)",
        "⚙️ Настройки"
    ]
    
    selected_nav = st.radio(
        "Перейти к разделу:",
        options=nav_options,
        index=nav_options.index(st.session_state.nav_page) if st.session_state.nav_page in nav_options else 0,
        key="nav_radio"
    )
    
    if selected_nav != st.session_state.nav_page:
        st.session_state.nav_page = selected_nav
        st.rerun()
    
    st.markdown("---")
    
    # Текущие метрики в боковой панели
    st.markdown("### 📊 Текущие метрики")

    if st.session_state.current_company_id:
        metrics = engine.get_current_metrics()
        st.metric("MRR", f"${metrics.get('mrr', 0):,.0f}")
        st.metric("CAC", f"${metrics.get('cac', 0):,.0f}")
        st.metric("Churn", f"{metrics.get('churn', 0):.1f}%")
    else:
        st.info("Выберите компанию")

# ========== МОДАЛЬНЫЕ ОКНА ==========

# Модальное окно для новой компании
if st.session_state.get('show_new_company', False):
    with st.popover("### Новая компания"):
        with st.form("new_company_form"):
            new_name = st.text_input("Название компании", key="new_company_name")
            
            st.markdown("#### Выберите стадию развития")
            selected_stage = st.selectbox(
                "Стадия",
                options=list(stage_options.keys()),
                format_func=lambda x: stage_options[x],
                key="new_company_stage"
            )
            
            st.markdown("#### Начальные метрики")
            col1, col2 = st.columns(2)
            with col1:
                new_mrr = st.number_input("Текущий MRR ($)", min_value=0.0, value=0.0, step=1000.0, key="new_company_mrr")
                new_customers = st.number_input("Количество клиентов", min_value=0, value=0, step=1, key="new_company_customers")
            with col2:
                new_cash = st.number_input("Остаток средств ($)", min_value=0.0, value=0.0, step=10000.0, key="new_company_cash")
                team_size = st.number_input("Размер команды", min_value=1, value=1, step=1, key="new_company_team_size")
            
            col1, col2 = st.columns(2)
            with col1:
                submitted = st.form_submit_button("✅ Создать")
            with col2:
                cancelled = st.form_submit_button("❌ Отмена")
            
            if submitted and new_name:
                company_id = engine.create_company(
                    name=new_name,
                    stage=selected_stage,
                    initial_mrr=float(new_mrr),
                    initial_cash=float(new_cash),
                    initial_customers=int(new_customers),
                    team_size=int(team_size)
                )
                st.session_state.current_company_id = company_id
                st.session_state.show_new_company = False
                st.rerun()
            
            if cancelled:
                st.session_state.show_new_company = False
                st.rerun()

# Модальное окно для удаления компании
if st.session_state.get('show_delete_company', False) and companies:
    with st.popover("### Удалить компанию?"):
        with st.form("delete_company_form"):
            company_name = company_names.get(st.session_state.current_company_id, '') if companies else ''
            st.warning(f"Вы уверены, что хотите удалить '{company_name}'?")
            st.caption("Все данные и планы будут безвозвратно удалены!")
            
            col1, col2 = st.columns(2)
            with col1:
                confirmed = st.form_submit_button("✅ Да, удалить")
            with col2:
                cancelled = st.form_submit_button("❌ Нет")
            
            if confirmed:
                engine.delete_company(st.session_state.current_company_id)
                st.session_state.current_company_id = None
                st.session_state.show_delete_company = False
                st.rerun()
            
            if cancelled:
                st.session_state.show_delete_company = False
                st.rerun()

# Модальное окно для нового плана
if st.session_state.get('show_new_plan', False):
    with st.popover("### Новый план"):
        with st.form("new_plan_form"):
            # Получаем текущую стадию
            company_metrics = engine.get_current_metrics()
            current_stage = company_metrics.get('stage', 'pre_seed')
            
            st.info(f"План создается для стадии: **{stage_options.get(current_stage, current_stage)}**")
            
            plan_name = st.text_input("Название плана", value="План развития", key="new_plan_name")
            plan_period = st.selectbox("Период", ["месяц", "квартал", "год"], key="new_plan_period")
            
            st.markdown("#### Цели")
            goal1 = st.text_input("Цель 1", value="", key="new_plan_goal1")
            goal2 = st.text_input("Цель 2", value="", key="new_plan_goal2")
            goal3 = st.text_input("Цель 3", value="", key="new_plan_goal3")
            
            goals = [g for g in [goal1, goal2, goal3] if g]
            
            # Получаем шаблон для текущей стадии
            analyzer = PlanFactAnalyzer(st.session_state.current_company_id)
            plan_template = analyzer.get_stage_plan_template(current_stage)
            
            st.markdown("#### Ключевые метрики (план)")
            
            targets = {}
            
            # Отображаем сырые поля
            for idx, field in enumerate(plan_template.get("raw_fields", [])):
                field_name = field["name"]
                field_label = field["label"]
                field_type = field.get("type", "float")
                field_min = field.get("min", 0)
                field_max = field.get("max", None)
                
                if field_type == "int":
                    default_value = int(field_min) if field_min > 0 else 0
                    value = st.number_input(
                        field_label,
                        min_value=int(field_min),
                        max_value=int(field_max) if field_max is not None else None,
                        value=default_value,
                        step=1,
                        key=f"new_plan_{field_name.replace('.', '_')}_{idx}"
                    )
                    targets[field_name] = float(value)
                else:  # float
                    default_value = float(field_min) if field_min > 0 else 0.0
                    value = st.number_input(
                        field_label,
                        min_value=float(field_min),
                        max_value=float(field_max) if field_max is not None else None,
                        value=default_value,
                        step=0.1 if "процент" in field_label.lower() or "%" in field_label else 10.0,
                        key=f"new_plan_{field_name.replace('.', '_')}_{idx}"
                    )
                    targets[field_name] = float(value)
            
            # Отображаем поля для каналов (для pre-seed)
            channel_fields = plan_template.get("channel_fields")
            if channel_fields:
                st.markdown("#### 📱 Каналы привлечения")
                num_channels = st.number_input(
                    "Количество каналов",
                    min_value=1,
                    max_value=10,
                    value=1,
                    step=1,
                    key="new_plan_num_channels"
                )
                
                channels = []
                for i in range(num_channels):
                    with st.expander(f"Канал {i+1}"):
                        channel_data = {}
                        for cf_idx, cf in enumerate(channel_fields["fields"]):
                            cf_name = cf["name"]
                            cf_label = cf["label"]
                            cf_type = cf.get("type", "text")
                            
                            if cf_type == "int":
                                val = st.number_input(
                                    cf_label,
                                    min_value=0,
                                    value=0,
                                    step=1,
                                    key=f"new_plan_channel_{i}_{cf_name}_{cf_idx}"
                                )
                                channel_data[cf_name] = val
                            elif cf_type == "float":
                                val = st.number_input(
                                    cf_label,
                                    min_value=0.0,
                                    value=0.0,
                                    step=10.0,
                                    key=f"new_plan_channel_{i}_{cf_name}_{cf_idx}"
                                )
                                channel_data[cf_name] = val
                            else:
                                val = st.text_input(cf_label, key=f"new_plan_channel_{i}_{cf_name}_{cf_idx}")
                                channel_data[cf_name] = val
                        
                        if channel_data.get("name"):
                            channels.append(channel_data)
                
                if channels:
                    targets["marketing_fact.channels"] = channels
            
            col1, col2 = st.columns(2)
            with col1:
                submitted = st.form_submit_button("✅ Создать")
            with col2:
                cancelled = st.form_submit_button("❌ Отмена")
            
            if submitted:
                plan_id = engine.create_plan(
                    company_id=st.session_state.current_company_id,
                    name=plan_name,
                    period=plan_period,
                    goals=goals,
                    targets=targets
                )
                st.session_state.current_plan_id = plan_id
                st.session_state.show_new_plan = False
                st.rerun()
            
            if cancelled:
                st.session_state.show_new_plan = False
                st.rerun()

# Модальное окно для редактирования плана
if st.session_state.get('show_edit_plan', False) and st.session_state.current_plan_id:
    plan = engine.get_plan(st.session_state.current_plan_id)
    if plan:
        with st.popover("### Редактировать план"):
            with st.form("edit_plan_form"):
                plan_name = st.text_input("Название плана", value=plan.get('name', ''), key="edit_plan_name")
                plan_period = st.selectbox("Период", ["месяц", "квартал", "год"], 
                                          index=["месяц", "квартал", "год"].index(plan.get('period', 'месяц')),
                                          key="edit_plan_period")
                
                st.markdown("#### Цели")
                goals = plan.get('goals', ['', '', ''])
                goal1 = st.text_input("Цель 1", value=goals[0] if len(goals) > 0 else '', key="edit_plan_goal1")
                goal2 = st.text_input("Цель 2", value=goals[1] if len(goals) > 1 else '', key="edit_plan_goal2")
                goal3 = st.text_input("Цель 3", value=goals[2] if len(goals) > 2 else '', key="edit_plan_goal3")
                
                st.markdown("#### Ключевые метрики")
                targets = plan.get('targets', {})
                
                plan_stage = plan.get('stage', 'pre_seed')
                analyzer = PlanFactAnalyzer(st.session_state.current_company_id)
                plan_template = analyzer.get_stage_plan_template(plan_stage)
                
                new_targets = {}
                
                for idx, field in enumerate(plan_template.get("raw_fields", [])):
                    field_name = field["name"]
                    field_label = field["label"]
                    field_type = field.get("type", "float")
                    field_min = field.get("min", 0)
                    field_max = field.get("max", None)
                    
                    current_value = targets.get(field_name, field_min if field_min > 0 else 0.0)
                    
                    if field_type == "int":
                        value = st.number_input(
                            field_label,
                            min_value=int(field_min),
                            max_value=int(field_max) if field_max is not None else None,
                            value=int(current_value),
                            step=1,
                            key=f"edit_plan_{field_name.replace('.', '_')}_{idx}"
                        )
                        new_targets[field_name] = float(value)
                    else:
                        value = st.number_input(
                            field_label,
                            min_value=float(field_min),
                            max_value=float(field_max) if field_max is not None else None,
                            value=float(current_value),
                            step=0.1 if "процент" in field_label.lower() or "%" in field_label else 10.0,
                            key=f"edit_plan_{field_name.replace('.', '_')}_{idx}"
                        )
                        new_targets[field_name] = float(value)
                
                channel_fields = plan_template.get("channel_fields")
                if channel_fields and "marketing_fact.channels" in targets:
                    st.markdown("#### 📱 Каналы привлечения")
                    existing_channels = targets.get("marketing_fact.channels", [])
                    
                    channels = []
                    for i, channel in enumerate(existing_channels):
                        with st.expander(f"Канал {i+1}"):
                            channel_data = {}
                            for cf_idx, cf in enumerate(channel_fields["fields"]):
                                cf_name = cf["name"]
                                cf_label = cf["label"]
                                cf_type = cf.get("type", "text")
                                
                                current_channel_value = channel.get(cf_name, 0 if cf_type in ["int", "float"] else "")
                                
                                if cf_type == "int":
                                    val = st.number_input(
                                        cf_label,
                                        min_value=0,
                                        value=int(current_channel_value),
                                        step=1,
                                        key=f"edit_plan_channel_{i}_{cf_name}_{cf_idx}"
                                    )
                                    channel_data[cf_name] = val
                                elif cf_type == "float":
                                    val = st.number_input(
                                        cf_label,
                                        min_value=0.0,
                                        value=float(current_channel_value),
                                        step=10.0,
                                        key=f"edit_plan_channel_{i}_{cf_name}_{cf_idx}"
                                    )
                                    channel_data[cf_name] = val
                                else:
                                    val = st.text_input(cf_label, value=str(current_channel_value), key=f"edit_plan_channel_{i}_{cf_name}_{cf_idx}")
                                    channel_data[cf_name] = val
                            
                            if channel_data.get("name"):
                                channels.append(channel_data)
                    
                    if channels:
                        new_targets["marketing_fact.channels"] = channels
                
                col1, col2 = st.columns(2)
                with col1:
                    submitted = st.form_submit_button("✅ Сохранить")
                with col2:
                    cancelled = st.form_submit_button("❌ Отмена")
                
                if submitted:
                    engine.update_plan(
                        plan_id=st.session_state.current_plan_id,
                        name=plan_name,
                        period=plan_period,
                        goals=[g for g in [goal1, goal2, goal3] if g],
                        targets=new_targets
                    )
                    st.session_state.show_edit_plan = False
                    st.rerun()
                
                if cancelled:
                    st.session_state.show_edit_plan = False
                    st.rerun()

# Модальное окно для удаления плана
if st.session_state.get('show_delete_plan', False):
    plan = engine.get_plan(st.session_state.current_plan_id) if st.session_state.current_plan_id else None
    with st.popover("### Удалить план?"):
        with st.form("delete_plan_form"):
            st.warning(f"Вы уверены, что хотите удалить план '{plan.get('name') if plan else ''}'?")
            
            col1, col2 = st.columns(2)
            with col1:
                confirmed = st.form_submit_button("✅ Да, удалить")
            with col2:
                cancelled = st.form_submit_button("❌ Нет")
            
            if confirmed:
                engine.delete_plan(st.session_state.current_plan_id)
                st.session_state.current_plan_id = None
                st.session_state.show_delete_plan = False
                st.rerun()
            
            if cancelled:
                st.session_state.show_delete_plan = False
                st.rerun()

# Основной контент
if not st.session_state.current_company_id:
    # Если нет выбранной компании, показываем приветствие
    st.title("👋 Добро пожаловать в Startup Engine!")
    st.markdown(f"""
    ### Здравствуйте, {st.session_state.user_data.get('name', '')}!
    
    ### Начните с создания компании
    
    1. Нажмите **➕ Новая** в боковой панели
    2. Введите название компании и начальные метрики
    3. Создайте план развития
    4. Начните отслеживать прогресс!
    
    Или загрузите демо-данные для знакомства с системой.
    """)
    
    # Кнопка вне формы
    if st.button("🚀 Загрузить демо-данные", key="load_demo_btn"):
        engine.load_demo_data()
        companies = engine.get_all_companies()
        if companies:
            st.session_state.current_company_id = companies[0]['id']
            st.rerun()

else:
    # Отображаем выбранный раздел на основе навигации в боковой панели
    if st.session_state.nav_page == "🏠 Главный дашборд":
        st.title("🏠 Главная приборная панель")
        
        metrics = engine.get_current_metrics()
        stage = metrics.get('stage', 'pre_seed')
        stage_desc = metrics.get('stage_description', '')
        
        st.info(f"**Стадия:** {stage_options.get(stage, stage)}  \n{stage_desc}")
        
        stage_metrics = engine.get_stage_metrics(stage)
        with st.expander("🎯 Фокус на этой стадии"):
            col1, col2 = st.columns(2)
            with col1:
                st.markdown("**Ключевые вопросы:**")
                for q in stage_metrics.get('key_questions', []):
                    st.markdown(f"• {q}")
            with col2:
                st.markdown("**Фокус метрики:**")
                for f in stage_metrics.get('focus', []):
                    st.markdown(f"• {f}")
        
        if st.session_state.current_plan_id:
            plan = engine.get_plan(st.session_state.current_plan_id)
            if plan:
                with st.expander(f"📅 Текущий план: {plan['name']}", expanded=True):
                    col1, col2 = st.columns(2)
                    with col1:
                        st.markdown("**Цели:**")
                        for goal in plan.get('goals', []):
                            st.markdown(f"• {goal}")
                    with col2:
                        st.markdown("**Целевые метрики:**")
                        targets = plan.get('targets', {})
                        
                        for key, value in list(targets.items())[:5]:
                            if not isinstance(value, list) and value > 0:
                                st.markdown(f"• {key.split('.')[-1].replace('_', ' ').title()}: {value:,.0f}")
        
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Обороты (MRR)", f"${metrics.get('mrr', 0):,.0f}", 
                     f"{metrics.get('mrr_growth', 0):+.1f}%")
        with col2:
            st.metric("Давление (CAC)", f"${metrics.get('cac', 0):,.0f}",
                     f"{metrics.get('cac_change', 0):+.1f}%")
        with col3:
            st.metric("Ресурс (Churn)", f"{metrics.get('churn', 0):.1f}%",
                     f"{metrics.get('churn_change', 0):+.1f}%")
        with col4:
            runway = engine.calculate_runway()
            st.metric("Runway", f"{runway.get('months', 0):.1f} мес",
                     f"{runway.get('burn_rate', 0):,.0f}/мес")
        
        st.markdown("---")
        
        st.subheader("📈 Динамика роста")
        history = engine.get_metrics_history()
        if history:
            fig = create_dashboard(history, metrics)
            st.plotly_chart(fig)  # Убрали use_container_width
        else:
            st.info("Нет данных для отображения")
        
        if len(history) >= 3:
            col1, col2 = st.columns(2)
            with col1:
                st.subheader("📊 Runway индикатор")
                runway_fig = create_runway_gauge(
                    runway_months=runway.get('months', 0),
                    stage=stage
                )
                st.plotly_chart(runway_fig)  # Убрали use_container_width
        
        st.subheader("🤖 AI-рекомендации")
        recommendations = engine.get_recommendations(limit=3)
        for rec in recommendations:
            with st.expander(f"💡 {rec['title']}"):
                st.write(rec['description'])
                # Кнопка вне формы
                if st.button(f"✅ Взять в работу", key=f"btn_{rec['id']}"):
                    engine.create_task_from_recommendation(rec['id'])
                    st.success("Задача создана!")

    elif st.session_state.nav_page == "🗺️ Планирование":
        st.title("🗺️ Планирование и Roadmap")
        
        company_metrics = engine.get_current_metrics()
        current_stage = company_metrics.get('stage', 'pre_seed')
        
        st.info(f"**Текущая стадия:** {stage_options.get(current_stage, current_stage)}")
        
        tab1, tab2 = st.tabs(["📊 Текущий план", "📅 Все планы"])
        
        with tab1:
            if st.session_state.current_plan_id:
                plan = engine.get_plan(st.session_state.current_plan_id)
                if plan:
                    col1, col2 = st.columns(2)
                    with col1:
                        st.subheader("📋 Детали плана")
                        st.markdown(f"**Название:** {plan['name']}")
                        st.markdown(f"**Период:** {plan['period']}")
                        st.markdown(f"**Создан:** {plan.get('created_at', 'N/A')}")
                        st.markdown(f"**Стадия плана:** {plan.get('stage', current_stage)}")
                        
                        st.subheader("🎯 Цели")
                        for goal in plan.get('goals', []):
                            st.markdown(f"• {goal}")
                    
                    with col2:
                        st.subheader("📊 Прогресс по плану")
                        targets = plan.get('targets', {})
                        
                        # Получаем последние фактические данные
                        history = engine.get_metrics_history()
                        if history:
                            last_entry = history[-1]
                            raw_data = last_entry.get('raw_data', {})
                            
                            analyzer = PlanFactAnalyzer(st.session_state.current_company_id)
                            
                            progress_found = False
                            for target_key, target_value in targets.items():
                                if target_value > 0 and not isinstance(target_value, list):
                                    if hasattr(analyzer, '_extract_metric_value'):
                                        actual_value = analyzer._extract_metric_value(raw_data, target_key)
                                    else:
                                        actual_value = None
                                        if target_key in raw_data:
                                            val = raw_data.get(target_key)
                                            if isinstance(val, (int, float)):
                                                actual_value = float(val)
                                        
                                        if actual_value is None:
                                            parts = target_key.split('.')
                                            current = raw_data
                                            valid = True
                                            for part in parts:
                                                if isinstance(current, dict) and part in current:
                                                    current = current[part]
                                                else:
                                                    valid = False
                                                    break
                                            if valid and isinstance(current, (int, float)):
                                                actual_value = float(current)
                                    
                                    if actual_value is not None and isinstance(actual_value, (int, float)):
                                        progress_found = True
                                        progress = (actual_value / target_value) * 100
                                        
                                        unit = ""
                                        if any(metric in target_key.lower() for metric in ['mrr', 'cac', 'ltv', 'revenue']):
                                            unit = "$"
                                        elif any(metric in target_key.lower() for metric in ['churn', 'margin', 'rate']):
                                            unit = "%"
                                        elif any(metric in target_key.lower() for metric in ['ratio']):
                                            unit = "x"
                                        
                                        st.progress(
                                            min(progress/100, 1.0),
                                            text=f"{target_key.split('.')[-1].replace('_', ' ').title()}: {actual_value:.0f}{unit} / {target_value:.0f}{unit} ({progress:.1f}%)"
                                        )
                            
                            if not progress_found:
                                st.info("Нет фактических данных для сравнения. Введите данные в разделе 'Ввод данных'.")
                        else:
                            st.info("Нет исторических данных. Введите данные в разделе 'Ввод данных'.")
            else:
                st.info("Нет выбранного плана. Создайте новый план в боковой панели.")
        
        with tab2:
            plans = engine.get_company_plans(st.session_state.current_company_id)
            if plans:
                for plan in plans:
                    with st.expander(f"📅 {plan['name']} ({plan['period']})"):
                        st.markdown(f"**Стадия:** {plan.get('stage', 'pre_seed')}")
                        st.markdown(f"**Цели:**")
                        for goal in plan.get('goals', []):
                            st.markdown(f"• {goal}")
                        st.markdown(f"**Создан:** {plan.get('created_at', 'N/A')}")
                        if plan.get('status') == 'active':
                            st.success("✅ Активный план")
                        
                        targets = plan.get('targets', {})
                        if targets:
                            st.markdown("**Ключевые метрики плана:**")
                            for key, value in list(targets.items())[:5]:
                                if not isinstance(value, list) and value > 0:
                                    st.markdown(f"• {key.split('.')[-1].replace('_', ' ').title()}: {value:,.0f}")
            else:
                st.info("Нет созданных планов")

    elif st.session_state.nav_page == "📝 Ввод данных":
        st.title("📝 Ввод фактических данных")
        
        if not st.session_state.current_company_id:
            st.warning("Сначала выберите компанию")
        else:
            analyzer = PlanFactAnalyzer(st.session_state.current_company_id)
            company_metrics = engine.get_current_metrics()
            stage = company_metrics.get('stage', 'pre_seed')
            
            st.info(f"**Текущая стадия:** {stage_options.get(stage, stage)}")
            
            # ========== ИСТОРИЯ ПРЕДЫДУЩИХ ВВОДОВ ==========
            with st.expander("📜 История предыдущих вводов", expanded=False):
                history = engine.get_metrics_history()
                if history and len(history) > 0:
                    # Показываем последние 10 записей
                    for i, entry in enumerate(reversed(history[-10:])):
                        entry_date = datetime.fromisoformat(entry['date']).strftime('%d.%m.%Y')
                        period = entry.get('period', 'месяц')
                        
                        with st.container():
                            st.markdown(f"**📅 {entry_date} ({period})**")
                            
                            # Показываем ключевые метрики из этой записи
                            cols = st.columns(4)
                            metrics_to_show = ['mrr', 'customers', 'cac', 'churn']
                            
                            col_idx = 0
                            for metric in metrics_to_show:
                                if metric in entry:
                                    with cols[col_idx % 4]:
                                        if metric == 'churn':
                                            st.metric(metric.upper(), f"{entry[metric]*100:.1f}%")
                                        elif metric in ['mrr', 'cac']:
                                            st.metric(metric.upper(), f"${entry[metric]:,.0f}")
                                        else:
                                            st.metric(metric.upper(), f"{entry[metric]:,.0f}")
                                    col_idx += 1
                            
                            if entry.get('notes'):
                                st.caption(f"📝 {entry['notes']}")
                            
                            if i < len(history[-10:]) - 1:
                                st.markdown("---")
                else:
                    st.info("Нет истории ввода данных")
            
            st.markdown("---")
            
            st.subheader("📅 Периодичность и период ввода")
            
            col1, col2 = st.columns(2)
            with col1:
                period_options_list = list(period_options_display.keys())
                selected_period = st.selectbox(
                    "Периодичность ввода",
                    options=period_options_list,
                    format_func=lambda x: period_options_display[x]['name'],
                    key="data_entry_period"
                )
            
            with col2:
                history = engine.get_metrics_history()
                if history:
                    last_entry = history[-1]
                    last_date = datetime.fromisoformat(last_entry['date'])
                    days_since = (datetime.now() - last_date).days
                    st.metric("Последний ввод", last_date.strftime('%d.%m.%Y'), f"{days_since} дней назад")
            
            st.markdown("#### Выберите период отчета")
            
            today = datetime.now()
            start_date = today
            end_date = today
            period_display = ""
            
            if selected_period in ['daily']:
                report_date = st.date_input("Дата отчета", value=today, key="data_entry_date_daily")
                period_display = report_date.strftime('%d.%m.%Y')
                start_date = report_date
                end_date = report_date
                
            elif selected_period in ['weekly', 'biweekly']:
                col1, col2 = st.columns(2)
                with col1:
                    start_date = st.date_input(
                        "Начало периода",
                        value=today - timedelta(days=7 if selected_period == 'weekly' else 14),
                        key="data_entry_start_date"
                    )
                with col2:
                    end_date = st.date_input("Конец периода", value=today, key="data_entry_end_date")
                period_display = f"{start_date.strftime('%d.%m.%Y')} - {end_date.strftime('%d.%m.%Y')}"
                
            elif selected_period in ['monthly']:
                col1, col2 = st.columns(2)
                with col1:
                    month = st.selectbox("Месяц", range(1, 13), format_func=lambda x: datetime(2000, x, 1).strftime('%B'), key="data_entry_month")
                with col2:
                    year = st.number_input("Год", min_value=2000, max_value=2100, value=today.year, step=1, key="data_entry_year")
                period_display = f"{month:02d}.{year}"
                start_date = datetime(year, month, 1)
                if month == 12:
                    end_date = datetime(year + 1, 1, 1) - timedelta(days=1)
                else:
                    end_date = datetime(year, month + 1, 1) - timedelta(days=1)
                    
            elif selected_period in ['quarterly']:
                col1, col2 = st.columns(2)
                with col1:
                    quarter = st.selectbox("Квартал", [1, 2, 3, 4], format_func=lambda x: f"Q{x}", key="data_entry_quarter")
                with col2:
                    year = st.number_input("Год", min_value=2000, max_value=2100, value=today.year, step=1, key="data_entry_quarter_year")
                period_display = f"Q{quarter} {year}"
                start_month = (quarter - 1) * 3 + 1
                start_date = datetime(year, start_month, 1)
                if quarter == 4:
                    end_date = datetime(year + 1, 1, 1) - timedelta(days=1)
                else:
                    end_date = datetime(year, start_month + 3, 1) - timedelta(days=1)
            
            st.info(f"**Выбранный период:** {period_display}")
            
            st.markdown("---")
            
            # Динамическое построение формы в зависимости от стадии
            with st.form("stage_data_form"):
                st.subheader(f"📋 Данные для стадии {stage}")
                
                collected_data = {}
                
                # IDEA стадия
                if stage == "idea":
                    st.markdown("#### 🏗️ Продукт")
                    col1, col2 = st.columns(2)
                    with col1:
                        product_name = st.text_input("Название продукта", key="idea_product_name")
                        price = st.number_input(
                            "Плановая цена ($)", 
                            min_value=0.0, 
                            value=0.0, 
                            step=10.0,
                            key="idea_price"
                        )
                        payment_type = st.selectbox(
                            "Тип оплаты", 
                            ["one_time", "subscription_month", "subscription_year"], 
                            key="idea_payment_type"
                        )
                    with col2:
                        cost_price = st.number_input(
                            "Себестоимость ($)", 
                            min_value=0.0, 
                            value=0.0, 
                            step=1.0,
                            key="idea_cost_price"
                        )
                    
                    st.markdown("#### 📊 Гипотезы рынка")
                    col1, col2 = st.columns(2)
                    with col1:
                        customer_lifetime = st.number_input(
                            "Жизненный цикл клиента (мес)", 
                            min_value=1.0, 
                            value=12.0,
                            step=1.0,
                            key="idea_customer_lifetime"
                        )
                        purchase_freq = st.number_input(
                            "Частота покупок в год", 
                            min_value=0.1, 
                            value=1.0, 
                            step=0.1,
                            key="idea_purchase_freq"
                        )
                    with col2:
                        expected_cr = st.number_input(
                            "Ожидаемая конверсия (%)", 
                            min_value=0.0, 
                            max_value=100.0, 
                            value=2.5, 
                            step=0.1,
                            key="idea_expected_cr"
                        )
                    
                    st.markdown("#### 💰 Маркетинговый бюджет")
                    planned_cac = st.number_input(
                        "Плановый CAC ($)", 
                        min_value=0.0, 
                        value=500.0, 
                        step=10.0,
                        key="idea_planned_cac"
                    )
                    
                    collected_data = {
                        "product": {
                            "name": product_name,
                            "price": price,
                            "payment_type": payment_type,
                            "cost_price": cost_price
                        },
                        "market_hypothesis": {
                            "customer_lifetime_months": customer_lifetime,
                            "purchase_frequency_per_year": purchase_freq,
                            "expected_conversion_rate": expected_cr
                        },
                        "marketing_budget": {
                            "planned_cac": planned_cac
                        }
                    }
                
                # PRE-SEED стадия
                elif stage == "pre_seed":
                    st.markdown("#### 💰 Факт продаж")
                    col1, col2 = st.columns(2)
                    with col1:
                        total_customers = st.number_input(
                            "Всего клиентов", 
                            min_value=0, 
                            value=0, 
                            step=1,
                            key="preseed_total_customers"
                        )
                        total_revenue = st.number_input(
                            "Общая выручка ($)", 
                            min_value=0.0, 
                            value=0.0, 
                            step=100.0,
                            key="preseed_total_revenue"
                        )
                    with col2:
                        avg_check = st.number_input(
                            "Средний чек ($)", 
                            min_value=0.0, 
                            value=0.0, 
                            step=10.0,
                            key="preseed_avg_check"
                        )
                        cost_price_fact = st.number_input(
                            "Фактическая себестоимость ($)", 
                            min_value=0.0, 
                            value=0.0, 
                            step=1.0,
                            key="preseed_cost_price_fact"
                        )
                    
                    st.markdown("#### 📈 Лиды")
                    total_leads = st.number_input(
                        "Всего лидов/заявок", 
                        min_value=0, 
                        value=0, 
                        step=1,
                        key="preseed_total_leads"
                    )
                    
                    st.markdown("#### 📊 Маркетинг")
                    total_ad_spent = st.number_input(
                        "Всего потрачено на рекламу ($)", 
                        min_value=0.0, 
                        value=0.0, 
                        step=100.0,
                        key="preseed_total_ad_spent"
                    )
                    
                    st.markdown("#### 📱 Каналы привлечения")
                    channels = []
                    num_channels = st.number_input(
                        "Количество каналов", 
                        min_value=1, 
                        max_value=10, 
                        value=1, 
                        step=1,
                        key="preseed_num_channels"
                    )
                    
                    for i in range(num_channels):
                        with st.expander(f"Канал {i+1}"):
                            col1, col2, col3 = st.columns(3)
                            with col1:
                                channel_name = st.text_input(f"Название канала", key=f"preseed_channel_name_{i}")
                            with col2:
                                channel_customers = st.number_input(f"Клиентов", min_value=0, value=0, step=1, key=f"preseed_channel_customers_{i}")
                            with col3:
                                channel_spent = st.number_input(f"Потрачено ($)", min_value=0.0, value=0.0, step=100.0, key=f"preseed_channel_spent_{i}")
                            
                            if channel_name:
                                channels.append({
                                    "name": channel_name,
                                    "customers": channel_customers,
                                    "spent": channel_spent
                                })
                    
                    collected_data = {
                        "sales_fact": {
                            "total_customers": total_customers,
                            "total_revenue": total_revenue,
                            "average_check": avg_check,
                            "cost_price_fact": cost_price_fact
                        },
                        "leads_fact": {
                            "total_leads": total_leads
                        },
                        "marketing_fact": {
                            "total_ad_spent": total_ad_spent,
                            "channels": channels
                        }
                    }
                
                # SEED стадия
                elif stage == "seed":
                    st.markdown("#### 📊 MRR и клиенты")
                    col1, col2 = st.columns(2)
                    with col1:
                        current_mrr = st.number_input(
                            "Текущий MRR ($)", 
                            min_value=0.0, 
                            value=0.0, 
                            step=1000.0,
                            key="seed_current_mrr"
                        )
                        total_paying = st.number_input(
                            "Всего платящих клиентов", 
                            min_value=0, 
                            value=0, 
                            step=1,
                            key="seed_total_paying"
                        )
                    with col2:
                        new_customers = st.number_input(
                            "Новых клиентов за месяц", 
                            min_value=0, 
                            value=0, 
                            step=1,
                            key="seed_new_customers"
                        )
                        lost_customers = st.number_input(
                            "Ушедших клиентов за месяц", 
                            min_value=0, 
                            value=0, 
                            step=1,
                            key="seed_lost_customers"
                        )
                    
                    st.markdown("#### 📈 Данные по когортам")
                    have_cohort = st.checkbox("Есть данные по когортам?", key="seed_have_cohort")
                    
                    st.markdown("#### 💰 Затраты")
                    col1, col2 = st.columns(2)
                    with col1:
                        var_costs = st.number_input(
                            "Переменные затраты на клиента ($)", 
                            min_value=0.0, 
                            value=0.0, 
                            step=1.0,
                            key="seed_var_costs"
                        )
                    with col2:
                        fixed_costs = st.number_input(
                            "Постоянные затраты в месяц ($)", 
                            min_value=0.0, 
                            value=0.0, 
                            step=100.0,
                            key="seed_fixed_costs"
                        )
                    
                    collected_data = {
                        "mrr": {
                            "current_mrr": current_mrr
                        },
                        "customers": {
                            "total_paying_customers": total_paying,
                            "new_customers_last_month": new_customers,
                            "lost_customers_last_month": lost_customers
                        },
                        "retention_data": {
                            "have_cohort_data": have_cohort
                        },
                        "costs": {
                            "variable_costs_per_customer": var_costs,
                            "fixed_costs_monthly": fixed_costs
                        }
                    }
                
                # SERIES A стадия
                elif stage == "series_a":
                    st.markdown("#### 🔌 Интеграции")
                    col1, col2 = st.columns(2)
                    with col1:
                        crm = st.selectbox(
                            "CRM система", 
                            ["amocrm", "bitrix24", "hubspot", "salesforce", "other"], 
                            key="series_a_crm"
                        )
                        has_pixels = st.checkbox("Есть пиксели отслеживания?", key="series_a_has_pixels")
                    with col2:
                        analytics = st.selectbox(
                            "Система аналитики", 
                            ["roistat", "owox", "comberly", "google_analytics", "other"], 
                            key="series_a_analytics"
                        )
                        has_server = st.checkbox("Есть server-side tracking?", key="series_a_has_server")
                    
                    st.markdown("#### 📊 Воронка")
                    col1, col2 = st.columns(2)
                    with col1:
                        visitors = st.number_input("Посетителей", min_value=0, value=0, step=100, key="series_a_visitors")
                        leads = st.number_input("Лидов", min_value=0, value=0, step=10, key="series_a_leads")
                    with col2:
                        paying_customers = st.number_input("Платящих клиентов", min_value=0, value=0, step=1, key="series_a_paying_customers")
                    
                    st.markdown("#### 💰 Маржинальность")
                    gross_margin = st.number_input(
                        "Gross Margin (%)", 
                        min_value=0.0, 
                        max_value=100.0, 
                        value=0.0, 
                        step=0.1,
                        key="series_a_gross_margin"
                    )
                    
                    collected_data = {
                        "integrations": {
                            "crm": crm,
                            "analytics_system": analytics,
                            "has_tracking_pixels": has_pixels,
                            "has_server_side_tracking": has_server
                        },
                        "funnel_data": {
                            "visitors": visitors,
                            "leads": leads,
                            "paying_customers": paying_customers
                        },
                        "gross_margin": {
                            "percentage": gross_margin
                        },
                        "by_channel_data": []
                    }
                
                # SERIES B стадия
                elif stage == "series_b":
                    st.markdown("#### 📊 Сегментация")
                    col1, col2 = st.columns(2)
                    with col1:
                        b2b_customers = st.number_input("B2B клиентов", min_value=0, value=0, step=1, key="series_b_b2b_customers")
                        b2b_arr = st.number_input("B2B ARR ($)", min_value=0.0, value=0.0, step=1000.0, key="series_b_b2b_arr")
                        b2b_cac = st.number_input("B2B CAC ($)", min_value=0.0, value=0.0, step=100.0, key="series_b_b2b_cac")
                    with col2:
                        b2c_customers = st.number_input("B2C клиентов", min_value=0, value=0, step=1, key="series_b_b2c_customers")
                        b2c_arr = st.number_input("B2C ARR ($)", min_value=0.0, value=0.0, step=1000.0, key="series_b_b2c_arr")
                        b2c_cac = st.number_input("B2C CAC ($)", min_value=0.0, value=0.0, step=100.0, key="series_b_b2c_cac")
                    
                    st.markdown("#### 📈 Виральность")
                    col1, col2 = st.columns(2)
                    with col1:
                        k_factor = st.number_input("K-factor", min_value=0.0, max_value=10.0, value=0.0, step=0.1, key="series_b_k_factor")
                        organic_traffic = st.number_input("Органический трафик (%)", min_value=0.0, max_value=100.0, value=0.0, step=1.0, key="series_b_organic_traffic")
                    with col2:
                        nps = st.number_input("NPS", min_value=-100, max_value=100, value=0, step=1, key="series_b_nps")
                    
                    st.markdown("#### 💰 Детальные затраты")
                    col1, col2 = st.columns(2)
                    with col1:
                        dev_cost = st.number_input("Разработка на клиента ($)", min_value=0.0, value=0.0, step=1.0, key="series_b_dev_cost")
                        support_cost = st.number_input("Поддержка на клиента ($)", min_value=0.0, value=0.0, step=1.0, key="series_b_support_cost")
                    with col2:
                        infra_cost = st.number_input("Инфраструктура на клиента ($)", min_value=0.0, value=0.0, step=1.0, key="series_b_infra_cost")
                        marketing_cost = st.number_input("Маркетинг на клиента ($)", min_value=0.0, value=0.0, step=1.0, key="series_b_marketing_cost")
                    
                    collected_data = {
                        "segmentation": {
                            "b2b": {
                                "customers": b2b_customers,
                                "arr": b2b_arr,
                                "cac": b2b_cac
                            },
                            "b2c": {
                                "customers": b2c_customers,
                                "arr": b2c_arr,
                                "cac": b2c_cac
                            }
                        },
                        "virality": {
                            "k_factor": k_factor,
                            "organic_traffic_percent": organic_traffic,
                            "nps": nps
                        },
                        "unit_costs_detailed": {
                            "development_per_customer": dev_cost,
                            "support_per_customer": support_cost,
                            "infrastructure_per_customer": infra_cost,
                            "marketing_per_customer": marketing_cost
                        }
                    }
                
                # SERIES C стадия
                elif stage == "series_c":
                    st.markdown("#### 🤖 Предиктивные модели")
                    col1, col2 = st.columns(2)
                    with col1:
                        has_ltv_model = st.checkbox("Есть LTV модель?", key="series_c_has_ltv_model")
                        has_churn_model = st.checkbox("Есть модель оттока?", key="series_c_has_churn_model")
                    with col2:
                        uses_ml = st.checkbox("Используется ML?", key="series_c_uses_ml")
                        prediction_accuracy = st.number_input(
                            "Точность прогнозов (%)", 
                            min_value=0.0, 
                            max_value=100.0, 
                            value=0.0, 
                            step=1.0,
                            key="series_c_prediction_accuracy"
                        )
                    
                    st.markdown("#### 📊 Долгосрочные данные")
                    col1, col2 = st.columns(2)
                    with col1:
                        survival_12 = st.number_input(
                            "Выживаемость 12 мес (%)", 
                            min_value=0.0, 
                            max_value=100.0, 
                            value=0.0, 
                            step=1.0,
                            key="series_c_survival_12"
                        )
                        survival_24 = st.number_input(
                            "Выживаемость 24 мес (%)", 
                            min_value=0.0, 
                            max_value=100.0, 
                            value=0.0, 
                            step=1.0,
                            key="series_c_survival_24"
                        )
                    with col2:
                        survival_36 = st.number_input(
                            "Выживаемость 36 мес (%)", 
                            min_value=0.0, 
                            max_value=100.0, 
                            value=0.0, 
                            step=1.0,
                            key="series_c_survival_36"
                        )
                    
                    collected_data = {
                        "predictive_models": {
                            "has_ltv_prediction_model": has_ltv_model,
                            "has_churn_prediction_model": has_churn_model,
                            "uses_ml_for_forecasting": uses_ml,
                            "prediction_accuracy_percent": prediction_accuracy
                        },
                        "long_term_data": {
                            "survival_rates": {
                                "month_12": survival_12,
                                "month_24": survival_24,
                                "month_36": survival_36
                            }
                        }
                    }
                
                # SERIES D стадия
                elif stage == "series_d":
                    st.markdown("#### 🔍 Аудит")
                    col1, col2 = st.columns(2)
                    with col1:
                        financial_audit = st.checkbox("Пройден финансовый аудит?", key="series_d_financial_audit")
                        audit_standard = st.selectbox(
                            "Стандарт аудита", 
                            ["ifrs", "gaap", "none"], 
                            key="series_d_audit_standard"
                        )
                    with col2:
                        audit_firm = st.selectbox(
                            "Аудиторская фирма", 
                            ["Big4", "other", "none"], 
                            key="series_d_audit_firm"
                        )
                        last_audit_date = st.date_input("Дата последнего аудита", value=today, key="series_d_last_audit_date")
                    
                    st.markdown("#### 💰 NPV расчеты")
                    col1, col2 = st.columns(2)
                    with col1:
                        discount_rate = st.number_input(
                            "Ставка дисконтирования (%)", 
                            min_value=0.0, 
                            max_value=100.0, 
                            value=12.5, 
                            step=0.1,
                            key="series_d_discount_rate"
                        )
                        npv_value = st.number_input(
                            "NPV клиента ($)", 
                            min_value=0.0, 
                            value=0.0, 
                            step=100.0,
                            key="series_d_npv_value"
                        )
                    with col2:
                        ltv_cac_ratio = st.number_input(
                            "LTV/CAC Ratio", 
                            min_value=0.0, 
                            value=0.0, 
                            step=0.1,
                            key="series_d_ltv_cac_ratio"
                        )
                    
                    collected_data = {
                        "audit": {
                            "financial_audit": financial_audit,
                            "audit_standard": audit_standard,
                            "audit_firm": audit_firm,
                            "last_audit_date": last_audit_date.isoformat() if last_audit_date else None
                        },
                        "npv_calculation": {
                            "discount_rate": discount_rate,
                            "customer_lifetime_npv": npv_value
                        },
                        "benchmarking": {
                            "ltv_cac_industry_avg": ltv_cac_ratio
                        }
                    }
                
                else:
                    st.info(f"Форма для стадии {stage} в разработке")
                    st.json(StageDataValidator.get_stage_form_schema(stage))
                
                notes = st.text_area("📋 Примечания (что произошло за период, важные события)", key="data_entry_notes")
                
                col1, col2 = st.columns(2)
                with col1:
                    submitted = st.form_submit_button("💾 Сохранить данные")
                with col2:
                    preview = st.form_submit_button("👁️ Предпросмотр анализа")
                
                if submitted or preview:
                    errors = StageDataValidator.validate_stage_data(stage, collected_data)
                    
                    if errors:
                        for error in errors:
                            st.error(error)
                    else:
                        calculated_metrics = StageMetricsCalculator.calculate_by_stage(stage, collected_data)
                        
                        if preview:
                            st.info("🔍 Предпросмотр анализа (данные не сохранены)")
                            
                            st.subheader("📊 Рассчитанные метрики")
                            cols = st.columns(3)
                            i = 0
                            for key, value in calculated_metrics.items():
                                if isinstance(value, (int, float)):
                                    with cols[i % 3]:
                                        st.metric(key.replace('_', ' ').title(), f"{value:,.2f}")
                                    i += 1
                            
                            with st.expander("🎓 Что означают эти цифры?", expanded=True):
                                st.markdown("""
                                **Маржинальность** - сколько вы зарабатываете с каждой продажи после вычета себестоимости.
                                
                                **LTV (Lifetime Value)** - сколько денег принесет клиент за все время.
                                
                                **CAC (Customer Acquisition Cost)** - сколько стоит привлечь одного клиента.
                                
                                **Правило 3:1** - LTV должен быть минимум в 3 раза больше CAC.
                                """)
                        
                        if submitted:
                            success = analyzer.record_actual_metrics(collected_data, selected_period, notes)
                            
                            if success:
                                st.success("✅ Данные успешно сохранены!")
                                
                                # Отладочная информация
                                with st.expander("📋 Отладочная информация (сохраненные данные)"):
                                    st.json(collected_data)
                                
                                # Получаем анализ и сохраняем в session_state
                                analysis = analyzer.analyze_last_entry()
                                if analysis:
                                    st.session_state.last_analysis = analysis
                                    # Добавляем в историю анализов
                                    if 'ai_analyses' not in st.session_state:
                                        st.session_state.ai_analyses = []
                                    st.session_state.ai_analyses.append(analysis)
                                    
                                    st.markdown("---")
                                    
                                    st.subheader("📊 Результаты анализа")
                                    st.markdown(analysis.summary)
                                    
                                    st.subheader("📈 Ключевые метрики")
                                    cols = st.columns(3)
                                    i = 0
                                    for dev in analysis.deviations:
                                        with cols[i % 3]:
                                            delta = f"{dev.deviation_pct:+.1f}%"
                                            delta_color = "normal" if dev.severity == 'good' else "inverse"
                                            st.metric(
                                                dev.metric_name_ru,
                                                f"{dev.actual:.0f}{dev.unit}",
                                                delta=delta,
                                                delta_color=delta_color
                                            )
                                        i += 1
                                    
                                    if analysis.suggested_adjustments:
                                        with st.expander("📈 Предложения по корректировке плана"):
                                            st.write("На основе последних данных AI предлагает скорректировать план:")
                                            
                                            targets = analyzer.get_active_plan().get('targets', {}) if analyzer.get_active_plan() else {}
                                            
                                            for metric, new_target in analysis.suggested_adjustments.items():
                                                metric_info = next((d for d in analysis.deviations if d.metric == metric), None)
                                                if metric_info:
                                                    old_target = targets.get(metric, 0)
                                                    change = new_target - old_target
                                                    change_pct = (change / old_target * 100) if old_target > 0 else 0
                                                    
                                                    st.metric(
                                                        f"{metric_info.metric_name_ru}",
                                                        f"{new_target:,.0f}{metric_info.unit}",
                                                        f"{change:+,.0f} ({change_pct:+.1f}%)"
                                                    )
                                            
                                            col1, col2 = st.columns(2)
                                            with col1:
                                                accept = st.form_submit_button("✅ Принять корректировки", key="accept_adjustments_btn")
                                                if accept:
                                                    if analyzer.apply_adjustments(analysis.suggested_adjustments, 'user_accepted'):
                                                        st.success("✅ План успешно обновлен!")
                                                        st.session_state.engine.load_company(st.session_state.current_company_id)
                                                        st.session_state.engine.history = st.session_state.engine.repo.load_company_history(st.session_state.current_company_id)
                                                        st.rerun()
                                                    else:
                                                        st.error("❌ Не удалось обновить план")
                                            with col2:
                                                edit = st.form_submit_button("✏️ Отредактировать вручную", key="edit_manually_btn")
                                                if edit:
                                                    st.session_state.show_edit_plan = True
                                                    st.rerun()

    elif st.session_state.nav_page == "📊 План-факт анализ":
        st.title("📊 План-факт анализ 6 ключевых метрик SaaS")
        
        if not st.session_state.current_company_id:
            st.warning("Сначала выберите компанию")
        else:
            analyzer = PlanFactAnalyzer(st.session_state.current_company_id)
            history = engine.get_metrics_history()
            active_plan = analyzer.get_active_plan()
            
            if not active_plan:
                st.warning("⚠️ Нет активного плана. Создайте план в разделе Планирование.")
            elif len(history) < 2:
                st.info("📝 Недостаточно данных для анализа. Внесите данные в разделе 'Ввод данных'.")
            else:
                tab1, tab2, tab3, tab4 = st.tabs([
                    "📈 Визуализация", 
                    "📊 Детальный анализ", 
                    "🤖 AI-рекомендации",
                    "📜 История корректировок"
                ])
                
                with tab1:
                    st.subheader("Динамика 6 ключевых метрик")
                    
                    df = pd.DataFrame(history[-20:])
                    df['date'] = pd.to_datetime(df['date'])
                    df = df.set_index('date')
                    
                    metrics_to_show = ['mrr', 'customers', 'churn', 'cac', 'ltv', 'ltv_cac_ratio']
                    available_metrics = [m for m in metrics_to_show if m in df.columns]
                    
                    if available_metrics:
                        metric_names = {
                            'mrr': 'MRR',
                            'customers': 'Клиенты',
                            'churn': 'Отток',
                            'cac': 'CAC',
                            'ltv': 'LTV',
                            'ltv_cac_ratio': 'LTV/CAC'
                        }
                        
                        fig = make_subplots(
                            rows=2, cols=3,
                            subplot_titles=[metric_names.get(m, m.upper()) for m in available_metrics[:6]],
                            vertical_spacing=0.12
                        )
                        
                        positions = [(1,1), (1,2), (1,3), (2,1), (2,2), (2,3)]
                        colors = ['#00ff00', '#00aaff', '#ffaa00', '#ff0000', '#aa00ff', '#ff00aa']
                        
                        for i, (metric, pos) in enumerate(zip(available_metrics[:6], positions[:len(available_metrics)])):
                            if metric in df.columns:
                                fig.add_trace(
                                    go.Scatter(
                                        x=df.index,
                                        y=df[metric],
                                        mode='lines+markers',
                                        name=metric_names.get(metric, metric.upper()),
                                        line=dict(color=colors[i])
                                    ),
                                    row=pos[0], col=pos[1]
                                )
                                
                                if active_plan and metric in active_plan.get('targets', {}):
                                    target = active_plan['targets'][metric]
                                    fig.add_hline(
                                        y=target,
                                        line_dash="dash",
                                        line_color="white",
                                        annotation_text=f"План: {target:.0f}",
                                        row=pos[0], col=pos[1]
                                    )
                        
                        fig.update_layout(height=600, showlegend=False, template='plotly_dark')
                        st.plotly_chart(fig)  # Убрали use_container_width
                    
                    st.caption("Пунктирная линия - плановое значение")
                
                with tab2:
                    st.subheader("Детальный план-факт анализ")
                    
                    analysis = analyzer.analyze_last_entry()
                    
                    if analysis:
                        st.info(analysis.summary)
                        
                        deviations_data = []
                        for d in analysis.deviations:
                            deviations_data.append({
                                'Метрика': d.metric_name_ru,
                                'План': f"{d.planned:.0f}{d.unit}",
                                'Факт': f"{d.actual:.0f}{d.unit}",
                                'Отклонение': f"{d.deviation_pct:+.1f}%",
                                'Тренд': '📈' if d.trend == 'improving' else '📉' if d.trend == 'worsening' else '➡️',
                                'Статус': '🔴' if d.severity == 'critical' else '🟡' if d.severity == 'warning' else '🟢'
                            })
                        
                        if deviations_data:
                            df_deviations = pd.DataFrame(deviations_data)
                            st.dataframe(df_deviations, use_container_width=True)
                        
                        fig = go.Figure()
                        
                        for d in analysis.deviations:
                            color = 'red' if d.severity == 'critical' else 'orange' if d.severity == 'warning' else 'green'
                            fig.add_trace(go.Bar(
                                x=[d.metric_name_ru],
                                y=[d.deviation_pct],
                                name=d.metric_name_ru,
                                marker_color=color,
                                text=[f"{d.deviation_pct:+.1f}%"],
                                textposition='outside'
                            ))
                        
                        fig.add_hline(y=0, line_dash="solid", line_color="white")
                        fig.add_hline(y=20, line_dash="dash", line_color="yellow")
                        fig.add_hline(y=-20, line_dash="dash", line_color="yellow")
                        
                        fig.update_layout(
                            title="Отклонения от плана по метрикам",
                            yaxis_title="Отклонение %",
                            template='plotly_dark',
                            height=400,
                            showlegend=False
                        )
                        
                        st.plotly_chart(fig)  # Убрали use_container_width
                
                with tab3:
                    st.subheader("🤖 AI-рекомендации")
                    
                    # Получаем свежий анализ
                    analysis = analyzer.analyze_last_entry()
                    
                    if analysis and analysis.ai_advice:
                        # Отображаем AI-рекомендации
                        if isinstance(analysis.ai_advice, str):
                            st.markdown(analysis.ai_advice)
                        elif isinstance(analysis.ai_advice, dict):
                            if 'content' in analysis.ai_advice:
                                st.markdown(analysis.ai_advice['content'])
                            elif 'executive_summary' in analysis.ai_advice:
                                st.markdown(analysis.ai_advice['executive_summary'])
                            elif 'answer' in analysis.ai_advice:
                                st.markdown(analysis.ai_advice['answer'])
                            else:
                                st.markdown(str(analysis.ai_advice))
                        else:
                            st.markdown(str(analysis.ai_advice))
                        
                        # Отображаем обучающий контент
                        if analysis.educational_content:
                            with st.expander("🎓 Хочешь понять глубже?", expanded=False):
                                edu = analysis.educational_content
                                
                                st.markdown("#### 📚 Ключевые понятия, которые нужно освоить:")
                                for concept in edu.key_concepts:
                                    with st.container():
                                        st.markdown(f"**{concept.get('metric', '')}**")
                                        st.markdown(f"📖 {concept.get('explanation', '')}")
                                        st.markdown(f"🎯 {concept.get('what_to_do', '')}")
                                        st.markdown("---")
                                
                                st.markdown("#### 💡 Практические советы от ментора:")
                                for tip in edu.practical_tips:
                                    st.markdown(f"• {tip}")
                                
                                if edu.resources:
                                    st.markdown("#### 📖 Рекомендую изучить:")
                                    for resource in edu.resources:
                                        title = resource.get('title', '')
                                        author = resource.get('author', '') if resource.get('author') else ''
                                        type_ = resource.get('type', '')
                                        st.markdown(f"• **{title}** {f'— {author}' if author else ''} ({type_})")
                        
                        # Отображаем предложения по корректировке
                        if analysis.suggested_adjustments:
                            st.markdown("---")
                            st.subheader("📈 Предложения по корректировке плана")
                            
                            targets = active_plan.get('targets', {})
                            
                            for metric, new_target in analysis.suggested_adjustments.items():
                                dev = next((d for d in analysis.deviations if d.metric == metric), None)
                                if dev:
                                    old_target = targets.get(metric, 0)
                                    col1, col2, col3 = st.columns(3)
                                    with col1:
                                        st.markdown(f"**{dev.metric_name_ru}**")
                                    with col2:
                                        st.markdown(f"Текущий план: {old_target:.0f}{dev.unit}")
                                    with col3:
                                        st.markdown(f"Предлагается: {new_target:.0f}{dev.unit}")
                            
                            col1, col2 = st.columns(2)
                            with col1:
                                if st.button("✅ Принять предложенные корректировки", key="accept_plan_adjustments_tab3"):
                                    if analyzer.apply_adjustments(analysis.suggested_adjustments, 'user_accepted'):
                                        st.success("✅ План успешно обновлен!")
                                        st.rerun()
                                    else:
                                        st.error("❌ Не удалось обновить план")
                            with col2:
                                if st.button("✏️ Открыть редактирование плана", key="open_plan_edit_tab3"):
                                    st.session_state.show_edit_plan = True
                                    st.rerun()
                    else:
                        st.info("Нет AI-рекомендаций для отображения")
                
                with tab4:
                    st.subheader("📜 История корректировок планов")
                    
                    adjustments = analyzer.get_adjustments_history()
                    
                    if adjustments:
                        for adj in adjustments[-10:]:
                            with st.expander(f"Корректировка от {adj['date'][:10]}"):
                                st.markdown(f"**Причина:** {adj['reason']}")
                                st.markdown(f"**Применено:** {'✅' if adj['applied'] else '❌'}")
                                
                                col1, col2 = st.columns(2)
                                with col1:
                                    st.markdown("**Было:**")
                                    for k, v in adj['previous_targets'].items():
                                        if not isinstance(v, list):
                                            st.markdown(f"- {k.split('.')[-1].replace('_', ' ').title()}: {v:.0f}")
                                
                                with col2:
                                    st.markdown("**Стало:**")
                                    for k, v in adj['new_targets'].items():
                                        if not isinstance(v, list):
                                            st.markdown(f"- {k.split('.')[-1].replace('_', ' ').title()}: {v:.0f}")
                    else:
                        st.info("История корректировок пуста")

    elif st.session_state.nav_page == "💰 Cash Runway":
        st.title("💰 Cash Runway (Запас финансовой прочности)")
        
        runway_data = engine.calculate_runway()
        metrics = engine.get_current_metrics()
        stage = metrics.get('stage', 'pre_seed')
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Остаток средств (Cash Balance)", f"${runway_data.get('cash_balance', 0):,.0f}")
            st.metric("Месячный расход (Burn Rate)", f"${runway_data.get('burn_rate', 0):,.0f}")
            st.metric("Текущий MRR", f"${runway_data.get('mrr', 0):,.0f}")
        
        with col2:
            status_color = {
                'critical': '🔴',
                'warning': '🟡',
                'good': '🟢'
            }.get(runway_data.get('status'), '⚪')
            
            st.metric("Runway (месяцев)", f"{runway_data.get('months', 0):.1f} мес")
            
            if runway_data.get('status') == 'critical':
                st.error(f"{status_color} Критически мало! Нужно срочно привлекать инвестиции!")
            elif runway_data.get('status') == 'warning':
                st.warning(f"{status_color} Внимание! Runway менее {runway_data.get('warning_threshold')} месяцев")
            else:
                st.success(f"{status_color} Хороший запас прочности")
        
        st.subheader("📊 Визуализация Runway")
        gauge_fig = create_runway_gauge(
            runway_months=runway_data.get('months', 0),
            stage=stage
        )
        st.plotly_chart(gauge_fig)  # Убрали use_container_width
        
        st.markdown("---")
        st.subheader("📊 Сценарии \"Что если\"")
        
        scenario = st.selectbox(
            "Выберите сценарий",
            ["нанять разработчика (+$5000/мес)",
             "сократить маркетинг (-30%)",
             "привлечь инвестиции $200k",
             "нанять sales-менеджера",
             "увеличить цены на 20%",
             "выйти на новый рынок (+$10000/мес)"],
            key="runway_scenario"
        )
        
        if st.button("Рассчитать сценарий", key="calc_scenario_btn"):
            result = engine.run_scenario(scenario)
            st.success(f"Результат: {result}")

    elif st.session_state.nav_page == "🔍 Диагностика":
        st.title("🔍 Глубинная диагностика")
        
        tab1, tab2, tab3 = st.tabs(["📊 Когортный анализ", "🤖 AI-анализ", "⚠️ Аномалии"])
        
        with tab1:
            st.subheader("Когортный анализ удержания")
            cohorts = engine.analyze_cohorts()
            if not cohorts.empty:
                fig = create_cohort_heatmap(cohorts)
                st.plotly_chart(fig)  # Убрали use_container_width
            else:
                st.info("Недостаточно данных для когортного анализа")
            
        with tab2:
            st.subheader("Анализ от AI-навигатора")
            metrics = engine.get_current_metrics()
            stage = metrics.get('stage', 'pre_seed')
            st.caption(f"Анализ с учетом стадии: {stage_options.get(stage, stage)}")
            advice = engine.get_ai_advice("diagnostics")
            st.info(advice)
            
        with tab3:
            st.subheader("Детектор аномалий")
            anomalies = engine.detect_anomalies()
            if anomalies:
                for anomaly in anomalies:
                    severity_color = "🔴" if anomaly.get('severity') == 'critical' else "🟡"
                    st.warning(f"{severity_color} **{anomaly['metric']}**: {anomaly['message']}")
            else:
                st.success("Аномалий не обнаружено")

    elif st.session_state.nav_page == "🤖 AI Рекомендации":
        st.title("🤖 AI Рекомендации и задачи")
        
        # Получаем последний анализ из plan_analyzer
        if st.session_state.current_company_id:
            analyzer = PlanFactAnalyzer(st.session_state.current_company_id)
            last_analysis = analyzer.analyze_last_entry()
            
            if last_analysis:
                # Сохраняем в session_state
                st.session_state.last_analysis = last_analysis
                
                with st.container():
                    st.subheader("📋 AI-анализ последних данных")
                    
                    # Отображаем AI-рекомендации
                    if last_analysis.ai_advice:
                        if isinstance(last_analysis.ai_advice, str):
                            st.markdown(last_analysis.ai_advice)
                        elif isinstance(last_analysis.ai_advice, dict):
                            if 'content' in last_analysis.ai_advice:
                                st.markdown(last_analysis.ai_advice['content'])
                            elif 'executive_summary' in last_analysis.ai_advice:
                                st.markdown(last_analysis.ai_advice['executive_summary'])
                            elif 'answer' in last_analysis.ai_advice:
                                st.markdown(last_analysis.ai_advice['answer'])
                            else:
                                st.markdown(str(last_analysis.ai_advice))
                        else:
                            st.markdown(str(last_analysis.ai_advice))
                    else:
                        st.info("Нет AI-рекомендаций")
                    
                    # Отображаем обучающий контент
                    if last_analysis.educational_content:
                        with st.expander("🎓 Хочешь понять глубже?", expanded=False):
                            edu = last_analysis.educational_content
                            
                            st.markdown("#### 📚 Ключевые понятия, которые нужно освоить:")
                            for concept in edu.key_concepts:
                                with st.container():
                                    st.markdown(f"**{concept.get('metric', '')}**")
                                    st.markdown(f"📖 {concept.get('explanation', '')}")
                                    st.markdown(f"🎯 {concept.get('what_to_do', '')}")
                                    st.markdown("---")
                            
                            st.markdown("#### 💡 Практические советы от ментора:")
                            for tip in edu.practical_tips:
                                st.markdown(f"• {tip}")
                            
                            if edu.resources:
                                st.markdown("#### 📖 Рекомендую изучить:")
                                for resource in edu.resources:
                                    title = resource.get('title', '')
                                    author = resource.get('author', '') if resource.get('author') else ''
                                    type_ = resource.get('type', '')
                                    st.markdown(f"• **{title}** {f'— {author}' if author else ''} ({type_})")
                    
                    # Отображаем предложения по корректировке
                    if last_analysis.suggested_adjustments:
                        st.markdown("---")
                        st.subheader("📈 Предложения по корректировке плана")
                        
                        active_plan = analyzer.get_active_plan()
                        targets = active_plan.get('targets', {}) if active_plan else {}
                        
                        for metric, new_target in last_analysis.suggested_adjustments.items():
                            dev = next((d for d in last_analysis.deviations if d.metric == metric), None)
                            if dev:
                                old_target = targets.get(metric, 0)
                                col1, col2, col3 = st.columns(3)
                                with col1:
                                    st.markdown(f"**{dev.metric_name_ru}**")
                                with col2:
                                    st.markdown(f"Текущий план: {old_target:.0f}{dev.unit}")
                                with col3:
                                    st.markdown(f"Предлагается: {new_target:.0f}{dev.unit}")
                        
                        col1, col2 = st.columns(2)
                        with col1:
                            if st.button("✅ Принять предложенные корректировки", key="accept_ai_recommendations"):
                                if analyzer.apply_adjustments(last_analysis.suggested_adjustments, 'user_accepted'):
                                    st.success("✅ План успешно обновлен!")
                                    st.rerun()
                                else:
                                    st.error("❌ Не удалось обновить план")
                        with col2:
                            if st.button("✏️ Открыть редактирование плана", key="open_plan_edit_ai"):
                                st.session_state.show_edit_plan = True
                                st.rerun()
                    
                    st.markdown("---")
            else:
                st.info("📝 Нет данных для анализа. Введите данные в разделе 'Ввод данных'.")
        else:
            st.warning("Сначала выберите компанию")
        
        # Отображаем задачи
        st.subheader("📋 Активные задачи")
        
        tasks = engine.get_pending_tasks()
        
        if tasks:
            col1, col2, col3 = st.columns(3)
            with col1:
                priorities = ["Все"] + list(set(t.get('priority', 'medium') for t in tasks))
                filter_priority = st.selectbox("Приоритет", priorities, key="filter_priority")
            with col2:
                statuses = ["Все", "pending", "in_progress", "completed"]
                filter_status = st.selectbox("Статус", statuses, key="filter_status")
            with col3:
                categories = ["Все"] + list(set(t.get('category', 'general') for t in tasks))
                filter_category = st.selectbox("Категория", categories, key="filter_category")
            
            filtered_tasks = tasks
            if filter_priority != "Все":
                filtered_tasks = [t for t in filtered_tasks if t.get('priority') == filter_priority]
            if filter_status != "Все":
                filtered_tasks = [t for t in filtered_tasks if t.get('status') == filter_status]
            if filter_category != "Все":
                filtered_tasks = [t for t in filtered_tasks if t.get('category') == filter_category]
            
            for idx, task in enumerate(filtered_tasks):
                priority_color = {
                    "critical": "🔴",
                    "high": "🟡",
                    "medium": "🟢",
                    "low": "⚪"
                }.get(task.get('priority', 'medium'), "⚪")
                
                with st.expander(f"{priority_color} {task['title']} (приоритет: {task['priority']})"):
                    st.write(task['description'])
                    st.caption(f"Создана: {task.get('created_at', 'N/A')} | Дедлайн: {task.get('due_date', 'Не указан')}")
                    
                    if task.get('metrics_to_track'):
                        st.markdown("**📊 Отслеживаемые метрики:**")
                        for metric in task.get('metrics_to_track', []):
                            st.markdown(f"• {metric}")
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        if st.button(f"✅ Выполнено", key=f"complete_{task.get('id', 0)}_{idx}"):
                            engine.complete_task(task.get('id', 0))
                            st.success("Задача выполнена!")
                            st.rerun()
        else:
            st.info("Нет активных задач")
            st.balloons()

    elif st.session_state.nav_page == "💳 Платежи (демо)":
        st.title("💳 Демо-платежи")
        
        from integrations.payments import payment_manager
        
        st.info("""
        🧪 **ДЕМО-РЕЖИМ**
        
        Этот раздел демонстрирует работу с платежами.
        **Реальные платежи не производятся!**
        
        Вы можете протестировать:
        - Создание разовых платежей
        - Оформление подписок
        - Просмотр инвойсов
        - Разные платежные системы
        """)
        
        providers = payment_manager.get_available_providers()
        provider_options = {p['id']: f"{p['icon']} {p['name']}" for p in providers}
        
        col1, col2 = st.columns([1, 2])
        
        with col1:
            st.subheader("1. Выберите провайдера")
            selected_provider = st.selectbox(
                "Платежная система",
                options=list(provider_options.keys()),
                format_func=lambda x: provider_options[x],
                key="payment_provider"
            )
            
            provider_info = next((p for p in providers if p['id'] == selected_provider), None)
            if provider_info:
                st.caption(provider_info['description'])
        
        with col2:
            st.subheader("2. Данные клиента")
            customer_email = st.text_input("Email", value="demo@example.com", key="payment_email")
            customer_name = st.text_input("Имя", value="Демо-пользователь", key="payment_name")
            customer_phone = st.text_input("Телефон (опционально)", value="", key="payment_phone")
        
        st.markdown("---")
        
        tab1, tab2, tab3 = st.tabs(["💳 Разовый платеж", "🔄 Подписка", "📋 Инвойсы"])
        
        with tab1:
            st.subheader("Создание разового платежа")
            
            col1, col2 = st.columns(2)
            with col1:
                amount = st.number_input("Сумма", min_value=1.0, value=100.0, step=10.0, key="payment_amount")
                currency = st.selectbox("Валюта", ["usd", "eur", "rub"], key="payment_currency")
            
            with col2:
                payment_description = st.text_input("Описание", value="Тестовый платеж", key="payment_description")
                st.markdown("### Тестовые данные карты")
                st.code("""
                Номер: 4242 4242 4242 4242
                Срок: 12/25
                CVC: 123
                """)
            
            if st.button("💳 Создать платеж", key="create_payment_btn"):
                with st.spinner("Создание платежа..."):
                    result = payment_manager.create_payment(
                        provider_name=selected_provider,
                        amount=amount,
                        description=payment_description,
                        customer_data={
                            'email': customer_email,
                            'name': customer_name,
                            'phone': customer_phone,
                            'currency': currency
                        }
                    )
                    
                    if result.get('success'):
                        st.success("✅ Платеж создан!")
                        
                        with st.expander("Детали платежа", expanded=True):
                            col1, col2 = st.columns(2)
                            
                            with col1:
                                st.markdown("**Информация о платеже:**")
                                st.markdown(f"ID: `{result['payment_intent']['id']}`")
                                st.markdown(f"Сумма: {result['payment_intent']['amount']} {result['payment_intent']['currency']}")
                                st.markdown(f"Статус: `{result['payment_intent']['status']}`")
                            
                            with col2:
                                st.markdown("**Клиент:**")
                                st.markdown(f"ID: `{result['customer']['id']}`")
                                st.markdown(f"Email: {result['customer']['email']}")
                                st.markdown(f"Имя: {result['customer']['name']}")
                            
                            st.markdown("**Ссылка для оплаты (демо):**")
                            st.markdown(f"[Оплатить]({result['payment_intent']['payment_url']})")
                            
                            st.markdown("**Тестовые данные карты:**")
                            st.json(result['test_data'])
                            
                            st.info(result['message'])
                    else:
                        st.error("❌ Не удалось создать платеж")
        
        with tab2:
            st.subheader("Оформление подписки")
            
            col1, col2 = st.columns(2)
            with col1:
                plan = st.selectbox(
                    "Тарифный план",
                    [
                        {"id": "plan_basic", "name": "Базовый", "price": 29},
                        {"id": "plan_pro", "name": "Профессиональный", "price": 99},
                        {"id": "plan_enterprise", "name": "Корпоративный", "price": 299}
                    ],
                    format_func=lambda x: f"{x['name']} - ${x['price']}/мес",
                    key="subscription_plan"
                )
            
            with col2:
                trial_days = st.number_input("Триальный период (дней)", min_value=0, value=14, step=7, key="trial_days")
                st.markdown("---")
                st.markdown(f"**Итого:** ${plan['price']}/мес")
            
            if st.button("🔄 Оформить подписку", key="subscribe_btn"):
                with st.spinner("Оформление подписки..."):
                    result = payment_manager.create_subscription(
                        provider_name=selected_provider,
                        plan_id=plan['id'],
                        customer_data={
                            'email': customer_email,
                            'name': customer_name,
                            'phone': customer_phone
                        },
                        trial_days=trial_days
                    )
                    
                    if result.get('success'):
                        st.success("✅ Подписка оформлена!")
                        
                        with st.expander("Детали подписки", expanded=True):
                            sub = result['subscription']
                            
                            st.markdown(f"**ID подписки:** `{sub['id']}`")
                            st.markdown(f"**Статус:** `{sub['status']}`")
                            
                            if sub['trial']:
                                st.markdown(f"**Триал до:** {sub['current_period_end']}")
                            else:
                                st.markdown(f"**Период:** {sub['current_period_start']} - {sub['current_period_end']}")
                            
                            st.markdown("**Тариф:** " + plan['name'])
                            st.markdown(f"**Стоимость:** ${plan['price']}/мес")
                            
                            st.info(result['message'])
                    else:
                        st.error("❌ Не удалось оформить подписку")
        
        with tab3:
            st.subheader("История платежей")
            
            if st.button("📋 Показать инвойсы", key="show_invoices_btn"):
                invoices = payment_manager.list_invoices(
                    provider_name=selected_provider,
                    customer_email=customer_email,
                    limit=10
                )
                
                if invoices:
                    for idx, inv in enumerate(invoices):
                        with st.expander(f"Инвойс {inv['id']} - {inv['amount']} {inv['currency']}"):
                            col1, col2 = st.columns(2)
                            
                            with col1:
                                st.markdown(f"**Статус:** `{inv['status']}`")
                                st.markdown(f"**Создан:** {inv['created_at']}")
                            
                            with col2:
                                if inv.get('paid_at'):
                                    st.markdown(f"**Оплачен:** {inv['paid_at']}")
                                
                                if inv.get('invoice_url'):
                                    st.markdown(f"[Смотреть инвойс]({inv['invoice_url']})")
                            
                            st.markdown(f"**Описание:** {inv.get('description', 'Нет описания')}")
                            
                            if inv['status'] != 'paid':
                                if st.button(f"💳 Оплатить инвойс {inv['id']}", key=f"pay_{inv['id']}_{idx}"):
                                    pay_result = payment_manager.pay_invoice(selected_provider, inv['id'])
                                    if pay_result['success']:
                                        st.success(pay_result['message'])
                                        st.rerun()
                else:
                    st.info("Инвойсы не найдены")
        
        st.markdown("---")
        st.caption("🧪 Все операции в демо-режиме. Реальные платежи не производятся.")

    elif st.session_state.nav_page == "⚙️ Настройки":
        st.title("⚙️ Настройки")
        
        tab1, tab2, tab3, tab4 = st.tabs(["👤 Профиль", "🔌 Интеграции", "🤖 AI", "📊 Данные"])
        
        with tab1:
            st.subheader("Профиль пользователя")
            
            if st.session_state.user_data:
                user = st.session_state.user_data
                
                st.markdown(f"**Имя:** {user.get('name')}")
                st.markdown(f"**Телефон:** {user.get('phone')}")
                st.markdown(f"**Компаний:** {len(user.get('companies', []))}")
                
                st.markdown("---")
                st.subheader("Настройки профиля")
                
                new_name = st.text_input("Изменить имя", value=user.get('name', ''), key="settings_new_name")
                if st.button("Обновить имя", key="update_name_btn"):
                    st.success("Имя обновлено!")
        
        with tab2:
            st.subheader("🔌 Интеграции")
            
            st.checkbox("ЮKassa", value=True, disabled=True, key="integrations_yookassa")
            st.caption("Интеграция с ЮKassa настроена (демо-режим)")
            
            st.checkbox("Тинькофф Касса", value=True, disabled=True, key="integrations_tinkoff")
            st.caption("Интеграция с Тинькофф настроена (демо-режим)")
            
            st.checkbox("Stripe", value=True, disabled=True, key="integrations_stripe")
            st.caption("Интеграция со Stripe настроена (демо-режим)")
            
            st.markdown("---")
            st.info("🧪 Все интеграции работают в демо-режиме. Реальные платежи не производятся.")
        
        with tab3:
            st.subheader("🤖 AI-настройки")
            
            demo_mode = st.checkbox("Демо-режим (без реального API)", value=True, key="ai_demo_mode")
            
            st.text_input("GigaChat Client ID", type="password", value="••••••••••••••••", key="ai_client_id")
            st.text_input("GigaChat Client Secret", type="password", value="••••••••••••••••", key="ai_client_secret")
            
            st.markdown("---")
            st.slider("Температура AI (креативность)", 0.0, 1.0, 0.7, key="ai_temperature")
            st.slider("Максимальная длина ответа", 100, 2000, 500, key="ai_max_tokens")
        
        with tab4:
            st.subheader("📊 Данные")
            
            col1, col2 = st.columns(2)
            with col1:
                if st.button("📥 Загрузить демо-данные", key="load_demo_data_btn"):
                    engine.load_demo_data()
                    st.success("Демо-данные загружены!")
                    st.rerun()
            
            with col2:
                if st.button("📤 Экспортировать отчет", key="export_report_btn"):
                    data = engine.get_all_data()
                    report = export_report(data)
                    st.download_button(
                        "Скачать отчет",
                        report,
                        f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                        mime="application/json",
                        key="download_report_btn"
                    )

# Подвал
st.sidebar.markdown("---")
st.sidebar.caption(f"Startup Engine v2.0 | {datetime.now().strftime('%Y')}")