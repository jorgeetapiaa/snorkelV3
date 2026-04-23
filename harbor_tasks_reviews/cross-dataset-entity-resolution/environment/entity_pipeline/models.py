from dataclasses import dataclass


@dataclass(frozen=True)
class CustomerRecord:
    record_id: int
    name: str
    email: str
    phone: str

