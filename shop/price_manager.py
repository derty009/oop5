from shop.loggers import NullLogger


class PriceManager:
    def __init__(self, logger=None):
        if logger is None:
            logger = NullLogger()
        self.logger = logger

    def change_price(self, warehouse, product, new_price, user="admin"):
        old_price = warehouse.change_price(product.id, new_price)
        self.logger.info("PRICE", product.name + ": " + str(old_price) + " -> " + str(new_price)
                         + " (user: " + user + ")")
        return old_price


class ErrorHandler:
    def __init__(self, logger=None):
        if logger is None:
            logger = NullLogger()
        self.logger = logger

    def report_error(self, message):
        self.logger.error("ERROR", message)
