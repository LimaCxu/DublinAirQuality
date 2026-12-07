"""
Refer this repository fastapi-boilerplate: https://github.com/aJustDev/fastapi-boilerplate/tree/main
"""
from sqlalchemy import inspect, literal_column, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.utils.postgresql import Base


class DBCRUD[T: Base]:
    def __init__(self, session: AsyncSession, model: type[T]):
        self.session = session
        self.model = model

    async def create(self, row: T) -> T:
        self.session.add(row)
        await self.session.flush()
        await self.session.refresh(row)
        return row

    async def get_one(self, **filters) -> T | None:
        if not filters:
            raise ValueError("please input filters")

        statement = select(self.model).filter_by(**filters)
        result = await self.session.scalars(statement)
        return result.one_or_none()

    async def get_all(self, *, order_by=None, **filters) -> list[T]:
        statement = select(self.model).filter_by(**filters)

        if order_by is not None:
            statement = statement.order_by(order_by)

        result = await self.session.scalars(statement)
        return list(result.all())

    async def update(self, row: T, changes: dict) -> T:
        mapper = inspect(self.model)
        primary_keys = {
            mapper.get_property_by_column(column).key
            for column in mapper.primary_key
        }
        editable = set(mapper.column_attrs.keys()) - primary_keys

        invalid = changes.keys() - editable
        if invalid:
            raise ValueError(f"these fileds cannot modified: {', '.join(sorted(invalid))}")

        for key, value in changes.items():
            setattr(row, key, value)

        await self.session.flush()
        return row

    async def delete(self, row: T) -> None:
        await self.session.delete(row)
        await self.session.flush()

    async def create_many(self, rows: list[dict], *, conflict_constraint: str) -> int:
        if not rows:
            return 0

        statement = (
            insert(self.model)
            .on_conflict_do_nothing(constraint=conflict_constraint)
            .returning(literal_column("1"))
        )
        result = await self.session.scalars(statement, rows)
        return len(result.all())