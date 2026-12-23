import pytest

from classify import GROUPS, ROLES, classify_role, extract_skills


@pytest.mark.parametrize("title, role", [
    ("Тестировщик (QA Engineer)", "QA / тестирование"),
    ("Программист 1С", "Разработка 1С"),
    ("Программист 1C", "Разработка 1С"),  # латинская C
    ("Full-Stack разработчик - Most AI", "Fullstack"),
    ("Data-аналитик", "Аналитик данных / BI"),
    ("Старший системный администратор", "Сисадмин / сети"),
    ("Менеджер технической поддержки Битрикс 24", "Техподдержка"),
])
def test_it_titles(title, role):
    assert classify_role(title) == role


# Реальные названия, на которых ошибались первые версии правил.
@pytest.mark.parametrize("title", [
    "Инженер ПТО", "Архитектор-проектировщик", "Оператор 1С", "Курьер в IT компанию",
    "Менеджер по продажам IT-решений", "Разработчик вкусов кремовой кондитерки",
    "Администратор базы отдыха", "Администратор сети цветочных салонов",
    "Senior Manager Student Life &amp; Community", "Координатор Атлетов в Invictus GO",
])
def test_not_it_titles(title):
    assert classify_role(title) is None


def test_every_role_has_group():
    assert {name for name, _ in ROLES} == set(GROUPS)


def test_java_is_not_javascript():
    assert extract_skills("JavaScript, React") == ["JavaScript", "React"]
    assert "Java" in extract_skills("Java/Junit")


def test_sql_dialects_are_not_plain_sql():
    assert extract_skills("PostgreSQL и MySQL") == ["PostgreSQL", "MySQL"]


def test_html_is_stripped_and_skill_counted_once():
    assert extract_skills("<p>Python</p><b>python</b>&nbsp;Docker") == ["Python", "Docker"]
