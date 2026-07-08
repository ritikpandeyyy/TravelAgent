from sqlalchemy.types import TypeDecorator, VARCHAR


class EnumAsValue(TypeDecorator):
    """Store enum as its lowercase .value string; read back as enum member."""
    impl = VARCHAR
    cache_ok = True

    def __init__(self, enum_class):
        super().__init__(length=50)
        self.enum_class = enum_class

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if isinstance(value, self.enum_class):
            return value.value
        return str(value)

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return self.enum_class(value)
