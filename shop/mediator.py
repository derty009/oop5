from shop.loggers import NullLogger
from shop.memento import (
    DiscountData,
    OrderData,
    OrderItemData,
    ProductData,
    ShopMemento,
    ShopSettingsData,
    WarehouseStockData,
)
from shop.orders import Order, OrderItem, OrderManager, OrderStatus
from shop.promotions import CashbackPromotion, FreeDeliveryPromotion, PercentPromotion
from shop.settings import ShopSettings
from shop.storage import ValidationError


class ShopMediator:
    promotion_types = {
        "percent": PercentPromotion,
        "cashback": CashbackPromotion,
        "free_delivery": FreeDeliveryPromotion,
    }

    def __init__(self, warehouses, factory, order_manager, delivery_service, payment_system,
                 promotions, price_manager, settings=None, logger=None):
        self.warehouses = {}
        for warehouse in warehouses:
            self.warehouses[warehouse.id] = warehouse
            warehouse.set_mediator(self)
        self.factory = factory
        self.order_manager = order_manager
        self.delivery_service = delivery_service
        self.payment_system = payment_system
        self.promotions = promotions
        self.price_manager = price_manager
        if settings is None:
            settings = ShopSettings()
        self.settings = settings
        self.order_manager.max_active_orders = settings.max_active_orders
        if logger is None:
            logger = NullLogger()
        self.logger = logger
        self.observers = []
        order_manager.set_mediator(self)
        delivery_service.set_mediator(self)
        payment_system.set_mediator(self)

    def subscribe(self, observer):
        if observer not in self.observers:
            self.observers.append(observer)

    def unsubscribe(self, observer):
        if observer in self.observers:
            self.observers.remove(observer)

    def notify_observers(self, event):
        for observer in list(self.observers):
            observer(event)

    def notify_product_added(self, warehouse, product):
        self.logger.info("MEDIATOR", "товар " + product.name + " доступен для заказов")

    def notify_order_created(self, order):
        self.logger.info("MEDIATOR", "склад зарезервировал товары для заказа #" + str(order.id))

    def notify_payment_confirmed(self, order):
        self.logger.info("MEDIATOR", "платежная система приняла " + str(order.total_price)
                         + " за заказ #" + str(order.id))

    def notify_order_shipped(self, order):
        self.logger.info("MEDIATOR", "заказ #" + str(order.id) + " передан в доставку")

    def notify_product_moved(self, product, source, target):
        self.logger.info("WAREHOUSE", "Перемещение " + product.name + ": склад " + source.name
                         + " -> склад " + target.name)

    def get_warehouse(self, warehouse_id):
        if warehouse_id not in self.warehouses:
            raise ValueError("Склад " + str(warehouse_id) + " не найден")
        return self.warehouses[warehouse_id]

    def find_product(self, product_ref):
        for warehouse in self.warehouses.values():
            if isinstance(product_ref, int):
                product = warehouse.find_by_id(product_ref)
            else:
                product = warehouse.find_by_name(product_ref)
            if product is not None:
                return warehouse, product
        raise ValueError("Товар " + str(product_ref) + " не найден")

    def check_load_limit(self, warehouse):
        if warehouse.is_full() or warehouse.get_load() >= self.settings.warehouse_load_limit:
            raise ValueError("Склад " + warehouse.name + " загружен на " + str(warehouse.get_load())
                             + "%, лимит " + str(self.settings.warehouse_load_limit) + "%")

    def add_product(self, product_type, name, price, quantity, warehouse_id=1):
        warehouse = self.get_warehouse(warehouse_id)
        self.check_load_limit(warehouse)
        product = self.factory.create_product(product_type, name, price, quantity)
        warehouse.add_product(product)
        return product

    def restore_product(self, product, warehouse_id):
        self.get_warehouse(warehouse_id).add_product(product)

    def change_price(self, product_ref, new_price):
        warehouse, product = self.find_product(product_ref)
        old_price = self.price_manager.change_price(warehouse, product, new_price)
        return product, old_price

    def change_quantity(self, product_id, delta):
        warehouse, product = self.find_product(product_id)
        return warehouse.change_quantity(product_id, delta)

    def move_product(self, product_id, warehouse_id):
        source, product = self.find_product(product_id)
        target = self.get_warehouse(warehouse_id)
        if source is target:
            raise ValueError("Товар #" + str(product_id) + " уже на складе " + target.name)
        self.check_load_limit(target)
        source.remove_product(product_id)
        target.add_product(product)
        self.notify_product_moved(product, source, target)
        return source

    def remove_product(self, product_id):
        warehouse, product = self.find_product(product_id)
        warehouse.remove_product(product_id)
        return warehouse, product

    def get_promotion(self, promotion_type):
        for promotion in self.promotions:
            if promotion.type_name == promotion_type:
                return promotion
        raise ValueError("Нет акции " + promotion_type + ". Доступны: "
                         + ", ".join(ShopMediator.promotion_types))

    def activate_discount(self, promotion_type, value=None):
        promotion = self.get_promotion(promotion_type)
        if value is not None:
            promotion.set_value(value)
        promotion.is_active = True
        return promotion

    def deactivate_discount(self, promotion_type):
        promotion = self.get_promotion(promotion_type)
        promotion.is_active = False
        return promotion

    def create_order(self, customer, item_refs, delivery_type=None):
        if delivery_type is None:
            delivery_type = self.settings.default_delivery_type
        self.order_manager.check_limit(customer)

        counts = {}
        for product_id, quantity in item_refs:
            counts[product_id] = counts.get(product_id, 0) + quantity

        items = []
        weight = 0
        items_price = 0
        for product_id in counts:
            warehouse, product = self.find_product(product_id)
            if product.quantity < counts[product_id]:
                raise ValueError("Недостаточно товара " + product.name + " (запрошено "
                                 + str(counts[product_id]) + ", доступно "
                                 + str(product.quantity) + ")")
            items.append(OrderItem(product.id, product.name, product.price,
                                   counts[product_id], product.weight))
            weight += product.weight * counts[product_id]
            items_price += product.price * counts[product_id]

        weight = round(weight, 2)
        delivery_cost = self.delivery_service.calculate_cost(delivery_type, weight)
        applied = []
        cashback = 0
        for promotion in self.promotions:
            if promotion.is_applicable(items_price):
                cashback += promotion.get_cashback(items_price)
                items_price, delivery_cost = promotion.apply(items_price, delivery_cost)
                applied.append(str(promotion))

        for item in items:
            warehouse, product = self.find_product(item.product_id)
            warehouse.reserve(item.product_id, item.quantity)

        total = round(items_price + delivery_cost, 2)
        return self.order_manager.create_order(customer, items, delivery_type, delivery_cost, total,
                                               applied, round(cashback, 2))

    def cancel_order(self, order_id):
        order = self.order_manager.cancel_order(order_id)
        for item in order.items:
            for warehouse in self.warehouses.values():
                if warehouse.find_by_id(item.product_id) is not None:
                    warehouse.release(item.product_id, item.quantity)
        refund = self.payment_system.refund(order_id)
        return order, refund

    def confirm_payment(self, order_id):
        order = self.order_manager.check_can_pay(order_id)
        self.payment_system.process_payment(order_id, order.total_price)
        return self.order_manager.confirm_payment(order_id)

    def ship_order(self, order_id):
        order = self.order_manager.check_can_ship(order_id)
        self.delivery_service.check_delivery(order.delivery_type, order.get_total_weight())
        info = self.delivery_service.schedule_delivery(order)
        self.order_manager.ship_order(order_id)
        return order, info

    def get_statistics(self):
        stats = self.order_manager.get_statistics()
        stats["balance"] = self.payment_system.check_balance()
        stats["vat"] = round(stats["turnover"] * self.settings.vat_rate
                             / (100 + self.settings.vat_rate), 2)
        loads = []
        for warehouse in self.warehouses.values():
            loads.append(warehouse.name + " " + str(warehouse.get_load()) + "%")
        stats["loads"] = loads
        active = []
        for promotion in self.promotions:
            if promotion.is_active:
                active.append(promotion.describe())
        if len(active) == 0:
            stats["discounts"] = "нет"
        else:
            stats["discounts"] = "; ".join(active)
        return stats

    def list_products(self):
        return list(self.warehouses.values())

    def list_orders(self):
        return self.order_manager.get_active_orders()

    def get_settings(self):
        promotions = []
        for promotion in self.promotions:
            promotions.append(promotion.describe())
        return {
            "limit": self.settings.max_active_orders,
            "load_limit": self.settings.warehouse_load_limit,
            "default_delivery": self.settings.default_delivery_type,
            "region": self.settings.region,
            "vat_rate": self.settings.vat_rate,
            "deliveries": self.delivery_service.get_description(),
            "promotions": promotions,
        }

    def create_memento(self):
        products = []
        stock = []
        for warehouse in self.warehouses.values():
            for product in warehouse.products.values():
                characteristics = tuple(sorted(product.characteristics.items()))
                products.append(ProductData(product.id, product.get_type(), product.name,
                                            product.category, product.price, product.weight,
                                            product.manufacturer, characteristics))
                stock.append(WarehouseStockData(warehouse.id, product.id, product.quantity))

        orders = []
        for order in self.order_manager.orders.values():
            items = []
            for item in order.items:
                items.append(OrderItemData(item.product_id, item.name, item.quantity, item.price,
                                           item.weight))
            orders.append(OrderData(order.id, order.customer, tuple(items), order.status.value,
                                    order.delivery_type, order.delivery_cost, order.total_price,
                                    order.cashback, order.applied_discounts, order.created_at))

        discounts = []
        for promotion in self.promotions:
            discounts.append(DiscountData(promotion.type_name, getattr(promotion, "percent", 0),
                                          getattr(promotion, "rate", 0), promotion.min_sum,
                                          promotion.is_active, promotion.valid_until))

        settings = ShopSettingsData(self.settings.max_active_orders,
                                    self.settings.warehouse_load_limit,
                                    self.settings.default_delivery_type, self.settings.region,
                                    self.settings.vat_rate)
        return ShopMemento(tuple(products), tuple(stock), tuple(orders), tuple(discounts), settings,
                           self.factory.next_id, self.order_manager.next_id)

    def build_products(self, memento):
        products = {}
        for data in memento.get_products_data():
            if data.id in products:
                raise ValidationError("Товар #" + str(data.id) + " встречается дважды")
            try:
                product_class = self.factory.get_class(data.product_type)
                product = product_class(data.id, data.name, data.price, 0, data.manufacturer,
                                        dict(data.base_characteristics))
            except ValueError as error:
                raise ValidationError("Товар #" + str(data.id) + ": " + str(error))
            if product.category != data.category:
                raise ValidationError("Товар #" + str(data.id) + ": неверная категория")
            if data.weight < 0:
                raise ValidationError("Товар #" + str(data.id) + ": отрицательный вес")
            product.weight = data.weight
            products[data.id] = product

        contents = {}
        for warehouse_id in self.warehouses:
            contents[warehouse_id] = {}
        placed = set()
        for stock in memento.get_warehouse_stock():
            if stock.warehouse_id not in contents:
                raise ValidationError("Склад " + str(stock.warehouse_id) + " не существует")
            if stock.product_id not in products:
                raise ValidationError("Остаток ссылается на неизвестный товар #"
                                      + str(stock.product_id))
            if stock.product_id in placed:
                raise ValidationError("Товар #" + str(stock.product_id) + " лежит на двух складах")
            if stock.quantity < 0:
                raise ValidationError("Отрицательный остаток товара #" + str(stock.product_id))
            product = products[stock.product_id]
            product.quantity = stock.quantity
            contents[stock.warehouse_id][product.id] = product
            placed.add(stock.product_id)

        for product_id in products:
            if product_id not in placed:
                raise ValidationError("Для товара #" + str(product_id) + " нет остатка на складе")
        for warehouse_id in contents:
            if len(contents[warehouse_id]) > self.warehouses[warehouse_id].max_size:
                raise ValidationError("На складе " + str(warehouse_id) + " больше товаров, чем мест")
        return products, contents

    def build_orders(self, memento):
        orders = {}
        for data in memento.get_orders_data():
            if data.id in orders:
                raise ValidationError("Заказ #" + str(data.id) + " встречается дважды")
            try:
                status = OrderStatus(data.status)
            except ValueError:
                raise ValidationError("Заказ #" + str(data.id) + ": неизвестный статус " + data.status)
            if data.delivery_type not in self.delivery_service.names:
                raise ValidationError("Заказ #" + str(data.id) + ": неизвестная доставка "
                                      + data.delivery_type)
            items = []
            for item in data.items:
                if item.quantity <= 0:
                    raise ValidationError("Заказ #" + str(data.id) + ": неверное количество")
                items.append(OrderItem(item.product_id, item.name, item.price_at_order,
                                       item.quantity, item.weight))
            order = Order(data.id, data.customer, items, data.delivery_type, data.delivery_cost,
                          data.total_price, data.applied_discounts, data.cashback, data.created_at)
            order.status = status
            orders[order.id] = order
        return orders

    def build_promotions(self, memento):
        promotions = []
        seen = set()
        for data in memento.get_active_discounts():
            if data.type not in ShopMediator.promotion_types:
                raise ValidationError("Неизвестный тип акции " + data.type)
            if data.type in seen:
                raise ValidationError("Акция " + data.type + " встречается дважды")
            seen.add(data.type)
            if data.type == "percent":
                promotion = PercentPromotion(data.percent, data.min_sum, data.is_active,
                                             data.valid_until)
            elif data.type == "cashback":
                promotion = CashbackPromotion(data.cashback_rate, data.min_sum, data.is_active,
                                              data.valid_until)
            else:
                promotion = FreeDeliveryPromotion(data.min_sum, data.is_active, data.valid_until)
            promotions.append(promotion)
        return promotions

    def build_settings(self, memento):
        data = memento.get_shop_settings()
        if data.max_active_orders <= 0:
            raise ValidationError("Лимит заказов должен быть больше нуля")
        if data.warehouse_load_limit <= 0 or data.warehouse_load_limit > 100:
            raise ValidationError("Лимит загрузки склада должен быть от 1 до 100")
        if data.default_delivery_type not in self.delivery_service.names:
            raise ValidationError("Неизвестная доставка по умолчанию " + data.default_delivery_type)
        if data.vat_rate < 0:
            raise ValidationError("Ставка НДС не может быть отрицательной")
        return ShopSettings(data.max_active_orders, data.warehouse_load_limit,
                            data.default_delivery_type, data.region, data.vat_rate)

    def restore(self, memento):
        products, contents = self.build_products(memento)
        orders = self.build_orders(memento)
        promotions = self.build_promotions(memento)
        settings = self.build_settings(memento)

        next_product_id = memento.next_product_id
        if len(products) > 0:
            next_product_id = max(next_product_id, max(products) + 1)
        next_order_id = memento.next_order_id
        if len(orders) > 0:
            next_order_id = max(next_order_id, max(orders) + 1)

        payments = {}
        balance = 0
        for order in orders.values():
            if order.status in OrderManager.paid_statuses:
                payments[order.id] = order.total_price
                balance += order.total_price

        for warehouse_id in contents:
            self.warehouses[warehouse_id].products = contents[warehouse_id]
        self.factory.next_id = next_product_id
        self.order_manager.orders = orders
        self.order_manager.next_id = next_order_id
        self.order_manager.max_active_orders = settings.max_active_orders
        self.payment_system.payments = payments
        self.payment_system.balance = balance
        self.promotions = promotions
        self.settings = settings
        self.notify_observers("restored")
