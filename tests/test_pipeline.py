import sqlite3

import pandas as pd
import pytest

import queries as q
from build_db import SCHEMA, salary_kzt


@pytest.mark.parametrize("low, high, currency, expected", [
    (200_000, 400_000, "KZT", 300_000),
    (300_000, float("nan"), "KZT", 300_000),
    (1000, 1000, "USD", 469_480),
    (8_500, 10_000, "KZT", None),        # оплата за смену
    (float("nan"), float("nan"), "KZT", None),
    (100, 200, "BYN", None),             # курса нет, не угадываем
])
def test_salary(low, high, currency, expected):
    assert salary_kzt(low, high, currency) == (pytest.approx(expected) if expected else None)


@pytest.fixture
def con():
    con = sqlite3.connect(":memory:")
    con.executescript(SCHEMA)
    rows = [(1, "A", 100, "Без опыта"), (2, "A", 200, "1–3 года"), (3, "A", 900, "3–6 лет"),
            (4, "B", 100, "3–6 лет"), (5, "B", 300, "3–6 лет"), (6, "C", None, None)]
    con.executemany("INSERT INTO vacancies (id, country, title, role, direction, salary_kzt, experience) "
                    "VALUES (?, 'KZ', 't', 'r', ?, ?, ?)", rows)
    con.executemany("INSERT INTO vacancy_skills VALUES (?, ?, 'x')", [(1, "SQL"), (2, "SQL"), (3, "Git")])
    yield con
    con.close()


def test_sql_median(con):
    d = q.read(con, q.DIRECTIONS).set_index("direction")
    assert d.loc["A", "median_salary"] == 200     # нечётное число строк
    assert d.loc["B", "median_salary"] == 200     # чётное: среднее двух центральных
    assert pd.isna(d.loc["C", "median_salary"])   # зарплат нет, но направление не потерялось
    assert d.loc["A", "junior_share"] == pytest.approx(2 / 3)


def test_skill_share(con):
    s = q.read(con, q.SKILL_SHARE).set_index("skill")
    assert s.loc["SQL", "share"] == pytest.approx(2 / 3)


def test_match(con):
    m = q.match_directions(q.read(con, q.SKILL_SHARE), {"SQL"})
    assert m.loc[0, "match"] == pytest.approx(2 / 3)
    assert m.loc[0, "learn_next"] == "Git"
