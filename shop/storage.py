import json
import os
import zlib

from shop.memento import (
    FORMAT_VERSION,
    DiscountData,
    OrderData,
    OrderItemData,
    ProductData,
    ShopMemento,
    ShopSettingsData,
    WarehouseStockData,
)

SIGNATURE = "SHOP_SAVE_V1"
CHECKSUM_ALGORITHM = "CRC32"
ENCODING = "UTF-8"
NUMBER = (int, float)
TEXT_OR_NONE = (str, type(None))


class ValidationError(ValueError):
    pass


def calculate_checksum(body):
    return format(zlib.crc32(body.encode("utf-8")), "08x")


def get_field(data, key, types, where):
    if not isinstance(data, dict):
        raise ValidationError(where + ": ожидался объект")
    if key not in data:
        raise ValidationError(where + ": нет поля " + key)
    value = data[key]
    if isinstance(value, bool) and bool not in types:
        raise ValidationError(where + ": поле " + key + " имеет неверный тип")
    if not isinstance(value, types):
        raise ValidationError(where + ": поле " + key + " имеет неверный тип")
    return value


def product_to_dict(product):
    return {
        "id": product.id,
        "type": product.product_type,
        "name": product.name,
        "category": product.category,
        "price": product.price,
        "weight": product.weight,
        "manufacturer": product.manufacturer,
        "base_characteristics": dict(product.base_characteristics),
    }


def product_from_dict(data, where):
    characteristics = get_field(data, "base_characteristics", (dict,), where)
    pairs = []
    for key in sorted(characteristics):
        value = characteristics[key]
        if isinstance(value, bool) or not isinstance(value, (str, int, float)):
            raise ValidationError(where + ": неверная характеристика " + key)
        pairs.append((key, value))
    return ProductData(
        get_field(data, "id", (int,), where),
        get_field(data, "type", (str,), where),
        get_field(data, "name", (str,), where),
        get_field(data, "category", (str,), where),
        get_field(data, "price", (int,), where),
        get_field(data, "weight", NUMBER, where),
        get_field(data, "manufacturer", (str,), where),
        tuple(pairs),
    )


def stock_to_dict(stock):
    return {
        "warehouse_id": stock.warehouse_id,
        "product_id": stock.product_id,
        "quantity": stock.quantity,
    }


def stock_from_dict(data, where):
    return WarehouseStockData(
        get_field(data, "warehouse_id", (int,), where),
        get_field(data, "product_id", (int,), where),
        get_field(data, "quantity", (int,), where),
    )


def order_item_to_dict(item):
    return {
        "product_id": item.product_id,
        "name": item.name,
        "quantity": item.quantity,
        "price_at_order": item.price_at_order,
        "weight": item.weight,
    }


def order_item_from_dict(data, where):
    return OrderItemData(
        get_field(data, "product_id", (int,), where),
        get_field(data, "name", (str,), where),
        get_field(data, "quantity", (int,), where),
        get_field(data, "price_at_order", (int,), where),
        get_field(data, "weight", NUMBER, where),
    )


def order_to_dict(order):
    items = []
    for item in order.items:
        items.append(order_item_to_dict(item))
    return {
        "id": order.id,
        "customer": order.customer,
        "items": items,
        "status": order.status,
        "delivery_type": order.delivery_type,
        "delivery_cost": order.delivery_cost,
        "total_price": order.total_price,
        "cashback": order.cashback,
        "applied_discounts": list(order.applied_discounts),
        "created_at": order.created_at,
    }


def order_from_dict(data, where):
    items = []
    raw_items = get_field(data, "items", (list,), where)
    for i in range(len(raw_items)):
        items.append(order_item_from_dict(raw_items[i], where + ".items[" + str(i) + "]"))
    discounts = get_field(data, "applied_discounts", (list,), where)
    for name in discounts:
        if not isinstance(name, str):
            raise ValidationError(where + ": название акции должно быть строкой")
    return OrderData(
        get_field(data, "id", (int,), where),
        get_field(data, "customer", (str,), where),
        tuple(items),
        get_field(data, "status", (str,), where),
        get_field(data, "delivery_type", (str,), where),
        get_field(data, "delivery_cost", NUMBER, where),
        get_field(data, "total_price", NUMBER, where),
        get_field(data, "cashback", NUMBER, where),
        tuple(discounts),
        get_field(data, "created_at", (str,), where),
    )


def discount_to_dict(discount):
    return {
        "type": discount.type,
        "percent": discount.percent,
        "cashback_rate": discount.cashback_rate,
        "min_sum": discount.min_sum,
        "is_active": discount.is_active,
        "valid_until": discount.valid_until,
    }


def discount_from_dict(data, where):
    return DiscountData(
        get_field(data, "type", (str,), where),
        get_field(data, "percent", NUMBER, where),
        get_field(data, "cashback_rate", NUMBER, where),
        get_field(data, "min_sum", NUMBER, where),
        get_field(data, "is_active", (bool,), where),
        get_field(data, "valid_until", TEXT_OR_NONE, where),
    )


def settings_to_dict(settings):
    return {
        "max_active_orders": settings.max_active_orders,
        "warehouse_load_limit": settings.warehouse_load_limit,
        "default_delivery_type": settings.default_delivery_type,
        "region": settings.region,
        "vat_rate": settings.vat_rate,
    }


def settings_from_dict(data, where):
    return ShopSettingsData(
        get_field(data, "max_active_orders", (int,), where),
        get_field(data, "warehouse_load_limit", (int,), where),
        get_field(data, "default_delivery_type", (str,), where),
        get_field(data, "region", (str,), where),
        get_field(data, "vat_rate", NUMBER, where),
    )


def memento_to_dict(memento):
    return {
        "version": memento.version,
        "products": [product_to_dict(x) for x in memento.products_data],
        "warehouse_stock": [stock_to_dict(x) for x in memento.warehouse_stock],
        "orders": [order_to_dict(x) for x in memento.orders_data],
        "discounts": [discount_to_dict(x) for x in memento.active_discounts],
        "settings": settings_to_dict(memento.shop_settings),
        "next_product_id": memento.next_product_id,
        "next_order_id": memento.next_order_id,
    }


def read_list(data, key, reader):
    result = []
    values = get_field(data, key, (list,), "файл")
    for i in range(len(values)):
        result.append(reader(values[i], key + "[" + str(i) + "]"))
    return tuple(result)


def memento_from_dict(data, checksum):
    version = get_field(data, "version", (int,), "файл")
    if version != FORMAT_VERSION:
        raise ValidationError("Версия данных " + str(version) + " не поддерживается")
    return ShopMemento(
        read_list(data, "products", product_from_dict),
        read_list(data, "warehouse_stock", stock_from_dict),
        read_list(data, "orders", order_from_dict),
        read_list(data, "discounts", discount_from_dict),
        settings_from_dict(get_field(data, "settings", (dict,), "файл"), "settings"),
        get_field(data, "next_product_id", (int,), "файл"),
        get_field(data, "next_order_id", (int,), "файл"),
        version,
        checksum,
    )


class FileValidator:
    @staticmethod
    def validate_signature(stream):
        line = stream.readline().rstrip("\r\n")
        if line != SIGNATURE:
            raise ValidationError("Неверная сигнатура файла: ожидалось " + SIGNATURE)

    @staticmethod
    def validate_version(stream):
        parts = stream.readline().split()
        if len(parts) != 2 or parts[0] != "VERSION" or not parts[1].isdigit():
            raise ValidationError("Нет строки с версией формата")
        if int(parts[1]) != FORMAT_VERSION:
            raise ValidationError("Версия формата " + parts[1] + " не поддерживается")

    @staticmethod
    def validate_checksum(stream):
        parts = stream.readline().split()
        if len(parts) != 4 or parts[0] != "CHECKSUM":
            raise ValidationError("Нет строки с контрольной суммой")
        if parts[1] != CHECKSUM_ALGORITHM or parts[2] != ENCODING:
            raise ValidationError("Неизвестный алгоритм контрольной суммы " + parts[1] + " "
                                  + parts[2])
        body = stream.read()
        if calculate_checksum(body) != parts[3]:
            raise ValidationError("Контрольная сумма не совпадает, файл поврежден")
        return body, parts[3]

    @staticmethod
    def check(filename):
        try:
            with open(filename, encoding="utf-8", newline="") as stream:
                FileValidator.validate_signature(stream)
                FileValidator.validate_version(stream)
                return FileValidator.validate_checksum(stream)
        except UnicodeDecodeError:
            raise ValidationError("Файл поврежден: текст не в кодировке UTF-8")
        except OSError as error:
            raise ValidationError("Не удалось открыть файл " + filename + ": " + str(error.strerror))

    @staticmethod
    def validate(filename):
        try:
            FileValidator.check(filename)
        except ValidationError:
            return False
        return True


class ShopSaver:
    @staticmethod
    def save(system, filename):
        memento = system.create_memento()
        body = json.dumps(memento_to_dict(memento), ensure_ascii=False, indent=2, sort_keys=True)
        checksum = calculate_checksum(body)
        temp_name = filename + ".tmp"
        try:
            with open(temp_name, "w", encoding="utf-8", newline="\n") as file:
                file.write(SIGNATURE + "\n")
                file.write("VERSION " + str(FORMAT_VERSION) + "\n")
                file.write("CHECKSUM " + CHECKSUM_ALGORITHM + " " + ENCODING + " " + checksum + "\n")
                file.write(body)
            os.replace(temp_name, filename)
        except OSError as error:
            if os.path.exists(temp_name):
                os.remove(temp_name)
            raise ValueError("Не удалось сохранить в " + filename + ": " + str(error.strerror))
        return memento, checksum


class ShopLoader:
    @staticmethod
    def load(filename):
        try:
            body, checksum = FileValidator.check(filename)
        except ValidationError as error:
            raise ValidationError("Загрузка отменена. " + str(error))
        try:
            data = json.loads(body)
        except json.JSONDecodeError:
            raise ValidationError("Загрузка отменена. Тело файла не является JSON")
        return memento_from_dict(data, checksum)
