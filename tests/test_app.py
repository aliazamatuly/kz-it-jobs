from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).parent.parent / "app.py")


def test_app_opens_and_matches_skills():
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    at.multiselect(key="mine").select("SQL").select("Python").run()
    assert not at.exception
    assert at.metric[0].label == "Ближе всего"


def test_filters():
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.multiselect(key="list_experience").select("Без опыта").run()
    at.selectbox(key="direction").select("ML / AI").run()
    assert not at.exception
