from shop.commands import Command


class SetLoggerCommand(Command):
    save_to_history = False

    def __init__(self, mediator, logger, logger_type, filename=None):
        super().__init__(mediator)
        self.logger = logger
        self.logger_type = logger_type
        self.filename = filename

    def execute(self):
        self.logger.set_logger_from_string(self.logger_type, self.filename)
        return "Логгер: " + self.logger.describe()


class SetFormatCommand(Command):
    save_to_history = False

    def __init__(self, mediator, logger, formatter_type):
        super().__init__(mediator)
        self.logger = logger
        self.formatter_type = formatter_type

    def execute(self):
        self.logger.set_formatter_from_string(self.formatter_type)
        return "Логгер: " + self.logger.describe()


class ShowWarehouseCommand(Command):
    save_to_history = False

    def __init__(self, mediator, logger):
        super().__init__(mediator)
        self.logger = logger

    def execute(self):
        lines = []
        for warehouse in self.mediator.list_products():
            self.logger.info("WAREHOUSE", str(warehouse))
            lines.append(str(warehouse))
        return "\n".join(lines)
