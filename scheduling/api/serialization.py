from datetime import date, datetime


def serialize(value):
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return value


def serialize_row(row):
    return {key: serialize(value) for key, value in row.items()}
