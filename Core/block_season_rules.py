import re


_BLOCK_SEASON_PERMISSIONS = {
    "spray": "BSAllowSprayInstructions",
    "delivery": "BSAllowDeliveryNotes",
}


def block_season_availability_sql(operation, alias="BS"):
    permission_column = _BLOCK_SEASON_PERMISSIONS.get(operation)
    if permission_column is None:
        raise ValueError(f"Unknown BlockSeason operation: {operation}")
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", alias):
        raise ValueError("Invalid BlockSeason SQL alias.")
    return (
        f"ISNULL({alias}.BSIsActive, 0) = 1 "
        f"AND ISNULL({alias}.{permission_column}, 0) = 1"
    )
