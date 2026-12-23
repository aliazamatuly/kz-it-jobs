"""Все SQL-запросы дашборда в одном месте."""

import sqlite3

import pandas as pd

# В SQLite нет функции MEDIAN, поэтому нумеруем зарплаты внутри группы
# и берём одну центральную строку (или среднее двух).
DIRECTIONS = """
WITH ranked AS (
    SELECT direction, salary_kzt,
           ROW_NUMBER() OVER (PARTITION BY direction ORDER BY salary_kzt) AS rn,
           COUNT(*)     OVER (PARTITION BY direction)                     AS cnt
    FROM vacancies
    WHERE salary_kzt IS NOT NULL
),
medians AS (
    SELECT direction, AVG(salary_kzt) AS median_salary, MAX(cnt) AS with_salary
    FROM ranked
    WHERE rn IN ((cnt + 1) / 2, (cnt + 2) / 2)
    GROUP BY direction
)
SELECT v.direction,
       COUNT(*)                                                        AS vacancies,
       m.median_salary,
       COALESCE(m.with_salary, 0)                                      AS with_salary,
       SUM(v.experience = 'Без опыта')                                 AS no_experience,
       1.0 * SUM(v.experience IN ('Без опыта', '1–3 года')) / COUNT(*) AS junior_share
FROM vacancies v
LEFT JOIN medians m USING (direction)
GROUP BY v.direction
ORDER BY vacancies DESC
"""

# Доля вакансий направления, где назван навык.
SKILL_SHARE = """
SELECT v.direction, s.skill, s.category,
       COUNT(*)                   AS mentions,
       1.0 * COUNT(*) / t.total   AS share
FROM vacancy_skills s
JOIN vacancies v ON v.id = s.vacancy_id
JOIN (SELECT direction, COUNT(*) AS total FROM vacancies GROUP BY direction) t
  ON t.direction = v.direction
GROUP BY v.direction, s.skill
ORDER BY v.direction, share DESC, s.skill
"""

VACANCIES = """
SELECT v.*, COALESCE(GROUP_CONCAT(s.skill, ', '), '') AS skills
FROM vacancies v
LEFT JOIN vacancy_skills s ON s.vacancy_id = v.id
GROUP BY v.id
"""


def read(con: sqlite3.Connection, sql: str) -> pd.DataFrame:
    return pd.read_sql_query(sql, con)


def match_directions(skill_share: pd.DataFrame, mine: set[str], min_share: float = 0.15) -> pd.DataFrame:
    """Насколько мои навыки покрывают типичные требования каждого направления.

    Учитываются навыки из min_share+ вакансий. Вес навыка = доля вакансий, где
    его просят, поэтому знать частое требование важнее, чем редкое.
    """
    rows = []
    for direction, g in skill_share[skill_share["share"] >= min_share].groupby("direction"):
        g = g.sort_values("share", ascending=False)
        have = g["skill"].isin(mine)
        rows.append({
            "direction": direction,
            "match": g.loc[have, "share"].sum() / g["share"].sum(),
            "have": ", ".join(g.loc[have, "skill"]),
            "learn_next": ", ".join(g.loc[~have, "skill"].head(4)),
        })
    return pd.DataFrame(rows).sort_values("match", ascending=False, ignore_index=True)
