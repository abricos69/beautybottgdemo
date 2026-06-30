"""Початкове наповнення БД послугами та прикладами майстрів."""
from .base import get_db
from .services import add_service
from .masters import add_master, link_service


async def seed_if_empty() -> None:
    """Заповнюємо БД послугами та парою майстрів (тільки при порожній БД)."""
    db = await get_db()
    async with db.execute("SELECT COUNT(*) AS c FROM services") as cur:
        row = await cur.fetchone()
        if row["c"] > 0:
            return

    hair_treat = "Лікування та відновлення волосся"
    hair_ext = "Нарощування волосся"
    nails = "Манікюр і педикюр"

    # (name, price, duration, category, description)
    services = [
        ("Випадіння волосся (алопеція)", 700, 60, hair_treat, "Діагностика та курс лікування"),
        ("Ламкість і сухість волосся", 600, 60, hair_treat, "Відновлювальні процедури"),
        ("Лупа (суха або жирна)", 550, 60, hair_treat, "Лікування шкіри голови"),
        ("Свербіж або печіння шкіри голови", 550, 60, hair_treat, "Діагностика та лікування"),
        ("Капсульне нарощування", 8000, 240, hair_ext, "від 8000 грн"),
        ("Зняття капсульного волосся", 2000, 120, hair_ext, "від 2000 грн"),
        ("Мікрокапсульне нарощування", 10000, 300, hair_ext, "від 10000 грн"),
        ("Манікюр обрізний", 350, 60, nails, ""),
        ("Манікюр апаратний/комбінований", 450, 90, nails, ""),
        ("Педикюр апаратний/комбінований", 600, 90, nails, ""),
        ("Гелеве нарощування нігтів", 800, 120, nails, ""),
    ]

    service_ids: dict[str, int] = {}
    for name, price, duration, category, descr in services:
        service_ids[name] = await add_service(name, price, duration, category, descr)

    anna = await add_master("Анна (волосся)")
    maria = await add_master("Марія (нігті)")

    for name, _price, _dur, category, _descr in services:
        if category in (hair_treat, hair_ext):
            await link_service(anna, service_ids[name])
        if category == nails:
            await link_service(maria, service_ids[name])
