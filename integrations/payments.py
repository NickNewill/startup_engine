"""
Модуль интеграции с платежными системами (ДЕМО-РЕЖИМ)
Все платежи симулируются, реальные API не вызываются
"""

import json
import logging
import uuid
from typing import Dict, Optional, List, Any
from datetime import datetime, timedelta
from dataclasses import dataclass, field
import random

from config.settings import Settings

logger = logging.getLogger(__name__)


@dataclass
class PaymentCustomer:
    """Модель клиента для платежей"""
    id: str
    email: str
    name: str
    phone: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class PaymentSubscription:
    """Модель подписки"""
    id: str
    customer_id: str
    plan_id: str
    status: str  # active, canceled, past_due, unpaid, trialing
    current_period_start: datetime
    current_period_end: datetime
    cancel_at_period_end: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class PaymentInvoice:
    """Модель инвойса"""
    id: str
    customer_id: str
    subscription_id: Optional[str]
    amount: float
    currency: str
    status: str  # paid, open, void, uncollectible, pending
    description: str = ""
    paid_at: Optional[datetime] = None
    due_date: Optional[datetime] = None
    invoice_url: Optional[str] = None
    pdf_url: Optional[str] = None
    lines: List[Dict] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class PaymentIntent:
    """Модель платежного намерения"""
    id: str
    amount: float
    currency: str
    status: str  # requires_payment_method, requires_confirmation, processing, succeeded, canceled
    client_secret: str
    payment_method: Optional[str] = None
    payment_url: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)


class DemoPaymentProvider:
    """
    Демо-провайдер платежей
    Все операции симулируются, реальные платежи не производятся
    """
    
    def __init__(self, name: str = "demo"):
        self.name = name
        self.customers: Dict[str, PaymentCustomer] = {}
        self.subscriptions: Dict[str, PaymentSubscription] = {}
        self.invoices: Dict[str, PaymentInvoice] = {}
        self.payment_intents: Dict[str, PaymentIntent] = {}
        logger.info(f"Demo payment provider '{name}' initialized")
    
    def create_customer(self, email: str, name: str, phone: Optional[str] = None) -> PaymentCustomer:
        """Создание демо-клиента"""
        customer_id = f"cus_demo_{uuid.uuid4().hex[:8]}"
        
        customer = PaymentCustomer(
            id=customer_id,
            email=email,
            name=name,
            phone=phone,
            metadata={"demo": True, "provider": self.name}
        )
        
        self.customers[customer_id] = customer
        logger.info(f"Demo customer created: {customer_id} - {email}")
        
        return customer
    
    def get_customer(self, customer_id: str) -> Optional[PaymentCustomer]:
        """Получение демо-клиента"""
        return self.customers.get(customer_id)
    
    def create_subscription(self, customer_id: str, plan_id: str, 
                           trial_days: int = 0) -> Optional[PaymentSubscription]:
        """Создание демо-подписки"""
        if customer_id not in self.customers:
            logger.warning(f"Customer {customer_id} not found")
            return None
        
        subscription_id = f"sub_demo_{uuid.uuid4().hex[:8]}"
        
        now = datetime.now()
        if trial_days > 0:
            # Триальный период
            period_start = now
            period_end = now + timedelta(days=trial_days)
            status = "trialing"
        else:
            period_start = now
            period_end = now + timedelta(days=30)
            status = "active"
        
        subscription = PaymentSubscription(
            id=subscription_id,
            customer_id=customer_id,
            plan_id=plan_id,
            status=status,
            current_period_start=period_start,
            current_period_end=period_end,
            cancel_at_period_end=False,
            metadata={"demo": True, "provider": self.name}
        )
        
        self.subscriptions[subscription_id] = subscription
        logger.info(f"Demo subscription created: {subscription_id} for customer {customer_id}")
        
        return subscription
    
    def get_subscription(self, subscription_id: str) -> Optional[PaymentSubscription]:
        """Получение демо-подписки"""
        return self.subscriptions.get(subscription_id)
    
    def cancel_subscription(self, subscription_id: str, immediate: bool = False) -> bool:
        """Отмена демо-подписки"""
        subscription = self.subscriptions.get(subscription_id)
        if not subscription:
            return False
        
        if immediate:
            subscription.status = "canceled"
        else:
            subscription.cancel_at_period_end = True
        
        logger.info(f"Demo subscription {subscription_id} cancelled (immediate={immediate})")
        return True
    
    def create_payment_intent(self, amount: float, currency: str = "usd",
                             description: str = "", customer_id: Optional[str] = None) -> PaymentIntent:
        """Создание демо-платежного намерения"""
        intent_id = f"pi_demo_{uuid.uuid4().hex[:8]}"
        client_secret = f"{intent_id}_secret_{uuid.uuid4().hex[:16]}"
        
        # Генерируем демо-ссылку на оплату
        payment_url = f"https://demo-payments.startupengine.ru/pay/{intent_id}"
        
        intent = PaymentIntent(
            id=intent_id,
            amount=amount,
            currency=currency,
            status="requires_payment_method",
            client_secret=client_secret,
            payment_url=payment_url,
            metadata={
                "description": description,
                "customer_id": customer_id,
                "demo": True
            }
        )
        
        self.payment_intents[intent_id] = intent
        logger.info(f"Demo payment intent created: {intent_id} for amount {amount} {currency}")
        
        return intent
    
    def confirm_payment_intent(self, intent_id: str) -> Optional[PaymentIntent]:
        """Подтверждение демо-платежа"""
        intent = self.payment_intents.get(intent_id)
        if not intent:
            return None
        
        # В демо-режиме всегда успешно
        intent.status = "succeeded"
        
        # Создаем инвойс
        invoice = self.create_invoice(
            customer_id=intent.metadata.get('customer_id', 'demo_customer'),
            amount=intent.amount,
            currency=intent.currency,
            description=intent.metadata.get('description', ''),
            paid=True
        )
        
        logger.info(f"Demo payment confirmed: {intent_id}")
        
        return intent
    
    def get_payment_intent(self, intent_id: str) -> Optional[PaymentIntent]:
        """Получение демо-платежного намерения"""
        return self.payment_intents.get(intent_id)
    
    def create_invoice(self, customer_id: str, amount: float, currency: str = "usd",
                      description: str = "", paid: bool = False) -> PaymentInvoice:
        """Создание демо-инвойса"""
        invoice_id = f"in_demo_{uuid.uuid4().hex[:8]}"
        
        now = datetime.now()
        
        # Генерируем демо-ссылки
        invoice_url = f"https://demo-payments.startupengine.ru/invoice/{invoice_id}"
        pdf_url = f"https://demo-payments.startupengine.ru/invoice/{invoice_id}/pdf"
        
        invoice = PaymentInvoice(
            id=invoice_id,
            customer_id=customer_id,
            subscription_id=None,
            amount=amount,
            currency=currency,
            status="paid" if paid else "open",
            description=description,
            paid_at=now if paid else None,
            due_date=now + timedelta(days=7) if not paid else None,
            invoice_url=invoice_url,
            pdf_url=pdf_url,
            lines=[
                {
                    "description": description or "Payment",
                    "amount": amount,
                    "quantity": 1
                }
            ],
            metadata={"demo": True, "provider": self.name},
            created_at=now
        )
        
        self.invoices[invoice_id] = invoice
        logger.info(f"Demo invoice created: {invoice_id} for amount {amount} {currency}")
        
        return invoice
    
    def get_invoice(self, invoice_id: str) -> Optional[PaymentInvoice]:
        """Получение демо-инвойса"""
        return self.invoices.get(invoice_id)
    
    def list_invoices(self, customer_id: str, limit: int = 10) -> List[PaymentInvoice]:
        """Список инвойсов клиента"""
        invoices = [inv for inv in self.invoices.values() if inv.customer_id == customer_id]
        return sorted(invoices, key=lambda x: x.created_at, reverse=True)[:limit]
    
    def pay_invoice(self, invoice_id: str) -> bool:
        """Оплата демо-инвойса"""
        invoice = self.invoices.get(invoice_id)
        if not invoice or invoice.status == "paid":
            return False
        
        invoice.status = "paid"
        invoice.paid_at = datetime.now()
        
        logger.info(f"Demo invoice {invoice_id} paid")
        
        return True
    
    def process_webhook(self, payload: Dict) -> Dict:
        """Обработка демо-вебхука"""
        event_type = payload.get('type', 'unknown')
        logger.info(f"Demo webhook received: {event_type}")
        
        # Имитируем обработку вебхука
        return {
            'received': True,
            'event_type': event_type,
            'processed_at': datetime.now().isoformat(),
            'demo': True
        }
    
    def generate_test_payment_data(self) -> Dict:
        """Генерация тестовых данных для оплаты"""
        return {
            'card_number': '4242 4242 4242 4242',
            'expiry': '12/25',
            'cvc': '123',
            'test_mode': True,
            'message': 'Это тестовые данные. Реальные платежи не производятся.'
        }


class DemoPaymentManager:
    """
    Менеджер демо-платежных систем
    Все операции симулируются для тестирования
    """
    
    def __init__(self):
        self.settings = Settings()
        self.demo_mode = self.settings.DEMO_MODE
        self.providers = {}
        self._init_providers()
        logger.info(f"Demo Payment Manager initialized (demo_mode={self.demo_mode})")
    
    def _init_providers(self):
        """Инициализация демо-провайдеров"""
        # Всегда доступен демо-провайдер
        self.providers['demo'] = DemoPaymentProvider('demo')
        
        # Симулируем другие провайдеры для демо
        self.providers['stripe'] = DemoPaymentProvider('stripe_demo')
        self.providers['yookassa'] = DemoPaymentProvider('yookassa_demo')
        self.providers['tinkoff'] = DemoPaymentProvider('tinkoff_demo')
    
    def get_provider(self, name: str = "demo") -> DemoPaymentProvider:
        """Получение провайдера по имени"""
        return self.providers.get(name, self.providers['demo'])
    
    def get_available_providers(self) -> List[Dict]:
        """Список доступных провайдеров с описанием"""
        return [
            {
                'id': 'demo',
                'name': 'Демо-платежи',
                'description': 'Тестовый режим, реальные платежи не производятся',
                'icon': '🧪',
                'enabled': True
            },
            {
                'id': 'stripe',
                'name': 'Stripe (демо)',
                'description': 'Международные платежи в тестовом режиме',
                'icon': '💳',
                'enabled': True
            },
            {
                'id': 'yookassa',
                'name': 'ЮKassa (демо)',
                'description': 'Российские платежи в тестовом режиме',
                'icon': '🇷🇺',
                'enabled': True
            },
            {
                'id': 'tinkoff',
                'name': 'Тинькофф (демо)',
                'description': 'Платежи через Тинькофф в тестовом режиме',
                'icon': '🏦',
                'enabled': True
            }
        ]
    
    def create_payment(self, provider_name: str, amount: float, 
                      description: str, customer_data: Dict) -> Dict:
        """
        Создание демо-платежа
        
        Args:
            provider_name: Имя провайдера
            amount: Сумма
            description: Описание
            customer_data: Данные клиента
        
        Returns:
            Детали платежа
        """
        provider = self.get_provider(provider_name)
        
        # Создаем или получаем клиента
        email = customer_data.get('email', 'demo@example.com')
        name = customer_data.get('name', 'Demo User')
        phone = customer_data.get('phone')
        
        # Ищем существующего клиента или создаем нового
        customer = None
        for c in provider.customers.values():
            if c.email == email:
                customer = c
                break
        
        if not customer:
            customer = provider.create_customer(email, name, phone)
        
        # Создаем платежное намерение
        intent = provider.create_payment_intent(
            amount=amount,
            currency=customer_data.get('currency', 'usd'),
            description=description,
            customer_id=customer.id
        )
        
        # Генерируем тестовые данные карты
        test_data = provider.generate_test_payment_data()
        
        # Возвращаем результат
        return {
            'success': True,
            'provider': provider_name,
            'demo_mode': True,
            'payment_intent': {
                'id': intent.id,
                'amount': intent.amount,
                'currency': intent.currency,
                'status': intent.status,
                'client_secret': intent.client_secret,
                'payment_url': intent.payment_url,
                'created_at': intent.created_at.isoformat()
            },
            'customer': {
                'id': customer.id,
                'email': customer.email,
                'name': customer.name
            },
            'test_data': test_data,
            'message': '🧪 ДЕМО-РЕЖИМ: Реальные платежи не производятся. Используйте тестовые данные карты.'
        }
    
    def create_subscription(self, provider_name: str, plan_id: str,
                           customer_data: Dict, trial_days: int = 0) -> Dict:
        """
        Создание демо-подписки
        
        Args:
            provider_name: Имя провайдера
            plan_id: ID плана
            customer_data: Данные клиента
            trial_days: Дней триала
        
        Returns:
            Детали подписки
        """
        provider = self.get_provider(provider_name)
        
        # Создаем клиента
        customer = provider.create_customer(
            email=customer_data.get('email', 'demo@example.com'),
            name=customer_data.get('name', 'Demo User'),
            phone=customer_data.get('phone')
        )
        
        # Создаем подписку
        subscription = provider.create_subscription(
            customer_id=customer.id,
            plan_id=plan_id,
            trial_days=trial_days
        )
        
        return {
            'success': True,
            'provider': provider_name,
            'demo_mode': True,
            'subscription': {
                'id': subscription.id,
                'status': subscription.status,
                'current_period_start': subscription.current_period_start.isoformat(),
                'current_period_end': subscription.current_period_end.isoformat(),
                'trial': trial_days > 0,
                'trial_days': trial_days
            },
            'customer': {
                'id': customer.id,
                'email': customer.email,
                'name': customer.name
            },
            'message': '🧪 ДЕМО-РЕЖИМ: Подписка создана в тестовом режиме.'
        }
    
    def get_payment_status(self, provider_name: str, payment_id: str) -> Dict:
        """Получение статуса платежа"""
        provider = self.get_provider(provider_name)
        
        # Ищем среди payment intents
        intent = provider.get_payment_intent(payment_id)
        if intent:
            return {
                'found': True,
                'type': 'payment_intent',
                'id': intent.id,
                'amount': intent.amount,
                'currency': intent.currency,
                'status': intent.status,
                'created_at': intent.created_at.isoformat()
            }
        
        # Ищем среди инвойсов
        invoice = provider.get_invoice(payment_id)
        if invoice:
            return {
                'found': True,
                'type': 'invoice',
                'id': invoice.id,
                'amount': invoice.amount,
                'currency': invoice.currency,
                'status': invoice.status,
                'paid_at': invoice.paid_at.isoformat() if invoice.paid_at else None,
                'invoice_url': invoice.invoice_url
            }
        
        return {
            'found': False,
            'message': f'Платеж {payment_id} не найден'
        }
    
    def get_invoice(self, provider_name: str, invoice_id: str) -> Optional[Dict]:
        """Получение инвойса"""
        provider = self.get_provider(provider_name)
        invoice = provider.get_invoice(invoice_id)
        
        if invoice:
            return {
                'id': invoice.id,
                'customer_id': invoice.customer_id,
                'amount': invoice.amount,
                'currency': invoice.currency,
                'status': invoice.status,
                'description': invoice.description,
                'invoice_url': invoice.invoice_url,
                'pdf_url': invoice.pdf_url,
                'created_at': invoice.created_at.isoformat(),
                'paid_at': invoice.paid_at.isoformat() if invoice.paid_at else None
            }
        
        return None
    
    def list_invoices(self, provider_name: str, customer_email: str, limit: int = 10) -> List[Dict]:
        """Список инвойсов клиента"""
        provider = self.get_provider(provider_name)
        
        # Находим customer по email
        customer = None
        for c in provider.customers.values():
            if c.email == customer_email:
                customer = c
                break
        
        if not customer:
            return []
        
        invoices = provider.list_invoices(customer.id, limit)
        
        return [
            {
                'id': inv.id,
                'amount': inv.amount,
                'currency': inv.currency,
                'status': inv.status,
                'description': inv.description,
                'invoice_url': inv.invoice_url,
                'created_at': inv.created_at.isoformat(),
                'paid_at': inv.paid_at.isoformat() if inv.paid_at else None
            }
            for inv in invoices
        ]
    
    def pay_invoice(self, provider_name: str, invoice_id: str) -> Dict:
        """Оплата инвойса"""
        provider = self.get_provider(provider_name)
        
        if provider.pay_invoice(invoice_id):
            return {
                'success': True,
                'invoice_id': invoice_id,
                'message': '🧪 ДЕМО-РЕЖИМ: Инвойс отмечен как оплаченный'
            }
        
        return {
            'success': False,
            'message': 'Не удалось оплатить инвойс'
        }
    
    def process_webhook(self, provider_name: str, payload: Dict) -> Dict:
        """Обработка вебхука"""
        provider = self.get_provider(provider_name)
        return provider.process_webhook(payload)


# Создаем глобальный экземпляр демо-менеджера
payment_manager = DemoPaymentManager()


def create_demo_payment(amount: float = 100.0, description: str = "Тестовый платеж") -> Dict:
    """Упрощенная функция для создания демо-платежа"""
    return payment_manager.create_payment(
        provider_name="demo",
        amount=amount,
        description=description,
        customer_data={
            'email': 'demo@example.com',
            'name': 'Демо-пользователь'
        }
    )


def get_demo_payment_status(payment_id: str) -> Dict:
    """Упрощенная функция для проверки статуса"""
    return payment_manager.get_payment_status("demo", payment_id)