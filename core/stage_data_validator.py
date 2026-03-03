"""
Валидатор данных для разных стадий стартапа
Проверяет, что введенные данные соответствуют требованиям стадии
"""

import json
from typing import Dict, List, Any, Optional
from datetime import datetime


class StageDataValidator:
    """Валидатор данных для разных стадий стартапа"""
    
    # Схемы данных для каждой стадии
    STAGE_SCHEMAS = {
        "idea": {
            "required_fields": ["product", "market_hypothesis", "marketing_budget"],
            "product": {
                "name": {"type": str, "required": True},
                "price": {"type": (int, float), "min": 0, "required": True},
                "payment_type": {"type": str, "allowed": ["one_time", "subscription_month", "subscription_year"], "required": True},
                "cost_price": {"type": (int, float), "min": 0, "required": True}
            },
            "market_hypothesis": {
                "customer_lifetime_months": {"type": (int, float), "min": 1, "required": True},
                "purchase_frequency_per_year": {"type": (int, float), "min": 0.1, "required": True},
                "expected_conversion_rate": {"type": (int, float), "min": 0, "max": 100, "required": True}
            },
            "marketing_budget": {
                "planned_cac": {"type": (int, float), "min": 0, "required": True}
            }
        },
        
        "pre_seed": {
            "required_fields": ["sales_fact", "leads_fact", "marketing_fact"],
            "sales_fact": {
                "total_customers": {"type": int, "min": 0, "required": True},
                "total_revenue": {"type": (int, float), "min": 0, "required": True},
                "average_check": {"type": (int, float), "min": 0, "required": True},
                "cost_price_fact": {"type": (int, float), "min": 0, "required": True}
            },
            "leads_fact": {
                "total_leads": {"type": int, "min": 0, "required": True}
            },
            "marketing_fact": {
                "total_ad_spent": {"type": (int, float), "min": 0, "required": True},
                "channels": {"type": list, "required": True}
            }
        },
        
        "seed": {
            "required_fields": ["mrr", "customers", "retention_data", "costs"],
            "mrr": {
                "current_mrr": {"type": (int, float), "min": 0, "required": True}
            },
            "customers": {
                "total_paying_customers": {"type": int, "min": 0, "required": True},
                "new_customers_last_month": {"type": int, "min": 0, "required": True},
                "lost_customers_last_month": {"type": int, "min": 0, "required": True}
            },
            "retention_data": {
                "have_cohort_data": {"type": bool, "required": True}
            },
            "costs": {
                "variable_costs_per_customer": {"type": (int, float), "min": 0, "required": True},
                "fixed_costs_monthly": {"type": (int, float), "min": 0, "required": True}
            }
        },
        
        "series_a": {
            "required_fields": ["integrations", "funnel_data", "gross_margin", "by_channel_data"],
            "integrations": {
                "has_tracking_pixels": {"type": bool, "required": True}
            },
            "funnel_data": {
                "visitors": {"type": int, "min": 0, "required": True},
                "leads": {"type": int, "min": 0, "required": True},
                "paying_customers": {"type": int, "min": 0, "required": True}
            },
            "gross_margin": {
                "percentage": {"type": (int, float), "min": 0, "max": 100, "required": True}
            }
        },
        
        "series_b": {
            "required_fields": ["segmentation", "unit_costs_detailed"],
            "segmentation": {
                "b2b": {"type": dict},
                "b2c": {"type": dict}
            }
        },
        
        "series_c": {
            "required_fields": ["predictive_models", "long_term_data", "business_lines"],
            "predictive_models": {
                "has_ltv_prediction_model": {"type": bool, "required": True}
            }
        },
        
        "series_d": {
            "required_fields": ["audit", "historical_data", "npv_calculation", "valuation_metrics"],
            "audit": {
                "financial_audit": {"type": bool, "required": True}
            },
            "npv_calculation": {
                "discount_rate": {"type": (int, float), "min": 0, "required": True}
            }
        }
    }
    
    @classmethod
    def validate_stage_data(cls, stage: str, data: Dict) -> List[str]:
        """
        Валидация данных для конкретной стадии
        
        Args:
            stage: Стадия стартапа
            data: Данные для валидации
            
        Returns:
            Список ошибок валидации
        """
        errors = []
        
        if stage not in cls.STAGE_SCHEMAS:
            errors.append(f"Неизвестная стадия: {stage}")
            return errors
        
        schema = cls.STAGE_SCHEMAS[stage]
        
        # Проверка обязательных полей
        for field in schema.get("required_fields", []):
            if field not in data:
                errors.append(f"Отсутствует обязательное поле: {field}")
        
        # Валидация структуры данных
        for field_name, field_schema in schema.items():
            if field_name == "required_fields":
                continue
                
            if field_name in data:
                field_errors = cls._validate_field(data[field_name], field_schema, field_name)
                errors.extend(field_errors)
        
        return errors
    
    @classmethod
    def _validate_field(cls, value: Any, schema: Dict, path: str) -> List[str]:
        """Валидация отдельного поля"""
        errors = []
        
        # Проверка типа
        if "type" in schema:
            expected_type = schema["type"]
            if not isinstance(value, expected_type):
                errors.append(f"{path}: ожидается тип {expected_type.__name__}, получен {type(value).__name__}")
                return errors
        
        # Проверка допустимых значений
        if "allowed" in schema and value not in schema["allowed"]:
            errors.append(f"{path}: значение должно быть одним из {schema['allowed']}")
        
        # Проверка минимального значения
        if "min" in schema and isinstance(value, (int, float)):
            if value < schema["min"]:
                errors.append(f"{path}: значение должно быть >= {schema['min']}")
        
        # Проверка максимального значения
        if "max" in schema and isinstance(value, (int, float)):
            if value > schema["max"]:
                errors.append(f"{path}: значение должно быть <= {schema['max']}")
        
        # Рекурсивная валидация для словарей
        if isinstance(value, dict):
            for sub_key, sub_schema in schema.items():
                if sub_key in ["type", "required", "min", "max", "allowed"]:
                    continue
                if sub_key in value:
                    sub_errors = cls._validate_field(value[sub_key], sub_schema, f"{path}.{sub_key}")
                    errors.extend(sub_errors)
        
        # Валидация списков
        if isinstance(value, list) and "item_schema" in schema:
            for i, item in enumerate(value):
                if isinstance(item, dict):
                    item_errors = cls._validate_field(item, schema["item_schema"], f"{path}[{i}]")
                    errors.extend(item_errors)
        
        return errors
    
    @classmethod
    def get_stage_form_schema(cls, stage: str) -> Dict:
        """Получение схемы формы для стадии"""
        if stage not in cls.STAGE_SCHEMAS:
            return {}
        
        schema = cls.STAGE_SCHEMAS[stage]
        form_schema = []
        
        for field_name, field_schema in schema.items():
            if field_name == "required_fields":
                continue
            
            form_schema.append({
                "name": field_name,
                "fields": cls._extract_form_fields(field_schema, field_name)
            })
        
        return {"stage": stage, "form": form_schema}
    
    @classmethod
    def _extract_form_fields(cls, schema: Dict, prefix: str) -> List[Dict]:
        """Извлечение полей для формы из схемы"""
        fields = []
        
        for key, rules in schema.items():
            if key in ["type", "required", "min", "max", "allowed"]:
                continue
            
            if isinstance(rules, dict) and "type" in rules:
                # Это листовое поле
                field_type = "number" if rules["type"] in [int, float] else "text" if rules["type"] == str else "checkbox" if rules["type"] == bool else "select"
                
                field = {
                    "name": f"{prefix}.{key}",
                    "label": key.replace("_", " ").title(),
                    "type": field_type,
                    "required": rules.get("required", False)
                }
                
                if "min" in rules:
                    field["min"] = rules["min"]
                if "max" in rules:
                    field["max"] = rules["max"]
                if "allowed" in rules:
                    field["options"] = rules["allowed"]
                
                fields.append(field)
            else:
                # Рекурсивно обрабатываем вложенные объекты
                sub_fields = cls._extract_form_fields(rules, f"{prefix}.{key}")
                fields.extend(sub_fields)
        
        return fields


class StageMetricsCalculator:
    """Калькулятор метрик для разных стадий"""
    
    @staticmethod
    def calculate_idea_metrics(data: Dict) -> Dict:
        """Расчет метрик для стадии идеи"""
        product = data.get("product", {})
        market = data.get("market_hypothesis", {})
        marketing = data.get("marketing_budget", {})
        
        price = product.get("price", 0)
        cost_price = product.get("cost_price", 0)
        margin = price - cost_price
        margin_percent = (margin / price * 100) if price > 0 else 0
        
        customer_lifetime = market.get("customer_lifetime_months", 0)
        purchase_freq = market.get("purchase_frequency_per_year", 0)
        
        # LTV = Маржинальность * (LTV_месяцев / (12 / Частота_покупок))
        if purchase_freq > 0:
            purchases_in_lifetime = (customer_lifetime / 12) * purchase_freq
            ltv_projected = margin * purchases_in_lifetime
        else:
            ltv_projected = margin * (customer_lifetime / 12) if customer_lifetime > 0 else 0
        
        planned_cac = marketing.get("planned_cac", 0)
        max_allowed_cac = ltv_projected / 3 if ltv_projected > 0 else 0
        
        return {
            "margin": round(margin, 2),
            "margin_percent": round(margin_percent, 1),
            "ltv_projected": round(ltv_projected, 2),
            "max_allowed_cac": round(max_allowed_cac, 2),
            "cac_ratio": round(ltv_projected / max_allowed_cac if max_allowed_cac > 0 else 0, 2),
            "payback_months": round(planned_cac / margin if margin > 0 else 0, 1)
        }
    
    @staticmethod
    def calculate_pre_seed_metrics(data: Dict) -> Dict:
        """Расчет метрик для pre-seed стадии"""
        sales = data.get("sales_fact", {})
        leads = data.get("leads_fact", {})
        marketing = data.get("marketing_fact", {})
        
        total_customers = sales.get("total_customers", 0)
        total_revenue = sales.get("total_revenue", 0)
        avg_check = sales.get("average_check", 0)
        cost_price = sales.get("cost_price_fact", 0)
        margin = avg_check - cost_price
        margin_percent = (margin / avg_check * 100) if avg_check > 0 else 0
        
        total_leads = leads.get("total_leads", 0)
        cr = (total_customers / total_leads * 100) if total_leads > 0 else 0
        
        total_ad_spent = marketing.get("total_ad_spent", 0)
        cac_overall = total_ad_spent / total_customers if total_customers > 0 else 0
        
        # CAC по каналам
        cac_by_channel = {}
        channels = marketing.get("channels", [])
        for channel in channels:
            name = channel.get("name", "unknown")
            customers = channel.get("customers", 0)
            spent = channel.get("spent", 0)
            channel_cac = spent / customers if customers > 0 else 0
            cac_by_channel[name] = {
                "cac": round(channel_cac, 2),
                "customers": customers,
                "spent": spent
            }
        
        # LTV (предварительный)
        ltv_estimated = margin if margin > 0 else 0
        
        payback_period = cac_overall / margin if margin > 0 else 0
        
        return {
            "margin": round(margin, 2),
            "margin_percent": round(margin_percent, 1),
            "cr": round(cr, 1),
            "cac_overall": round(cac_overall, 2),
            "cac_by_channel": cac_by_channel,
            "ltv_estimated": round(ltv_estimated, 2),
            "ltv_cac_ratio": round(ltv_estimated / cac_overall if cac_overall > 0 else 0, 2),
            "payback_period": round(payback_period, 1)
        }
    
    @staticmethod
    def calculate_seed_metrics(data: Dict) -> Dict:
        """Расчет метрик для seed стадии"""
        mrr_data = data.get("mrr", {})
        customers_data = data.get("customers", {})
        costs_data = data.get("costs", {})
        
        current_mrr = mrr_data.get("current_mrr", 0)
        total_customers = customers_data.get("total_paying_customers", 0)
        new_customers = customers_data.get("new_customers_last_month", 0)
        lost_customers = customers_data.get("lost_customers_last_month", 0)
        
        # ARPU
        arpu = current_mrr / total_customers if total_customers > 0 else 0
        
        # Churn
        churn_rate = lost_customers / total_customers if total_customers > 0 else 0
        
        # Переменные затраты
        var_cost_per_customer = costs_data.get("variable_costs_per_customer", 0)
        contribution = arpu - var_cost_per_customer
        
        # LTV
        ltv_actual = contribution / churn_rate if churn_rate > 0 else contribution * 36  # если churn нет, предполагаем 3 года
        
        # Рост
        growth_rate = new_customers / total_customers if total_customers > 0 else 0
        
        return {
            "arpu": round(arpu, 2),
            "churn_rate": round(churn_rate * 100, 1),
            "ltv_actual": round(ltv_actual, 2),
            "growth_rate": round(growth_rate * 100, 1),
            "contribution_margin": round(contribution, 2)
        }
    
    @staticmethod
    def calculate_series_a_metrics(data: Dict) -> Dict:
        """Расчет метрик для Series A"""
        funnel = data.get("funnel_data", {})
        margin_data = data.get("gross_margin", {})
        
        visitors = funnel.get("visitors", 0)
        leads = funnel.get("leads", 0)
        customers = funnel.get("paying_customers", 0)
        
        # Конверсии
        visitor_to_lead = (leads / visitors * 100) if visitors > 0 else 0
        lead_to_customer = (customers / leads * 100) if leads > 0 > 0 else 0
        overall_conversion = (customers / visitors * 100) if visitors > 0 else 0
        
        # CPA по этапам
        marketing_spent = sum([c.get("spent", 0) for c in data.get("by_channel_data", [])])
        cpa = marketing_spent / customers if customers > 0 else 0
        cpp_visitor = marketing_spent / visitors if visitors > 0 else 0
        
        gross_margin = margin_data.get("percentage", 0)
        
        return {
            "visitor_to_lead": round(visitor_to_lead, 1),
            "lead_to_customer": round(lead_to_customer, 1),
            "overall_conversion": round(overall_conversion, 1),
            "cpa": round(cpa, 2),
            "cpp_visitor": round(cpp_visitor, 2),
            "gross_margin": round(gross_margin, 1)
        }
    
    @staticmethod
    def calculate_by_stage(stage: str, data: Dict) -> Dict:
        """Расчет метрик в зависимости от стадии"""
        calculators = {
            "idea": StageMetricsCalculator.calculate_idea_metrics,
            "pre_seed": StageMetricsCalculator.calculate_pre_seed_metrics,
            "seed": StageMetricsCalculator.calculate_seed_metrics,
            "series_a": StageMetricsCalculator.calculate_series_a_metrics,
            # Добавить для других стадий по необходимости
        }
        
        calculator = calculators.get(stage)
        if calculator:
            return calculator(data)
        
        return {}