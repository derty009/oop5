class ShopSettings:
    def __init__(self, max_active_orders=5, warehouse_load_limit=90, default_delivery_type="pickup",
                 region="Москва", vat_rate=20):
        self.max_active_orders = max_active_orders
        self.warehouse_load_limit = warehouse_load_limit
        self.default_delivery_type = default_delivery_type
        self.region = region
        self.vat_rate = vat_rate
