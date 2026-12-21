from decimal import Decimal, InvalidOperation

from Core.auth import create_db_connection


MODULE_KEY = "INV"
SETTING_KEYS = {
    "purchase_order": {
        "above": "purchase_order.max_variance_above_pct",
        "below": "purchase_order.max_variance_below_pct",
    },
    "grv": {
        "above": "grv.max_variance_above_pct",
        "below": "grv.max_variance_below_pct",
    },
}
LEGACY_BELOW_KEYS = {
    "purchase_order.max_variance_below_pct": "purchase_order.min_variance_above_pct",
    "grv.max_variance_below_pct": "grv.min_variance_above_pct",
}


class ModuleSettingsError(ValueError):
    pass


def _parse_percentage(value, label):
    try:
        percentage = Decimal(str(value).strip())
    except (InvalidOperation, ValueError, AttributeError):
        raise ModuleSettingsError("{} must be a valid number.".format(label))

    if not percentage.is_finite() or percentage < 0:
        raise ModuleSettingsError("{} must be a finite, non-negative number.".format(label))
    return percentage


def _read_inventory_price_settings(cursor):
    keys = [
        setting_key
        for document_settings in SETTING_KEYS.values()
        for setting_key in document_settings.values()
    ]
    legacy_keys = list(LEGACY_BELOW_KEYS.values())
    placeholders = ",".join("?" for _ in keys + legacy_keys)
    cursor.execute(
        """
        SELECT ModSetSettingKey, ModSetSettingValue
        FROM users.ModuleSettings
        WHERE ModSetModuleKey = ? AND ModSetSettingKey IN ({})
        """.format(placeholders),
        [MODULE_KEY] + keys + legacy_keys,
    )
    rows = cursor.fetchall()
    values = {}
    for row in rows:
        key, value = row[0], row[1]
        if key in values:
            raise ModuleSettingsError("Duplicate inventory setting: {}.".format(key))
        values[key] = value

    result = {}
    for document, document_settings in SETTING_KEYS.items():
        for direction, key in document_settings.items():
            value = values.get(key)
            if value is None and direction == "below":
                value = values.get(LEGACY_BELOW_KEYS[key])
            if value is None:
                raise ModuleSettingsError("Required inventory setting is missing: {}.".format(key))
            label = "{} maximum {} variance".format(document.replace("_", " ").title(), direction)
            result[key] = _parse_percentage(value, label)
    return result


def get_inventory_price_settings():
    connection = create_db_connection()
    try:
        return _read_inventory_price_settings(connection.cursor())
    finally:
        connection.close()


def save_inventory_price_settings(form_values, user_id):
    values = {}
    for document, document_settings in SETTING_KEYS.items():
        for direction, key in document_settings.items():
            label = "{} maximum {} variance".format(document.replace("_", " ").title(), direction)
            values[key] = _parse_percentage(form_values.get(key), label)

    connection = create_db_connection()
    try:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT ModSetSettingKey
            FROM users.ModuleSettings WITH (UPDLOCK, HOLDLOCK)
            WHERE ModSetModuleKey = ?
            """,
            (MODULE_KEY,),
        )
        existing_keys = {row[0] for row in cursor.fetchall()}

        for key, value in values.items():
            existing_key = key
            legacy_key = LEGACY_BELOW_KEYS.get(key)
            if key not in existing_keys and legacy_key in existing_keys:
                existing_key = legacy_key
                cursor.execute(
                    """
                    UPDATE users.ModuleSettings
                    SET ModSetSettingKey = ?
                    WHERE ModSetModuleKey = ? AND ModSetSettingKey = ?
                    """,
                    (key, MODULE_KEY, legacy_key),
                )
                existing_keys.remove(legacy_key)
                existing_keys.add(key)

            if existing_key in existing_keys:
                cursor.execute(
                    """
                    UPDATE users.ModuleSettings
                    SET ModSetSettingValue = ?, ModSetValueType = 'number',
                        ModSetUpdatedAtUtc = SYSUTCDATETIME(), ModSetUpdatedByUserId = ?
                    WHERE ModSetModuleKey = ? AND ModSetSettingKey = ?
                    """,
                    (str(value), user_id, MODULE_KEY, existing_key),
                )
            else:
                cursor.execute(
                    """
                    INSERT INTO users.ModuleSettings (
                        ModSetModuleKey, ModSetSettingKey, ModSetSettingValue,
                        ModSetValueType, ModSetUpdatedByUserId
                    )
                    VALUES (?, ?, ?, 'number', ?)
                    """,
                    (MODULE_KEY, key, str(value), user_id),
                )
                existing_keys.add(key)

        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def _decimal(value):
    return value if isinstance(value, Decimal) else Decimal(str(value))


def _price_per_stocking_unit(price, conversion_factor):
    factor = _decimal(conversion_factor)
    if not factor.is_finite() or factor <= 0:
        raise ModuleSettingsError("The unit conversion factor must be a positive number.")
    return _decimal(price) / factor


def _price_variance(price, average_cost):
    average = _decimal(average_cost)
    if not average.is_finite() or average <= 0:
        return None
    return (_decimal(price) - average) * Decimal("100") / average


def _variance_exceeds_limits(variance, max_above, max_below):
    return variance > max_above or variance < -max_below


def check_price_variance(document, lines):
    """Return user-facing violations; lines contain stock, unit, price and description."""
    settings = get_inventory_price_settings()
    document_settings = SETTING_KEYS[document]
    max_above = settings[document_settings["above"]]
    max_below = settings[document_settings["below"]]

    stock_ids = list({int(line["stock_id"]) for line in lines})
    if not stock_ids:
        return []

    placeholders = ",".join("?" for _ in stock_ids)
    connection = create_db_connection()
    try:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT Costs.StockID, Costs.AverageCost, Units.StockingUnitId
            FROM cmn._uvStockCosts AS Costs
            LEFT JOIN (
                SELECT StockLink, MAX(StockingUnitId) AS StockingUnitId
                FROM cmn._uvStockUnits
                GROUP BY StockLink
            ) AS Units ON Units.StockLink = Costs.StockID
            WHERE Costs.StockID IN ({})
            """.format(placeholders),
            stock_ids,
        )
        costs = {
            int(row[0]): (row[1], row[2])
            for row in cursor.fetchall()
        }

        conversion_factors = {}
        violations = []
        for line in lines:
            stock_id = int(line["stock_id"])
            cost_row = costs.get(stock_id)
            if not cost_row or cost_row[0] is None or _decimal(cost_row[0]) <= 0:
                continue

            average_cost, stocking_unit_id = cost_row
            if line.get("unit_id") is None:
                raise ModuleSettingsError(
                    "The purchase unit is unavailable for {}.".format(line["description"])
                )
            unit_id = int(line["unit_id"])
            if stocking_unit_id is None:
                raise ModuleSettingsError(
                    "The stocking unit is unavailable for {}.".format(line["description"])
                )
            stocking_unit_id = int(stocking_unit_id)
            unit_pair = (unit_id, stocking_unit_id)
            if unit_pair not in conversion_factors:
                if unit_id == stocking_unit_id:
                    conversion_factors[unit_pair] = Decimal("1")
                else:
                    cursor.execute(
                        """
                        SET NOCOUNT ON;
                        EXEC cmn.GetUnitConversion @FromUnitID = ?, @ToUnitID = ?;
                        """,
                        unit_pair,
                    )
                    conversion_row = cursor.fetchone()
                    if not conversion_row:
                        raise ModuleSettingsError(
                            "No unit conversion was returned for {}.".format(line["description"])
                        )
                    try:
                        conversion_factor = _decimal(conversion_row[2])
                    except (InvalidOperation, TypeError, ValueError):
                        raise ModuleSettingsError(
                            "An invalid unit conversion was returned for {}.".format(line["description"])
                        )
                    if not conversion_factor.is_finite() or conversion_factor <= 0:
                        raise ModuleSettingsError(
                            "An invalid unit conversion was returned for {}.".format(line["description"])
                        )
                    conversion_factors[unit_pair] = conversion_factor

            price = _price_per_stocking_unit(
                line["unit_price"],
                conversion_factors[unit_pair],
            )
            variance = _price_variance(price, average_cost)
            if variance is None:
                continue

            if _variance_exceeds_limits(variance, max_above, max_below):
                direction = "above" if variance > 0 else "below"
                limit = max_above if variance > 0 else max_below
                violations.append(
                    "{}: price is {:.2f}% {} average cost (maximum {}%).".format(
                        line["description"],
                        abs(variance),
                        direction,
                        limit,
                    )
                )
        return violations
    finally:
        connection.close()
