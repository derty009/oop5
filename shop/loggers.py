from abc import ABC, abstractmethod

from shop.logs import LogEvent, TextFormatter, create_formatter


class ILogger(ABC):
    def __init__(self, formatter=None):
        if formatter is None:
            formatter = TextFormatter()
        self.formatter = formatter

    @abstractmethod
    def log(self, event):
        pass

    @abstractmethod
    def write(self, line):
        pass

    def set_formatter(self, formatter):
        self.formatter = formatter

    def close(self):
        pass

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
        return False

    def info(self, source, message):
        self.log(LogEvent.create("INFO", source, message))

    def warning(self, source, message):
        self.log(LogEvent.create("WARNING", source, message))

    def error(self, source, message):
        self.log(LogEvent.create("ERROR", source, message))

    def alert(self, source, message):
        self.log(LogEvent.create("ALERT", source, message))


class ConsoleLogger(ILogger):
    def log(self, event):
        self.write(self.formatter.format(event))

    def write(self, line):
        print(line)


class FileLogger(ILogger):
    def __init__(self, filename, formatter=None):
        super().__init__(formatter)
        self.filename = filename
        self.file = open(filename, "a", encoding="utf-8")

    def log(self, event):
        self.write(self.formatter.format(event))

    def write(self, line):
        if self.file.closed:
            raise ValueError("Файл лога " + self.filename + " уже закрыт")
        self.file.write(line + "\n")
        self.file.flush()

    def close(self):
        if not self.file.closed:
            self.file.close()


class NullLogger(ILogger):
    def log(self, event):
        pass

    def write(self, line):
        pass


class LoggingProxy(ILogger):
    def __init__(self, logger=None, formatter=None):
        super().__init__(formatter)
        if logger is None:
            logger = ConsoleLogger()
        self.current_logger = logger
        self.current_logger.set_formatter(self.formatter)

    def log(self, event):
        self.write(self.formatter.format(event))

    def write(self, line):
        try:
            self.current_logger.write(line)
        except (OSError, ValueError) as error:
            print("Ошибка записи лога: " + str(error))

    def set_logger(self, logger):
        if logger is not self.current_logger:
            self.current_logger.close()
        self.current_logger = logger
        self.current_logger.set_formatter(self.formatter)

    def set_formatter(self, formatter):
        self.formatter = formatter
        self.current_logger.set_formatter(formatter)

    def set_logger_from_string(self, logger_type, filename=None):
        if logger_type == "console":
            self.set_logger(ConsoleLogger())
        elif logger_type == "null":
            self.set_logger(NullLogger())
        elif logger_type == "file":
            if filename is None:
                raise ValueError("Для файлового логгера нужно имя файла")
            try:
                logger = FileLogger(filename)
            except OSError as error:
                raise ValueError("Не удалось открыть файл лога " + filename + ": "
                                 + error.strerror)
            self.set_logger(logger)
        else:
            raise ValueError("Неизвестный логгер " + logger_type + ". Доступны: console, file, null")

    def set_formatter_from_string(self, formatter_type):
        self.set_formatter(create_formatter(formatter_type))

    def describe(self):
        text = type(self.current_logger).__name__
        if isinstance(self.current_logger, FileLogger):
            text += " (" + self.current_logger.filename + ")"
        return text + ", формат " + type(self.formatter).__name__

    def close(self):
        self.current_logger.close()
