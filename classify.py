"""Правила: к какой IT-профессии относится вакансия и какие навыки в ней названы.

Правила намеренно простые (регулярные выражения): их легко прочитать,
проверить тестами и объяснить. Порядок ROLES важен: побеждает первое совпадение.
"""

import html
import re

# Слова похожи на IT, но вакансия не про IT: продажи, стройка, охрана, бухгалтерия.
NOT_IT = re.compile(
    r"продаж|продав|sales|торгов|недвижим|юрист|курьер|оператор|бухгалтер|кассир|кладовщик"
    r"|маркетолог|smm|копирайт|видеограф|монтаж|рекрут|\bhr\b|преподават|учител|professor|teacher"
    r"|\bпто\b|сметчик|строител|мебел|интерьер|\bкип|асу ?тп|business development|таргетолог"
    r"|работе с клиент|закуп|тендер|туризм|водител|логист|экономист|automotive|инструктор"
    r"|отдыха|салон\w*(?! красоты)|эпиляц|вкус|космет|лаборатор|табельщ|химчист|\bахо\b|медицинск|маркетинг|атлет|учебн",
    re.I,
)

ROLES = [
    ("QA / тестирование", r"\bqa\b|\baqa\b|тестировщ|\btest(er|ing)? ?(engineer|automation)|автотест"),
    ("DevOps / SRE", r"devops|\bsre\b|девопс|site reliability"),
    ("Fullstack", r"full[- ]?stack|фул+[- ]?стек"),
    ("ML / AI", r"machine learning|\bml\b|data scien|computer vision|\bnlp\b|\bllm\b"
                r"|(\bai\b|\bии\b).{0,20}(engineer|инженер|разработ|develop|программист|автоматиз)"
                r"|(engineer|инженер|разработчик|developer|архитектор).{0,20}(\bai\b|\bии\b)"),
    ("Data Engineer", r"data (platform )?engineer|инженер данных|\betl\b|\bdwh\b|big data|database|баз\w* данных|\bdba\b"),
    ("Разработка 1С", r"(программист|разработчик|developer|аналитик|консультант|сопровожд).{0,40}\b1 ?[сc]\b"
                      r"|\b1 ?[сc]\b.{0,12}(программист|разработчик|developer)"),
    ("Аналитик данных / BI", r"data analy|аналитик данных|data[- ]*аналитик|\bbi\b.{0,12}(аналит|analy|разраб|develop)"
                             r"|(аналитик|analyst|разработчик).{0,12}\bbi\b|продуктов\w+ аналит|product analy|аналитик sql"),
    ("Бизнес- / системный аналитик", r"(бизнес|системн\w+)[ -]*аналитик|(business|system)s? analy|it[- ]аналитик"),
    ("Информационная безопасность", r"информационн\w+ безопасн|кибербезопас|cyber|\bsoc\b|pentest|пентест|security engineer"),
    ("Mobile", r"\bios\b|android|flutter|react native|swift|kotlin|мобильн\w+ (разработ|прилож)|mobile dev"),
    ("Frontend", r"front[- ]?end|фронт[- ]?енд|\breact\b|\bvue\b|angular|(html|web|веб)[- ]*верстальщ"),
    ("Техподдержка", r"менеджер техническ\w+ поддерж"),
    ("Backend", r"back[- ]?end|б[эе]к[- ]?енд|\bpython\b|\bjava\b|\bphp\b|golang|\bgo\b|node\.?js|laravel|\.net\b|django|битрикс(?!.{0,5}администр)"),
    ("UX/UI и продуктовый дизайн", r"\bui\b|\bux\b|product designer|продуктов\w+ дизайн|веб[- ]?дизайн|web[- ]?design"),
    ("Product / Project manager в IT", r"product (manager|owner)|\bpm\b|scrum|продакт|(\bit\b|\bит\b|digital|цифров).{0,30}(project|проект)"
                                      r"|(project|проект).{0,30}(\bit\b|\bит\b|digital|цифров|автоматизац)"),
    ("Разработка (другое)", r"программист|software|разработчик(?!.{0,20}(проектн|документац|норматив|урок|курс|тур))|developer|engineering manager|\bunity\b|\bweb[- ]?(разраб|dev)|веб[- ]?разраб"),
    ("Сисадмин / сети", r"систем\w+ админ|\b(it|ит)[- ]*администратор|сисадмин|system admin|сетев\w+ (инженер|админ)|network (engineer|admin)|администратор (сет|сервер|баз)"),
    ("Техподдержка", r"техническ\w+ поддерж|техподдерж|help ?desk|service ?desk|\b(it|ит|айти)[- ]*(специалист|support|specialist|инженер)"
                     r"|специалист.{0,5}\b(it|ит)\b|support engineer"),
]
ROLES = [(name, re.compile(rx, re.I)) for name, rx in ROLES]

# Узкие профессии объединены в направления: в срезе по одной-двум вакансиям
# (например, DevOps) медианная зарплата ничего бы не значила.
GROUPS = {
    "QA / тестирование": "Тестирование (QA)",
    "DevOps / SRE": "Сисадмины, сети, DevOps",
    "Сисадмин / сети": "Сисадмины, сети, DevOps",
    "ML / AI": "ML / AI",
    "Data Engineer": "Аналитика и данные",
    "Аналитик данных / BI": "Аналитика и данные",
    "Бизнес- / системный аналитик": "Аналитика и данные",
    "Разработка 1С": "1С",
    "Информационная безопасность": "Информационная безопасность",
    "Mobile": "Разработка",
    "Fullstack": "Разработка",
    "Frontend": "Разработка",
    "Backend": "Разработка",
    "Разработка (другое)": "Разработка",
    "UX/UI и продуктовый дизайн": "UX/UI-дизайн",
    "Product / Project manager в IT": "Product / Project менеджмент",
    "Техподдержка": "Техподдержка",
}


def classify_role(title: str) -> str | None:
    """Профессия по названию вакансии или None, если это не IT."""
    title = html.unescape(title)
    if NOT_IT.search(title):
        return None
    for name, rx in ROLES:
        if rx.search(title):
            return name
    return None


# (навык, категория, шаблон). Границы (?<!\w) нужны, чтобы «Java» не находилась в «JavaScript».
SKILLS = [
    ("Python", "Языки", r"python|питон"),
    ("SQL", "Языки", r"sql(?!ite|alchemy)|(?:pl|t)[/-]sql"),
    ("JavaScript", "Языки", r"javascript|js"),
    ("TypeScript", "Языки", r"typescript"),
    ("Java", "Языки", r"java(?! ?script)"),
    ("C#/.NET", "Языки", r"[cс]#|\.net|asp\.net"),
    ("C++", "Языки", r"[cс]\+\+"),
    ("PHP", "Языки", r"php"),
    ("Go", "Языки", r"golang|go(?= ?(?:developer|разработ|,|/|\)))"),
    ("Kotlin", "Языки", r"kotlin"),
    ("Swift", "Языки", r"swift"),
    ("1С", "Языки", r"1 ?[сc](?:[: ]|$|\W)"),
    ("HTML/CSS", "Веб", r"html5?|css3?"),
    ("React", "Веб", r"react(?:\.?js)?(?! native)"),
    ("Vue", "Веб", r"vue(?:\.?js)?"),
    ("Angular", "Веб", r"angular"),
    ("Node.js", "Веб", r"node(?:\.?js)"),
    ("Next.js", "Веб", r"next\.?js"),
    ("Django", "Веб", r"django"),
    ("FastAPI", "Веб", r"fast ?api"),
    ("Spring", "Веб", r"spring"),
    ("Laravel", "Веб", r"laravel"),
    ("REST API", "Веб", r"rest(?:ful)?(?:[ -]?api)?|api"),
    ("Flutter", "Веб", r"flutter"),
    ("PostgreSQL", "Данные", r"postgre(?:s|sql)?"),
    ("MySQL", "Данные", r"mysql"),
    ("MS SQL", "Данные", r"ms ?sql|sql server"),
    ("MongoDB", "Данные", r"mongo(?:db)?"),
    ("Redis", "Данные", r"redis"),
    ("Kafka", "Данные", r"kafka"),
    ("Excel", "Данные", r"excel"),
    ("Power BI", "Данные", r"power ?bi"),
    ("Tableau", "Данные", r"tableau"),
    ("Pandas", "Данные", r"pandas"),
    ("Airflow", "Данные", r"airflow"),
    ("Machine Learning", "AI", r"machine learning|машинн\w+ обучен\w+|ml"),
    ("PyTorch/TensorFlow", "AI", r"pytorch|tensorflow"),
    ("LLM", "AI", r"llm|gpt|chatgpt|claude|openai|rag|langchain"),
    ("Git", "Инструменты", r"git(?:hub|lab)?"),
    ("Docker", "Инструменты", r"docker"),
    ("Kubernetes", "Инструменты", r"kubernetes|k8s"),
    ("CI/CD", "Инструменты", r"ci ?/ ?cd|jenkins"),
    ("Linux", "Инструменты", r"linux|ubuntu"),
    ("AWS/Azure/GCP", "Инструменты", r"aws|azure|gcp|google cloud"),
    ("Windows Server / AD", "Инструменты", r"windows server|active directory"),
    ("Сети (TCP/IP)", "Инструменты", r"tcp ?/ ?ip|vpn|dns|dhcp|cisco|mikrotik"),
    ("Настройка ПК и ПО", "Инструменты", r"(?:настройк|установк|ремонт)\w* (?:и (?:настройк|установк|ремонт)\w* )?(?:пк|по|компьютер\w*|windows)"),
    ("Helpdesk", "Инструменты", r"help ?desk|service ?desk|техническ\w+ поддержк\w+ пользовател\w+"),
    ("Тест-кейсы", "Инструменты", r"тест[- ]?кейс\w*|test cases?|чек-?лист\w*"),
    ("Jira", "Инструменты", r"jira"),
    ("Postman", "Инструменты", r"postman"),
    ("Selenium/Playwright", "Инструменты", r"selenium|playwright|cypress"),
    ("Figma", "Инструменты", r"figma"),
    ("BPMN/UML", "Инструменты", r"bpmn|uml"),
    ("Английский", "Языки общения", r"английск\w+|english"),
    ("Казахский", "Языки общения", r"казахск\w+|kazakh"),
]
CATEGORY = {name: cat for name, cat, _ in SKILLS}
SKILLS = [(name, re.compile(rf"(?<!\w)(?:{rx})(?!\w)", re.I)) for name, _, rx in SKILLS]


def strip_html(text: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", text)))


def extract_skills(text: str) -> list[str]:
    """Навыки из словаря, упомянутые в тексте. Каждый считается один раз."""
    text = strip_html(text)
    return [name for name, rx in SKILLS if rx.search(text)]
