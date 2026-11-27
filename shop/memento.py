from dataclasses import dataclass

FORMAT_VERSION = 1


@dataclass(frozen=True)
class ProductData:
    id: int
    product_type: str
    name: str
    category: str
    price: int
    weight: float
    manufacturer: str
    base_characteristics: tuple


@dataclass(frozen=True)
class WarehouseStockData:
    warehouse_id: int
    product_id: int
    quantity: int


@dataclass(frozen=True)
class OrderItemData:
    product_id: int
    name: str
    quantity: int
    price_at_order: int
    weight: float


@dataclass(frozen=True)
class OrderData:
    id: int
    customer: str
    items: tuple
    status: str
    delivery_type: str
    delivery_cost: float
    total_price: float
    cashback: float
    applied_discounts: tuple
    created_at: str


@dataclass(frozen=True)
class DiscountData:
    type: str
    percent: float
    cashback_rate: float
    min_sum: float
    is_active: bool
    valid_until: str


@dataclass(frozen=True)
class ShopSettingsData:
    max_active_orders: int
    warehouse_load_limit: int
    default_delivery_type: str
    region: str
    vat_rate: float


@dataclass(frozen=True)
class ShopMemento:
    products_data: tuple
    warehouse_stock: tuple
    orders_data: tuple
    active_discounts: tuple
    shop_settings: ShopSettingsData
    next_product_id: int
    next_order_id: int
    version: int = FORMAT_VERSION
    checksum: str = ""

    def get_products_data(self):
        return self.products_data

    def get_warehouse_stock(self):
        return self.warehouse_stock

    def get_orders_data(self):
        return self.orders_data

    def get_active_discounts(self):
        return self.active_discounts

    def get_shop_settings(self):
        return self.shop_settings

    def get_version(self):
        return self.version

    def get_checksum(self):
        return self.checksum

    def __str__(self):
        return ("Снимок v" + str(self.version) + ": товаров " + str(len(self.products_data))
                + ", записей остатков " + str(len(self.warehouse_stock))
                + ", заказов " + str(len(self.orders_data))
                + ", акций " + str(len(self.active_discounts)))
