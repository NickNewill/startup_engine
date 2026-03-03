# Startup Engine 🚀

Операционная система для pre-seed SaaS стартапов.

## 📋 О проекте

Startup Engine — это операционная система для pre-seed SaaS стартапов, которая превращает хаотичное управление в осознанное вождение.

## 🏗️ Архитектура

```
startup_engine/
├── app.py              # UI слой (Streamlit)
├── core/               # Ядро системы
├── intelligence/       # AI и аналитика (GigaChat)
├── actions/            # Система действий
├── data/               # Работа с данными (JSON)
├── reports/            # Отчеты
├── utils/              # Утилиты
├── config/             # Конфигурация
├── tests/              # Тесты
├── database/           # SQLite база данных
├── exports/            # Экспортированные отчеты
├── templates/          # Шаблоны
├── uploads/            # Загружаемые файлы
├── requirements.txt    # Зависимости
└── .env                # Переменные окружения
```

## 🚀 Быстрый старт

```bash
# Установка
pip install -r requirements.txt

# Настройка GigaChat
# Отредактируйте .env файл с вашими credentials

# Запуск
streamlit run app.py
```

## 🎯 Ключевые возможности

1. **Главный дашборд** — MRR, CAC, Churn, Runway в реальном времени
2. **Глубинная диагностика** — когортный анализ + AI-комментарии от GigaChat
3. **Планирование** — карта маршрута до следующего раунда
4. **Контроль топлива** — Runway-калькулятор и сценарии
5. **Система действий** — задачи с приоритетами от AI

## 💾 Хранение данных

Все данные хранятся в JSON файлах в директории `data/storage/`:
- `company.json` — данные о компании
- `history.json` — история метрик
- `tasks.json` — задачи

## 🤖 Интеграция с GigaChat

Для работы с реальным API GigaChat:
1. Получите credentials на https://developers.sber.ru
2. Заполните `.env` файл
3. Установите `DEMO_MODE=false`

## 📝 Лицензия

MIT
