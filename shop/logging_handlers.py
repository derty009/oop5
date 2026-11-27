from shop.commands import ShowStatisticsCommand
from shop.handlers import Handler
from shop.logging_commands import SetFormatCommand, SetLoggerCommand, ShowWarehouseCommand


class SetLoggerHandler(Handler):
    words = ("set_logger",)
    usage = "set_logger <console|null|file <filename>>"

    def __init__(self, mediator, logger):
        super().__init__(mediator)
        self.logger = logger

    def create_command(self, args):
        self.check_count(args, 1, 2)
        logger_type = args[0].lower()
        if logger_type == "file":
            self.check_count(args, 2)
            return SetLoggerCommand(self.mediator, self.logger, logger_type, args[1])
        self.check_count(args, 1)
        return SetLoggerCommand(self.mediator, self.logger, logger_type)


class SetFormatHandler(Handler):
    words = ("set_format",)
    usage = "set_format <text|json|csv>"

    def __init__(self, mediator, logger):
        super().__init__(mediator)
        self.logger = logger

    def create_command(self, args):
        self.check_count(args, 1)
        return SetFormatCommand(self.mediator, self.logger, args[0].lower())


class ShowWarehouseHandler(Handler):
    words = ("show", "warehouse")
    usage = "show warehouse"

    def __init__(self, mediator, logger):
        super().__init__(mediator)
        self.logger = logger

    def create_command(self, args):
        self.check_count(args, 0)
        return ShowWarehouseCommand(self.mediator, self.logger)


class StatusHandler(Handler):
    words = ("status",)
    usage = "status"

    def create_command(self, args):
        self.check_count(args, 0)
        return ShowStatisticsCommand(self.mediator)
