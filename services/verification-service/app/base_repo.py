"""Базовые репозитории: in-memory (для unit-тестов) и поверх БД (SQLAlchemy).

Оба реализуют один интерфейс: add / get / list / save, поэтому сервисный
слой не знает, где хранятся данные.
"""
from typing import Generic, Optional, Type, TypeVar
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.errors import ConflictError, NotFoundError

M = TypeVar("M", bound=BaseModel)


class LocalRepo(Generic[M]):
    entity_name = "Объект"

    def __init__(self) -> None:
        self._items: dict[UUID, M] = {}

    def add(self, obj: M) -> M:
        if obj.id in self._items:
            raise ConflictError(f"{self.entity_name} {obj.id} уже существует")
        self._items[obj.id] = obj.model_copy(deep=True)
        return obj

    def get(self, obj_id: UUID) -> M:
        if obj_id not in self._items:
            raise NotFoundError(f"{self.entity_name} {obj_id} не найден")
        return self._items[obj_id].model_copy(deep=True)

    def list(self, offset: int = 0, limit: Optional[int] = None, **filters) -> list[M]:
        items = [i for i in self._items.values()
                 if all(getattr(i, k) == v for k, v in filters.items() if v is not None)]
        items = items[offset:]
        return [i.model_copy(deep=True) for i in (items[:limit] if limit else items)]

    def save(self, obj: M) -> M:
        if obj.id not in self._items:
            raise NotFoundError(f"{self.entity_name} {obj.id} не найден")
        self._items[obj.id] = obj.model_copy(deep=True)
        return obj


class DbRepo(Generic[M]):
    entity_name = "Объект"
    orm: Type = None          # ORM-класс (таблица)
    model: Type[M] = None     # доменная модель
    order_field: str = None   # поле сортировки списков

    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, obj: M) -> M:
        if self.db.get(self.orm, obj.id) is not None:
            raise ConflictError(f"{self.entity_name} {obj.id} уже существует")
        self.db.add(self.orm(**obj.model_dump()))
        self.db.commit()
        return obj

    def get(self, obj_id: UUID) -> M:
        row = self.db.get(self.orm, obj_id)
        if row is None:
            raise NotFoundError(f"{self.entity_name} {obj_id} не найден")
        return self.model.model_validate(row)

    def list(self, offset: int = 0, limit: Optional[int] = None, **filters) -> list[M]:
        query = self.db.query(self.orm).filter_by(
            **{k: v for k, v in filters.items() if v is not None})
        if self.order_field:
            query = query.order_by(getattr(self.orm, self.order_field))
        query = query.offset(offset)
        if limit:
            query = query.limit(limit)
        return [self.model.model_validate(r) for r in query.all()]

    def save(self, obj: M) -> M:
        if self.db.get(self.orm, obj.id) is None:
            raise NotFoundError(f"{self.entity_name} {obj.id} не найден")
        self.db.merge(self.orm(**obj.model_dump()))
        self.db.commit()
        return obj
