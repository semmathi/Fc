from abc import ABC, abstractmethod


def prop(name, ok=None, msg=""):
    """Encapsulated attribute with getter and validating setter."""
    def setter(self, value):
        if ok and not ok(value):
            raise ValueError(msg)
        setattr(self, "_" + name, value)
    return property(lambda self: getattr(self, "_" + name), setter)


class Person(ABC):
    first_name, last_name = prop("first_name"), prop("last_name")
    phone = prop("phone", lambda v: bool(v and v.strip()), "Phone must not be blank")
    def __init__(self, first_name="", last_name="", phone="NA"):
        self.first_name, self.last_name, self.phone = first_name, last_name, phone
    def get_full_name(self): return f"{self.first_name} {self.last_name}"
    @abstractmethod
    def describe(self): ...
