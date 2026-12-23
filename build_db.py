"""ETL: датасет вакансий -> чистая база kz_jobs.db.

Запуск:  python build_db.py
Чтобы добавить другую страну СНГ, допишите источник в SOURCES.
"""

import hashlib
import sqlite3
import urllib.request
from pathlib import Path

import pandas as pd

from classify import CATEGORY, GROUPS, classify_role, extract_skills

ROOT = Path(__file__).parent
DB = ROOT / "kz_jobs.db"

SOURCES = [
    {
        "country": "Казахстан",
        "file": "vacancies_2026_december.parquet",
        "url": "https://huggingface.co/datasets/chagatai-htr/headhunter-kazakhstan-all-regions-2026-2027"
               "/resolve/main/vacancies_2026_december.parquet",
        "sha256": "6c0affa3e9c921ba8670bbb54e889669988aaa933a7abb871426dd564689af7a",
    }
]

# Официальные курсы Нацбанка РК на дату сбора данных, 10.12.2026.
# https://nationalbank.kz/rss/get_rates.cfm?fdate=10.12.2026
KZT_RATE = {"KZT": 1.0, "USD": 469.48, "EUR": 510.18}

# Меньше этой суммы за месяц не платят на полной ставке: это оплата за смену или опечатка.
MIN_MONTHLY_KZT = 70_000

EXPERIENCE = {
    "noExperience": "Без опыта",
    "between1And3": "1–3 года",
    "between3And6": "3–6 лет",
    "moreThan6": "Более 6 лет",
}
TEXT_COLUMNS = ["name", "key_skills", "requirement", "responsibility", "description"]

SCHEMA = """
CREATE TABLE vacancies (
    id           INTEGER PRIMARY KEY,
    country      TEXT NOT NULL,
    title        TEXT NOT NULL,
    role         TEXT NOT NULL,
    direction    TEXT NOT NULL,
    region       TEXT,
    experience   TEXT,
    salary_kzt   REAL,
    published_at TEXT,
    link         TEXT
);
CREATE TABLE vacancy_skills (
    vacancy_id INTEGER NOT NULL REFERENCES vacancies(id),
    skill      TEXT NOT NULL,
    category   TEXT NOT NULL,
    PRIMARY KEY (vacancy_id, skill)
);
CREATE INDEX idx_direction ON vacancies(direction);
CREATE INDEX idx_skill ON vacancy_skills(skill);
"""


def load(source: dict) -> pd.DataFrame:
    path = ROOT / "data" / source["file"]
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        print("Скачиваю", source["url"])
        urllib.request.urlretrieve(source["url"], path)
    if hashlib.sha256(path.read_bytes()).hexdigest() != source["sha256"]:
        raise ValueError(f"{path.name}: контрольная сумма не совпала, файл повреждён или изменился")
    return pd.read_parquet(path).assign(country=source["country"])


def salary_kzt(low: float, high: float, currency: str) -> float | None:
    """Одна цифра в тенге: середина вилки или та граница, что указана."""
    bounds = [x for x in (low, high) if pd.notna(x)]
    if not bounds or currency not in KZT_RATE:
        return None
    value = sum(bounds) / len(bounds) * KZT_RATE[currency]
    return value if value >= MIN_MONTHLY_KZT else None


def transform(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    df = raw.assign(role=raw["name"].map(classify_role)).dropna(subset=["role"])
    # Одну вакансию часто публикуют отдельно в каждом городе.
    df = df.drop_duplicates(["name", "salary_from", "salary_to", "currency", "requirement", "key_skills"])

    skills = [
        (row.id, skill, CATEGORY[skill])
        for row, text in zip(df.itertuples(), df[TEXT_COLUMNS].fillna("").agg(" \n ".join, axis=1))
        for skill in extract_skills(text)
    ]
    vacancies = pd.DataFrame({
        "id": df["id"],
        "country": df["country"],
        "title": df["name"].str.strip().str.replace("&amp;", "&"),
        "role": df["role"],
        "direction": df["role"].map(GROUPS),
        "region": df["area"],
        "experience": df["experience"].map(EXPERIENCE),
        "salary_kzt": [salary_kzt(*x) for x in zip(df["salary_from"], df["salary_to"], df["currency"])],
        "published_at": df["published_at"].str[:10],
        "link": df["link"],
    })
    return vacancies, pd.DataFrame(skills, columns=["vacancy_id", "skill", "category"])


def main() -> None:
    raw = pd.concat([load(s) for s in SOURCES], ignore_index=True)
    vacancies, skills = transform(raw)
    DB.unlink(missing_ok=True)
    con = sqlite3.connect(DB)
    con.executescript(SCHEMA)
    vacancies.to_sql("vacancies", con, if_exists="append", index=False)
    skills.to_sql("vacancy_skills", con, if_exists="append", index=False)
    con.commit()
    con.close()
    print(f"Всего вакансий: {len(raw)}, из них IT: {len(vacancies)}, упоминаний навыков: {len(skills)}")


if __name__ == "__main__":
    main()
