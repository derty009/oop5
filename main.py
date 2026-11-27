import copy
import os

from shop.facade import build_shop
from shop.loggers import ConsoleLogger, LoggingProxy
from shop.logs import TextFormatter
from shop.storage import FileValidator

ADD_PRODUCT = "add product Smartphone \"iPhone 15\" 100000 5"

SCENARIO_1 = [
    ADD_PRODUCT,
    "create order \"Иван\" 1 courier",
    "save shop1.sav",
]


def run_script(facade, commands):
    for command in commands:
        print("> " + command)
        result = facade.process_input(command)
        if result != "":
            print(result)


def print_file_header(filename):
    with open(filename, encoding="utf-8") as file:
        for i in range(3):
            print("    " + file.readline().rstrip("\n"))


def scenario_save(facade):
    run_script(facade, SCENARIO_1)
    print("Начало файла shop1.sav:")
    print_file_header("shop1.sav")


def scenario_load(facade):
    if not os.path.exists("shop1.sav"):
        print("Файла shop1.sav нет, сначала создаем его:")
        with LoggingProxy(ConsoleLogger(), TextFormatter()) as logger:
            run_script(build_shop(logger), SCENARIO_1)
        print()
    run_script(facade, [
        "show products",
        "load shop1.sav",
        "show products",
        "show orders",
        "create order \"Петр\" 1 pickup",
    ])


def scenario_broken_file(facade):
    run_script(facade, SCENARIO_1)
    with open("shop1.sav", "rb") as file:
        data = file.read()
    header_end = data.index(b"{")
    position = data.index(b"100000", header_end)
    data = data[:position] + b"9" + data[position + 1:]
    with open("shop1.sav", "wb") as file:
        file.write(data)
    print("Поменяли один байт в shop1.sav: цена 100000 -> 900000")
    print("FileValidator.validate:", FileValidator.validate("shop1.sav"))

    with open("bad.sav", "w", encoding="utf-8") as file:
        file.write("HELLO\nVERSION 1\n")

    run_script(facade, [
        "change price 1 1",
        "load shop1.sav",
        "load bad.sav",
        "load no_such_file.sav",
        "show products",
    ])
    print("Состояние не изменилось: цена товара осталась 1")


def scenario_mid_work(facade):
    run_script(facade, [
        ADD_PRODUCT,
        "save mid.sav",
        "change price 1 90000",
        "show products",
        "load mid.sav",
        "show products",
    ])


def scenario_discounts(facade):
    run_script(facade, [
        ADD_PRODUCT,
        "activate discount percent 10",
        "activate discount cashback 5",
        "save promo.sav",
        "deactivate discount percent",
        "deactivate discount cashback",
        "show statistics",
        "load promo.sav",
        "show statistics",
        "create order \"Анна\" 1 pickup",
    ])


def scenario_memento(facade):
    run_script(facade, [ADD_PRODUCT])
    facade.mediator.subscribe(lambda event: print("    [наблюдатель] состояние магазина:", event))

    memento = facade.create_memento()
    same = memento
    print("same = memento - та же ссылка:", same is memento)
    print("Снимок:", memento)

    run_script(facade, ["change price 1 1", "change quantity 1 -5"])
    print("Цена в снимке после изменения магазина:", memento.get_products_data()[0].price)
    print("Остаток в снимке:", memento.get_warehouse_stock()[0].quantity)

    facade.restore(memento)
    run_script(facade, ["show products"])

    warehouse = facade.mediator.get_warehouse(1)
    copy_warehouse = warehouse.copy()
    copy_warehouse.find_by_id(1).change_price(5)
    print("Цена в копии склада:", copy_warehouse.find_by_id(1).price)
    print("Цена в оригинале:", warehouse.find_by_id(1).price)

    memento_copy = copy.deepcopy(memento)
    print("Глубокая копия снимка равна оригиналу:", memento_copy == memento,
          ", это другой объект:", memento_copy is not memento)


SCENARIOS = {
    "1": ("Сохранение текущего состояния", scenario_save),
    "2": ("Загрузка сохраненного состояния", scenario_load),
    "3": ("Загрузка поврежденного файла", scenario_broken_file),
    "4": ("Сохранение во время работы и откат", scenario_mid_work),
    "5": ("Сохранение и восстановление акций", scenario_discounts),
    "6": ("Снимок в памяти, ссылки и копии", scenario_memento),
}


def run_scenario(key):
    title, function = SCENARIOS[key]
    print()
    print("--- Сценарий " + key + ": " + title + " ---")
    with LoggingProxy(ConsoleLogger(), TextFormatter()) as logger:
        function(build_shop(logger))


def interactive():
    print("Интерактивный режим. help - список команд, exit - выход")
    with LoggingProxy(ConsoleLogger(), TextFormatter()) as logger:
        facade = build_shop(logger)
        while True:
            try:
                text = input("> ")
            except EOFError:
                break
            if text.strip().lower() == "exit":
                break
            result = facade.process_input(text)
            if result != "":
                print(result)


def main():
    while True:
        print()
        print("===== МЕНЮ =====")
        for key in SCENARIOS:
            print(key + " - " + SCENARIOS[key][0])
        print("7 - ввод команд вручную")
        print("0 - выход")

        try:
            choice = input("Выбор: ")
        except EOFError:
            break

        if choice in SCENARIOS:
            run_scenario(choice)
        elif choice == "7":
            interactive()
        elif choice == "0":
            break
        else:
            print("Нет такого пункта")


if __name__ == "__main__":
    main()
