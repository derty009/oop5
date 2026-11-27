from shop.handlers import Handler, to_int
from shop.save_commands import (
    ActivateDiscountCommand,
    DeactivateDiscountCommand,
    LoadShopCommand,
    SaveShopCommand,
)


class SaveShopHandler(Handler):
    words = ("save",)
    usage = "save <filename>"

    def __init__(self, mediator, logger):
        super().__init__(mediator)
        self.logger = logger

    def create_command(self, args):
        self.check_count(args, 1)
        return SaveShopCommand(self.mediator, self.logger, args[0])


class LoadShopHandler(Handler):
    words = ("load",)
    usage = "load <filename>"

    def __init__(self, mediator, logger, history):
        super().__init__(mediator)
        self.logger = logger
        self.history = history

    def create_command(self, args):
        self.check_count(args, 1)
        return LoadShopCommand(self.mediator, self.logger, self.history, args[0])


class ActivateDiscountHandler(Handler):
    words = ("activate", "discount")
    usage = "activate discount <percent|cashback|free_delivery> [value]"

    def create_command(self, args):
        self.check_count(args, 1, 2)
        value = None
        if len(args) == 2:
            value = to_int(args[1], "Размер акции")
        return ActivateDiscountCommand(self.mediator, args[0].lower(), value)


class DeactivateDiscountHandler(Handler):
    words = ("deactivate", "discount")
    usage = "deactivate discount <percent|cashback|free_delivery>"

    def create_command(self, args):
        self.check_count(args, 1)
        return DeactivateDiscountCommand(self.mediator, args[0].lower())
