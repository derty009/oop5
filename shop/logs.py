import csv
import io
import json
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime

LEVELS = ("INFO", "WARNING", "ERROR", "ALERT")


@dataclass(frozen=True)
class LogEvent:
    timestamp: str
    level: str
    source: str
    message: str

    @staticmethod
    def get_current_timestamp():
        return datetime.now().isoformat(timespec="seconds")

    @staticmethod
    def create(level, source, message):
        if level not in LEVELS:
            raise ValueError("Неизвестный уровень лога " + level)
        return LogEvent(LogEvent.get_current_timestamp(), level, source, message)

    def __str__(self):
        return self.level + " " + self.source + ": " + self.message


class ILogFormatter(ABC):
    @abstractmethod
    def format(self, event):
        pass


class TextFormatter(ILogFormatter):
    def format(self, event):
        return ("[" + event.timestamp.replace("T", " ") + "] [" + event.level + "] ["
                + event.source + "] " + event.message)


class JsonFormatter(ILogFormatter):
    def format(self, event):
        return json.dumps({
            "timestamp": event.timestamp,
            "level": event.level,
            "source": event.source,
            "message": event.message,
        }, ensure_ascii=False)


class CsvFormatter(ILogFormatter):
    def clean(self, text):
        return text.replace("\r", " ").replace("\n", " ")

    def format(self, event):
        buffer = io.StringIO()
        writer = csv.writer(buffer, delimiter=";", lineterminator="")
        writer.writerow([
            self.clean(event.timestamp.replace("T", " ")),
            self.clean(event.level),
            self.clean(event.source),
            self.clean(event.message),
        ])
        return buffer.getvalue()


def create_formatter(formatter_type):
    formatters = {"text": TextFormatter, "json": JsonFormatter, "csv": CsvFormatter}
    if formatter_type not in formatters:
        raise ValueError("Неизвестный формат " + formatter_type + ". Доступны: text, json, csv")
    return formatters[formatter_type]()


def parse_json_event(line):
    data = json.loads(line)
    for key in ("timestamp", "level", "source", "message"):
        if key not in data:
            raise ValueError("В записи лога нет поля " + key)
    return LogEvent(data["timestamp"], data["level"], data["source"], data["message"])
