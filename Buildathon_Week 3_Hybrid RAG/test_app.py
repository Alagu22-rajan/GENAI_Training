import os
from unittest.mock import patch

os.environ["OPENAI_API_KEY"] = ""
from streamlit.testing.v1 import AppTest
from engine import Index
from semantic import Semantic
from scrape import FILE
from assistant_flow import Ranker, retrieve, respond
from compare import QUESTIONS

db = Index(FILE.read_text(encoding="utf8"))
sem = Semantic(db.docs)
r = Ranker()
for vector, graph in [(sem, False), (None, True), (sem, True)]:
    for q, target in [
        (QUESTIONS[0], "S05.4"),
        (QUESTIONS[1], "S05.4"),
        ("Distribution subsidy for hybrid rice seeds", "S05.5"),
        ("Seed Village eligibility", "S04.2"),
        ("What is the tractor hire charge?", "S07.7"),
        (
            "What is the subsidy for purchasing a BMW car under Tamil Nadu paddy schemes?",
            None,
        ),
        ("capital of France", None),
    ]:
        d = retrieve(db, q, vector, graph, r, 5)
        assert len(d["trace"]) <= 3
        assert (d["ids"] or [None])[0] == target, (q, d)
    assert (
        len(retrieve(db, "List state level schemes", vector, graph, r, 5)["ids"]) == 10
    )
    print("Passed mode", bool(vector), graph, flush=True)
d = retrieve(db, QUESTIONS[0], sem, True, r, 5)
with patch("assistant_flow.OpenAI") as client:
    create = client.return_value.chat.completions.create
    from types import SimpleNamespace as NS

    def reply(text):
        return NS(choices=[NS(message=NS(content=text))])

    create.side_effect = [
        reply("Example [S05.4]"),
        reply("PASS"),
        reply("Wrong [S09.2]"),
        reply("Example [S05.4]"),
        reply("FAIL"),
    ]
    assert respond(db, QUESTIONS[0], d, "mock", "mock")[1].startswith("AI review")
    for i in range(2):
        assert "failed" in respond(db, QUESTIONS[0], d, "mock", "mock")[1]
app = AppTest.from_file("app.py", default_timeout=100).run()
assert len(app.toggle) == 2 and not app.exception
app.chat_input[0].set_value(QUESTIONS[1]).run()
assert "S05.4" in str(app.markdown) or "S05.4" in app.session_state["paddy_chat"][-1][3]
app.toggle[0].set_value(False).run()
app.chat_input[0].set_value("Seed Village contact").run()
assert not app.exception
app.toggle[1].set_value(False).run()
assert app.chat_input[0].disabled and not app.exception
print("Passed UI and mocked review")
