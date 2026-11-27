import weakref

from shop.loggers import NullLogger


class Component:
    def __init__(self, logger=None):
        self._mediator = None
        if logger is None:
            logger = NullLogger()
        self.logger = logger

    def set_mediator(self, mediator):
        self._mediator = weakref.ref(mediator)

    def get_mediator(self):
        if self._mediator is None:
            return None
        return self._mediator()
