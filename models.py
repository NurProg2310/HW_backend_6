from dataclasses import dataclass
from typing import Optional


@dataclass
class User:
    id: int
    email: str
    full_name: str
    password: str


@dataclass
class Flower:
    id: int
    name: str
    count: int
    price: float


@dataclass
class Purchase:
    user_id: int
    flower_id: int