from abc import ABC, abstractmethod
from datetime import date


class Promotion(ABC):
    type_name = ""

    def __init__(self, min_sum=0, is_active=True, valid_until=None):
        self.min_sum = min_sum
        self.is_active = is_active
        self.valid_until = valid_until

    def is_applicable(self, items_price):
        if not self.is_active:
            return False
        if self.valid_until is not None and date.today().isoformat() > self.valid_until:
            return False
        return items_price >= self.min_sum

    @abstractmethod
    def apply(self, items_price, delivery_cost):
        pass

    def get_cashback(self, items_price):
        return 0

    def set_value(self, value):
        pass

    def describe(self):
        text = str(self)
        if self.min_sum > 0:
            text += " от " + str(self.min_sum)
        if self.valid_until is not None:
            text += " до " + self.valid_until
        if not self.is_active:
            text += " (выключена)"
        return text


class PercentPromotion(Promotion):
    type_name = "percent"

    def __init__(self, percent=10, min_sum=0, is_active=True, valid_until=None):
        super().__init__(min_sum, is_active, valid_until)
        self.percent = percent

    def set_value(self, value):
        if value <= 0 or value > 100:
            raise ValueError("Процент скидки должен быть от 1 до 100")
        self.percent = value

    def apply(self, items_price, delivery_cost):
        return items_price * (100 - self.percent) / 100, delivery_cost

    def __str__(self):
        return "скидка " + str(self.percent) + "%"


class CashbackPromotion(Promotion):
    type_name = "cashback"

    def __init__(self, rate=5, min_sum=0, is_active=True, valid_until=None):
        super().__init__(min_sum, is_active, valid_until)
        self.rate = rate

    def set_value(self, value):
        if value <= 0 or value > 100:
            raise ValueError("Процент кэшбэка должен быть от 1 до 100")
        self.rate = value

    def apply(self, items_price, delivery_cost):
        return items_price, delivery_cost

    def get_cashback(self, items_price):
        return round(items_price * self.rate / 100, 2)

    def __str__(self):
        return "кэшбэк " + str(self.rate) + "%"


class FreeDeliveryPromotion(Promotion):
    type_name = "free_delivery"

    def apply(self, items_price, delivery_cost):
        return items_price, 0

    def __str__(self):
        return "бесплатная доставка"
