"""Daily reflection business logic."""

from datetime import date

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Reflection
from app.schemas.reflection import ReflectionUpsert


class FutureReflectionError(Exception):
    """Raised when a reflection targets a date after today."""


def _today() -> date:
    return date.today()


async def get_reflection(
    session: AsyncSession, user_id: int, reflection_date: date
) -> Reflection | None:
    """Return one owned reflection for a date, if it exists."""

    return await session.scalar(
        select(Reflection)
        .where(
            Reflection.user_id == user_id,
            Reflection.reflection_date == reflection_date,
        )
        .execution_options(populate_existing=True)
    )


async def list_reflections(
    session: AsyncSession,
    user_id: int,
    *,
    from_date: date | None = None,
    to_date: date | None = None,
    limit: int = 90,
) -> list[Reflection]:
    """Return the account's reflections, newest date first."""

    statement = (
        select(Reflection)
        .where(Reflection.user_id == user_id)
        .order_by(Reflection.reflection_date.desc(), Reflection.id.desc())
        .limit(limit)
    )
    if from_date is not None:
        statement = statement.where(Reflection.reflection_date >= from_date)
    if to_date is not None:
        statement = statement.where(Reflection.reflection_date <= to_date)
    return list((await session.scalars(statement)).all())


async def delete_reflection(
    session: AsyncSession, user_id: int, reflection_date: date
) -> bool:
    """Delete one owned reflection for a date; return whether it existed."""

    reflection = await get_reflection(session, user_id, reflection_date)
    if reflection is None:
        return False
    await session.delete(reflection)
    await session.commit()
    return True


async def upsert_reflection(
    session: AsyncSession,
    user_id: int,
    reflection_date: date,
    payload: ReflectionUpsert,
    *,
    today: date | None = None,
) -> Reflection:
    """Create or replace the account's reflection for one date."""

    current_day = today or _today()
    if reflection_date > current_day:
        raise FutureReflectionError

    values = payload.model_dump()
    reflection = await get_reflection(session, user_id, reflection_date)
    if reflection is None:
        reflection = Reflection(
            user_id=user_id,
            reflection_date=reflection_date,
            **values,
        )
        session.add(reflection)
        try:
            await session.commit()
        except IntegrityError:
            # A parallel save created the row first; replace its contents.
            await session.rollback()
            reflection = await get_reflection(session, user_id, reflection_date)
            assert reflection is not None
            for field, value in values.items():
                setattr(reflection, field, value)
            await session.commit()
    else:
        for field, value in values.items():
            setattr(reflection, field, value)
        await session.commit()

    await session.refresh(reflection)
    return reflection
