"""
Система авторизации пользователей
Регистрация по номеру телефона, вход по логину и паролю
С поддержкой всех стадий стартапа
"""

import json
import os
import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple, List, Any
import streamlit as st
from config.constants import StartupStage


class AuthManager:
    """Менеджер авторизации с поддержкой стадий стартапа"""
    
    def __init__(self, data_dir: str = "data/storage"):
        self.data_dir = data_dir
        os.makedirs(self.data_dir, exist_ok=True)
        self.users_file = os.path.join(self.data_dir, "users.json")
        self.sessions_file = os.path.join(self.data_dir, "sessions.json")
        self._init_files()
    
    def _init_files(self):
        """Инициализация файлов"""
        if not os.path.exists(self.users_file):
            self._save_json(self.users_file, {})
        if not os.path.exists(self.sessions_file):
            self._save_json(self.sessions_file, {})
    
    def _load_json(self, filepath: str) -> dict:
        """Загрузка JSON файла"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {}
    
    def _save_json(self, filepath: str, data: dict):
        """Сохранение JSON файла"""
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False, default=str)
    
    def _hash_password(self, password: str) -> str:
        """Хеширование пароля"""
        salt = hashlib.sha256(os.urandom(60)).hexdigest().encode('ascii')
        password_hash = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 100000)
        password_hash = password_hash.hex()
        return salt.decode('ascii') + password_hash
    
    def _verify_password(self, stored_password: str, provided_password: str) -> bool:
        """Проверка пароля"""
        salt = stored_password[:64].encode('ascii')
        stored_password_hash = stored_password[64:]
        password_hash = hashlib.pbkdf2_hmac('sha256', provided_password.encode('utf-8'), salt, 100000)
        password_hash = password_hash.hex()
        return password_hash == stored_password_hash
    
    def register_user(self, phone: str, password: str, name: str = "", 
                     preferred_stage: str = "pre_seed") -> Tuple[bool, str]:
        """
        Регистрация нового пользователя
        
        Args:
            phone: Номер телефона
            password: Пароль
            name: Имя пользователя
            preferred_stage: Предпочитаемая стадия стартапа по умолчанию
        """
        users = self._load_json(self.users_file)
        
        # Проверка формата телефона
        phone = self._normalize_phone(phone)
        if not phone:
            return False, "Неверный формат телефона"
        
        # Проверка, существует ли уже пользователь
        if phone in users:
            return False, "Пользователь с таким телефоном уже существует"
        
        # Проверка валидности стадии
        valid_stages = [s.value for s in StartupStage]
        if preferred_stage not in valid_stages:
            preferred_stage = "pre_seed"
        
        # Создание нового пользователя
        users[phone] = {
            'phone': phone,
            'name': name or f"Пользователь {phone[-4:]}",
            'password_hash': self._hash_password(password),
            'created_at': datetime.now().isoformat(),
            'last_login': None,
            'preferred_stage': preferred_stage,
            'companies': [],  # список ID компаний пользователя
            'settings': {
                'notifications': True,
                'theme': 'dark',
                'language': 'ru'
            }
        }
        
        self._save_json(self.users_file, users)
        return True, "Регистрация успешна"
    
    def login(self, phone: str, password: str) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """Вход пользователя"""
        users = self._load_json(self.users_file)
        
        phone = self._normalize_phone(phone)
        if not phone:
            return False, "Неверный формат телефона", None
        
        if phone not in users:
            return False, "Пользователь не найден", None
        
        user = users[phone]
        if not self._verify_password(user['password_hash'], password):
            return False, "Неверный пароль", None
        
        # Обновляем время последнего входа
        user['last_login'] = datetime.now().isoformat()
        users[phone] = user
        self._save_json(self.users_file, users)
        
        # Создаем сессию
        session_token = self._create_session(phone)
        
        return True, "Вход выполнен успешно", {
            'phone': phone,
            'name': user['name'],
            'token': session_token,
            'companies': user.get('companies', []),
            'preferred_stage': user.get('preferred_stage', 'pre_seed'),
            'settings': user.get('settings', {})
        }
    
    def _create_session(self, phone: str) -> str:
        """Создание сессии"""
        sessions = self._load_json(self.sessions_file)
        token = secrets.token_urlsafe(32)
        sessions[token] = {
            'phone': phone,
            'created_at': datetime.now().isoformat(),
            'expires_at': (datetime.now() + timedelta(days=7)).isoformat()
        }
        self._save_json(self.sessions_file, sessions)
        return token
    
    def validate_session(self, token: str) -> Optional[str]:
        """Проверка сессии"""
        sessions = self._load_json(self.sessions_file)
        if token not in sessions:
            return None
        
        session = sessions[token]
        expires_at = datetime.fromisoformat(session['expires_at'])
        if datetime.now() > expires_at:
            # Сессия истекла
            del sessions[token]
            self._save_json(self.sessions_file, sessions)
            return None
        
        return session['phone']
    
    def logout(self, token: str):
        """Выход из системы"""
        sessions = self._load_json(self.sessions_file)
        if token in sessions:
            del sessions[token]
            self._save_json(self.sessions_file, sessions)
    
    def _normalize_phone(self, phone: str) -> Optional[str]:
        """Нормализация номера телефона"""
        # Удаляем все не-цифры
        digits = ''.join(filter(str.isdigit, phone))
        
        # Проверяем длину (для РФ 10 или 11 цифр)
        if len(digits) == 11 and digits.startswith('8'):
            digits = '7' + digits[1:]
        elif len(digits) == 10:
            digits = '7' + digits
        elif len(digits) == 11 and digits.startswith('7'):
            pass
        else:
            return None
        
        return digits
    
    def add_company_to_user(self, phone: str, company_id: str):
        """Добавление компании пользователю"""
        users = self._load_json(self.users_file)
        if phone in users:
            if 'companies' not in users[phone]:
                users[phone]['companies'] = []
            if company_id not in users[phone]['companies']:
                users[phone]['companies'].append(company_id)
            self._save_json(self.users_file, users)
    
    def remove_company_from_user(self, phone: str, company_id: str):
        """Удаление компании у пользователя"""
        users = self._load_json(self.users_file)
        if phone in users and 'companies' in users[phone]:
            users[phone]['companies'] = [c for c in users[phone]['companies'] if c != company_id]
            self._save_json(self.users_file, users)
    
    def get_user_companies(self, phone: str) -> List[str]:
        """Получение списка компаний пользователя"""
        users = self._load_json(self.users_file)
        if phone in users:
            return users[phone].get('companies', [])
        return []
    
    def update_user_settings(self, phone: str, settings: Dict) -> bool:
        """Обновление настроек пользователя"""
        users = self._load_json(self.users_file)
        if phone in users:
            if 'settings' not in users[phone]:
                users[phone]['settings'] = {}
            users[phone]['settings'].update(settings)
            self._save_json(self.users_file, users)
            return True
        return False
    
    def get_user_by_token(self, token: str) -> Optional[Dict]:
        """Получение пользователя по токену сессии"""
        phone = self.validate_session(token)
        if phone:
            users = self._load_json(self.users_file)
            return users.get(phone)
        return None


# Streamlit интерфейс для авторизации
def render_auth_ui():
    """Отрисовка интерфейса авторизации в Streamlit"""
    
    # Инициализация состояния
    if 'auth_manager' not in st.session_state:
        st.session_state.auth_manager = AuthManager()
    if 'authenticated' not in st.session_state:
        st.session_state.authenticated = False
    if 'user_data' not in st.session_state:
        st.session_state.user_data = None
    if 'auth_page' not in st.session_state:
        st.session_state.auth_page = 'login'  # 'login' or 'register'
    
    auth = st.session_state.auth_manager
    
    # Красивый заголовок
    st.markdown("""
    <style>
    .main-title {
        text-align: center;
        padding: 2rem;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        border-radius: 10px;
        margin-bottom: 2rem;
    }
    .main-title h1 {
        color: white;
        font-size: 3rem;
        margin-bottom: 1rem;
    }
    .main-title p {
        color: rgba(255,255,255,0.9);
        font-size: 1.2rem;
        line-height: 1.6;
    }
    .auth-container {
        max-width: 400px;
        margin: 0 auto;
        padding: 2rem;
        background: rgba(255,255,255,0.05);
        border-radius: 10px;
        border: 1px solid rgba(255,255,255,0.1);
    }
    .stButton > button {
        width: 100%;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
    }
    </style>
    """, unsafe_allow_html=True)
    
    # Красивая стартовая страница
    st.markdown("""
    <div class="main-title">
        <h1>🚀 Startup Engine</h1>
        <p>Стратегическое планирование — это не просто составление планов,<br>
        это искусство предвидеть будущее и создавать его своими руками.<br>
        <br>
        <em>«Побеждает тот, кто знает, куда идет, и видит дорогу до цели»</em>
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # Контейнер для авторизации
    with st.container():
        st.markdown('<div class="auth-container">', unsafe_allow_html=True)
        
        # Переключатель между входом и регистрацией
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🔐 Вход", use_container_width=True, 
                        type="primary" if st.session_state.auth_page == 'login' else "secondary"):
                st.session_state.auth_page = 'login'
                st.rerun()
        with col2:
            if st.button("📝 Регистрация", use_container_width=True,
                        type="primary" if st.session_state.auth_page == 'register' else "secondary"):
                st.session_state.auth_page = 'register'
                st.rerun()
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        if st.session_state.auth_page == 'login':
            # Форма входа
            st.markdown("### Вход в систему")
            phone = st.text_input("📱 Номер телефона", placeholder="+7 (999) 999-99-99")
            password = st.text_input("🔑 Пароль", type="password")
            
            if st.button("Войти", use_container_width=True):
                if phone and password:
                    success, message, user_data = auth.login(phone, password)
                    if success:
                        st.session_state.authenticated = True
                        st.session_state.user_data = user_data
                        st.success(message)
                        st.rerun()
                    else:
                        st.error(message)
                else:
                    st.warning("Заполните все поля")
        
        else:
            # Форма регистрации
            st.markdown("### Регистрация")
            name = st.text_input("👤 Ваше имя (как к вам обращаться)", placeholder="Иван Петров")
            phone = st.text_input("📱 Номер телефона", placeholder="+7 (999) 999-99-99")
            
            # Выбор предпочитаемой стадии
            stage_options = {
                "idea": "💡 Идея - проверка гипотез",
                "pre_seed": "🚀 Pre-seed - первые продажи",
                "seed": "🌱 Seed - product-market fit",
                "series_a": "📈 Series A - масштабирование",
                "series_b": "⚡ Series B - быстрый рост",
                "series_c": "🏢 Series C - зрелый бизнес"
            }
            
            preferred_stage = st.selectbox(
                "🎯 Ваша текущая стадия",
                options=list(stage_options.keys()),
                format_func=lambda x: stage_options[x],
                index=1
            )
            
            password = st.text_input("🔑 Придумайте пароль", type="password")
            password_confirm = st.text_input("🔑 Повторите пароль", type="password")
            
            if st.button("Зарегистрироваться", use_container_width=True):
                if not all([name, phone, password, password_confirm]):
                    st.warning("Заполните все поля")
                elif password != password_confirm:
                    st.error("Пароли не совпадают")
                else:
                    success, message = auth.register_user(phone, password, name, preferred_stage)
                    if success:
                        st.success(message)
                        st.balloons()
                        st.session_state.auth_page = 'login'
                        st.rerun()
                    else:
                        st.error(message)
        
        st.markdown('</div>', unsafe_allow_html=True)
    
    return False


def check_auth():
    """Проверка авторизации"""
    if 'authenticated' not in st.session_state or not st.session_state.authenticated:
        return render_auth_ui()
    return True


def logout():
    """Выход из системы"""
    if 'user_data' in st.session_state and st.session_state.user_data:
        token = st.session_state.user_data.get('token')
        if token:
            auth = AuthManager()
            auth.logout(token)
    
    st.session_state.authenticated = False
    st.session_state.user_data = None
    st.session_state.current_company_id = None
    st.session_state.current_plan_id = None
    st.rerun()