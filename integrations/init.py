"""
Модуль интеграций с внешними сервисами (демо-версия)
"""

from .payments import (
    DemoPaymentProvider,
    DemoPaymentManager,
    payment_manager,
    PaymentCustomer,
    PaymentSubscription,
    PaymentInvoice,
    PaymentIntent,
    create_demo_payment,
    get_demo_payment_status
)

__all__ = [
    'DemoPaymentProvider',
    'DemoPaymentManager',
    'payment_manager',
    'PaymentCustomer',
    'PaymentSubscription',
    'PaymentInvoice',
    'PaymentIntent',
    'create_demo_payment',
    'get_demo_payment_status'
]