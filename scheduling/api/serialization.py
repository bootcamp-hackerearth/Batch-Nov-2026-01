from datetime import date, datetime


def serialize(value):
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return value


def serialize_row(row):
    return {key: serialize(value) for key, value in row.items()}


def serialize_model(model):
    if isinstance(model, dict):
        return serialize_row(model)
    return {
        column.key: serialize(getattr(model, column.key))
        for column in model.__table__.columns
    }
