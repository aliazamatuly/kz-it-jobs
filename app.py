"""Дашборд IT-рынка Казахстана.  Запуск: streamlit run app.py"""

import sqlite3
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

import queries as q

DB = Path(__file__).parent / "kz_jobs.db"
BLUE = "#2a78d6"
MIN_VACANCIES = 8  # меньше вакансий — выводы о направлении не делаем

st.set_page_config(page_title="IT-рынок Казахстана", page_icon="📊", layout="wide")


@st.cache_data
def load(db_mtime: float):
    """db_mtime в аргументах сбрасывает кеш, когда базу пересобрали."""
    con = sqlite3.connect(f"{DB.as_uri()}?mode=ro", uri=True)  # только чтение
    try:
        return q.read(con, q.DIRECTIONS), q.read(con, q.SKILL_SHARE), q.read(con, q.VACANCIES)
    finally:
        con.close()


def bars(df: pd.DataFrame, value: str, label: str, title: str, fmt: str, tooltip: list) -> alt.LayerChart:
    """Горизонтальные столбцы с подписанными значениями, по убыванию."""
    base = alt.Chart(df).encode(
        y=alt.Y(f"{label}:N", sort="-x", title=None, axis=alt.Axis(labelLimit=260, ticks=False, domain=False)),
        x=alt.X(f"{value}:Q", title=title, axis=None, scale=alt.Scale(domain=[0, float(df[value].max()) * 1.15])),
        tooltip=tooltip,
    )
    marks = base.mark_bar(color=BLUE, cornerRadiusEnd=4, size=18)
    text = base.mark_text(align="left", dx=6, fontSize=13, color="gray").encode(text=alt.Text(f"{value}:Q", format=fmt))
    return (marks + text).properties(height=30 * len(df) + 10)


def money(value: float) -> str:
    return f"{value:,.0f} ₸".replace(",", " ")


if not DB.exists():
    st.error("База не найдена. Сначала выполните: python build_db.py")
    st.stop()

directions, skill_share, vacancies = load(DB.stat().st_mtime)
reliable = directions[directions["vacancies"] >= MIN_VACANCIES]
small = directions[directions["vacancies"] < MIN_VACANCIES]["direction"].tolist()

st.title("IT-рынок Казахстана: куда идти новичку")
st.caption(
    f"{len(vacancies)} IT-вакансий hh.kz с указанной зарплатой, опубликованы "
    f"{vacancies['published_at'].min()} — {vacancies['published_at'].max()}."
)

tab_match, tab_market, tab_skills, tab_list = st.tabs(["Что мне подходит", "Рынок", "Навыки", "Вакансии"])

with tab_match:
    st.subheader("Отметьте, что вы уже умеете")
    mine = set(st.multiselect("Мои навыки", sorted(skill_share["skill"].unique()), key="mine",
                              placeholder="Например: Python, SQL, Git"))
    if not mine:
        st.info("Выберите хотя бы один навык, и здесь появится сравнение с требованиями направлений.")
    else:
        match = q.match_directions(skill_share[skill_share["direction"].isin(reliable["direction"])], mine)
        match = match.merge(reliable, on="direction")
        best = match.iloc[0]
        if best["match"] == 0:
            st.warning("Эти навыки редко встречаются в требованиях. Добавьте ещё несколько.")
        else:
            c1, c2, c3 = st.columns(3)
            c1.metric("Ближе всего", best["direction"])
            c2.metric("Покрытие требований", f"{best['match']:.0%}")
            c3.metric("Медиана зарплат, любой опыт", money(best["median_salary"]))
            if best["learn_next"]:
                st.markdown(f"**Что учить дальше:** {best['learn_next']}")
        st.altair_chart(bars(match, "match", "direction", "Покрытие", ".0%", [
            alt.Tooltip("direction", title="Направление"),
            alt.Tooltip("match", title="Покрытие", format=".0%"),
            alt.Tooltip("have", title="Уже есть"),
            alt.Tooltip("learn_next", title="Не хватает"),
        ]), width="stretch")
        st.dataframe(
            match[["direction", "have", "learn_next", "no_experience", "vacancies"]].rename(columns={
                "direction": "Направление", "have": "Уже есть", "learn_next": "Чего не хватает",
                "no_experience": "Вакансий без опыта", "vacancies": "Всего вакансий"}),
            hide_index=True, width="stretch")
        st.caption("Покрытие — доля типичных требований, которые вы закрываете. Частые требования весят больше. "
                   "Это ориентир для выбора, а не вероятность получить работу.")

with tab_market:
    c1, c2, c3 = st.columns(3)
    c1.metric("IT-вакансий", len(vacancies))
    c2.metric("Медианная зарплата", money(vacancies["salary_kzt"].median()))
    c3.metric("Готовы взять без опыта", f"{(vacancies['experience'] == 'Без опыта').mean():.0%}")

    st.subheader("Медианная зарплата при любом опыте, тыс. ₸ в месяц")
    pay = reliable.assign(k=reliable["median_salary"] / 1000)
    st.altair_chart(bars(pay, "k", "direction", "тыс. ₸", ",.0f", [
        alt.Tooltip("direction", title="Направление"),
        alt.Tooltip("k", title="Медиана, тыс. ₸", format=",.0f"),
        alt.Tooltip("with_salary", title="Вакансий в расчёте"),
    ]), width="stretch")

    st.subheader("Доля вакансий с опытом до 3 лет")
    st.altair_chart(bars(reliable, "junior_share", "direction", "Доля", ".0%", [
        alt.Tooltip("direction", title="Направление"),
        alt.Tooltip("junior_share", title="Опыт до 3 лет", format=".0%"),
        alt.Tooltip("no_experience", title="Из них совсем без опыта"),
        alt.Tooltip("vacancies", title="Всего вакансий"),
    ]), width="stretch")
    note = "В направлениях меньше 20 вакансий, поэтому цифры по ним приблизительные: " + ", ".join(
        reliable[reliable["vacancies"] < 20]["direction"]) + "."
    if small:
        note += f" Не показаны (меньше {MIN_VACANCIES} вакансий): {', '.join(small)}."
    st.caption(note)

with tab_skills:
    direction = st.selectbox("Направление", reliable["direction"], key="direction")
    total = int(reliable.set_index("direction").loc[direction, "vacancies"])
    st.subheader("Как часто просят навык")
    top = skill_share[skill_share["direction"] == direction].head(12)
    st.altair_chart(bars(top, "share", "skill", "Доля вакансий", ".0%", [
        alt.Tooltip("skill", title="Навык"),
        alt.Tooltip("share", title="Доля вакансий", format=".0%"),
        alt.Tooltip("mentions", title="Вакансий"),
    ]), width="stretch")
    st.caption(f"Посчитано по {total} вакансиям направления «{direction}».")

with tab_list:
    c1, c2 = st.columns(2)
    chosen = c1.multiselect("Направления", directions["direction"], key="list_directions", placeholder="Все")
    levels = [x for x in ["Без опыта", "1–3 года", "3–6 лет", "Более 6 лет"] if x in set(vacancies["experience"])]
    exp = c2.multiselect("Опыт", levels, key="list_experience", placeholder="Любой")
    shown = vacancies
    if chosen:
        shown = shown[shown["direction"].isin(chosen)]
    if exp:
        shown = shown[shown["experience"].isin(exp)]
    st.caption(f"Найдено: {len(shown)}")
    st.dataframe(
        shown.sort_values("salary_kzt", ascending=False)[
            ["title", "direction", "region", "experience", "salary_kzt", "skills", "link"]],
        hide_index=True, width="stretch",
        column_config={
            "title": "Вакансия", "direction": "Направление", "region": "Регион", "experience": "Опыт",
            "salary_kzt": st.column_config.NumberColumn("Зарплата, ₸", format="localized"),
            "skills": "Навыки", "link": st.column_config.LinkColumn("Ссылка", display_text="Открыть"),
        })

st.divider()
st.caption("Данные: HeadHunter Kazakhstan Jobs & Salary Dataset, December 2026 (Zhanibek Balabayev, CC BY 4.0). "
           "Валюта пересчитана по курсу Нацбанка РК на 10.12.2026.")
