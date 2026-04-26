from typing import Optional
from models import User, Flower, Purchase


class UsersRepository:
    def __init__(self):
        self._users: list[User] = []
        self._counter = 1

    def next_id(self) -> int:
        return self._counter

    def save(self, user: User):
        self._users.append(user)
        self._counter += 1

    def get_by_id(self, user_id: int) -> Optional[User]:
        for u in self._users:
            if u.id == user_id:
                return u
        return None

    def get_by_email(self, email: str) -> Optional[User]:
        for u in self._users:
            if u.email == email:
                return u
        return None

    def get_all(self) -> list[User]:
        return list(self._users)


class FlowersRepository:
    def __init__(self):
        self._flowers: list[Flower] = []
        self._counter = 1
        # Seed some sample flowers
        self._seed()

    def _seed(self):
        samples = [
            ("Роза красная", 50, 350.0),
            ("Тюльпан", 100, 120.0),
            ("Лилия белая", 30, 280.0),
            ("Пион розовый", 20, 450.0),
            ("Ромашка", 200, 60.0),
            ("Орхидея", 15, 890.0),
        ]
        for name, count, price in samples:
            flower = Flower(id=self._counter, name=name, count=count, price=price)
            self._flowers.append(flower)
            self._counter += 1

    def next_id(self) -> int:
        return self._counter

    def save(self, flower: Flower):
        self._flowers.append(flower)
        self._counter += 1

    def get_by_id(self, flower_id: int) -> Optional[Flower]:
        for f in self._flowers:
            if f.id == flower_id:
                return f
        return None

    def get_all(self) -> list[Flower]:
        return list(self._flowers)


class PurchasesRepository:
    def __init__(self):
        self._purchases: list[Purchase] = []

    def save(self, purchase: Purchase):
        self._purchases.append(purchase)

    def get_by_user(self, user_id: int) -> list[Purchase]:
        return [p for p in self._purchases if p.user_id == user_id]

    def get_all(self) -> list[Purchase]:
        return list(self._purchases)