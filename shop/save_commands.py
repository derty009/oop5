from shop.commands import Command
from shop.storage import ShopLoader, ShopSaver


class SaveShopCommand(Command):
    save_to_history = False

    def __init__(self, mediator, logger, filename):
        super().__init__(mediator)
        self.logger = logger
        self.filename = filename

    def execute(self):
        memento, checksum = ShopSaver.save(self.mediator, self.filename)
        text = "Сохранено в " + self.filename + " (CRC32 " + checksum + "): " + str(memento)
        self.logger.info("SAVE", text)
        return text


class LoadShopCommand(Command):
    save_to_history = False

    def __init__(self, mediator, logger, history, filename):
        super().__init__(mediator)
        self.logger = logger
        self.history = history
        self.filename = filename

    def execute(self):
        try:
            memento = ShopLoader.load(self.filename)
            self.mediator.restore(memento)
        except ValueError as error:
            self.logger.error("LOAD", self.filename + ": " + str(error))
            raise
        self.history.commands.clear()
        text = "Загружено из " + self.filename + ": " + str(memento)
        self.logger.info("LOAD", text)
        return text


class ActivateDiscountCommand(Command):
    save_to_history = False

    def __init__(self, mediator, promotion_type, value=None):
        super().__init__(mediator)
        self.promotion_type = promotion_type
        self.value = value

    def execute(self):
        promotion = self.mediator.activate_discount(self.promotion_type, self.value)
        return "Акция включена: " + promotion.describe()


class DeactivateDiscountCommand(Command):
    save_to_history = False

    def __init__(self, mediator, promotion_type):
        super().__init__(mediator)
        self.promotion_type = promotion_type

    def execute(self):
        promotion = self.mediator.deactivate_discount(self.promotion_type)
        return "Акция выключена: " + promotion.describe()
