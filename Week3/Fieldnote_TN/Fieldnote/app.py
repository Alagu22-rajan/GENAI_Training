import os, json
from pathlib import Path
import requests
import streamlit as st

st.set_page_config(page_title="Fieldnote • Tamil Nadu", page_icon="🌾", layout="wide")
API = os.getenv("API_URL", "http://127.0.0.1:8000")
st.markdown(
    """<style>
.block-container{max-width:1080px;padding-top:3.6rem}
[data-testid=stSidebar]{border-right:1px solid #748e8536}
h1,h2,h3{letter-spacing:-.04em}
[data-testid=stButton] button,[data-testid=stLinkButton] a{border-radius:12px}
.hero{background:linear-gradient(106deg,#0b3936,#126957);border-radius:22px;color:white;padding:31px 34px;position:relative;overflow:hidden;margin-bottom:8px}
.hero:after{content:'';position:absolute;width:380px;height:350px;top:-50px;right:-95px;border-radius:47%;transform:rotate(30deg);background:repeating-radial-gradient(ellipse at 75% 65%,transparent 0 12px,#9aeac342 13px 14px);pointer-events:none}
.hero h1{color:white;font-family:Georgia,serif;font-size:clamp(31px,4vw,48px);font-weight:400;padding:12px 0;position:relative;z-index:1}
.hero div{font-size:14px;color:#dcf4ec;position:relative;z-index:1}
.eyebrow{font-size:11px;font-weight:700;letter-spacing:.17em;color:#ace8ca}
@media(max-width:700px){.hero{padding:22px}.hero:after{opacity:.3}}
</style>""",
    unsafe_allow_html=True,
)


def call(path, body=None):
    with requests.Session() as session:
        session.trust_env = False
        r = session.request(
            "POST" if body else "GET", API + path, json=body, timeout=(4, 95)
        )
        r.raise_for_status()
        return r.json()


state = st.session_state
state.setdefault("turns", [])
with st.sidebar:
    st.title("🌿 Fieldnote")
    st.caption("TAMIL NADU  /  SCHEME FINDER")
    if st.button("＋  New conversation", use_container_width=True):
        state.turns = []
    view = st.radio("Workspace", ["Ask", "Quality report"], horizontal=True)
try:
    stats = call("/stats")
    options = call("/filters")
except requests.RequestException:
    st.error(
        "Scheme service unavailable. Start the FastAPI backend and check /ready, then retry."
    )
    if st.button("Retry connection"):
        st.rerun()
    st.stop()
demo = stats["mode"] == "demo"
with st.sidebar:
    st.divider()
    language = st.selectbox("Answer language", ["Auto", "English", "Tamil"], disabled=demo)
    st.caption("Language selection requires live mode." if demo else "Auto uses Tamil for questions containing Tamil script. For best search results, ask in English and select Tamil for a Tamil answer.")
    st.subheader("Refine results")
    chosen = {}
    if st.button("Reset filters"):
        for key in options:
            state.pop(key, None)
        state.pop("limit", None)
    for key, values in options.items():
        if values:
            chosen[key] = st.selectbox(
                key.replace("_", " ").title(), ["All"] + values, key=key
            )
    filters = {k: v for k, v in chosen.items() if v != "All"}
    k = st.slider("Maximum sources", 1, 10, 5, key="limit")
    st.caption(
        "Each question runs independently. Include the scheme name in follow-ups."
    )
    with st.expander("Service details"):
        st.table([{"Service":k,"Value":str(v)} for k,v in stats.items()])
        st.caption(
            "Configuration and startup checks only. Model access is tested on request."
        )
    st.caption(
        "Independent learning project • Confirm current terms on government pages."
    )
if view == "Quality report":
    st.title("Retrieval quality")
    report = Path("reports/evaluation.json")
    if not report.exists():
        st.info(
            "No evaluation run yet. Run the separate evaluation command to create a report."
        )
    else:
        data = json.loads(report.read_text(encoding="utf8"))
        st.caption(data["date"] + " • " + data["mode"] + " • " + data["version"])
        summary = data["summary"]
        for col, label, value in zip(
            st.columns(4),
            ["Passed", "Recall @ 5", "MRR", "P95 latency"],
            [
                str(summary["passed"]) + " / " + str(summary["total"]),
                summary["Recall_at_5"],
                summary["MRR"],
                str(summary["p95_ms"]) + " ms",
            ],
        ):
            col.metric(label, value)
        st.caption(
            "DeepEval requested · 0.70 threshold"
            if summary["judge_requested"]
            else "Deterministic checks only · DeepEval skipped"
        )
        import pandas as pd

        st.bar_chart(
            pd.DataFrame(data["cases"]), x="id", y="ms", y_label="Milliseconds"
        )
        st.dataframe(data["cases"], hide_index=True)
        st.download_button("Download JSON", report.read_bytes(), "evaluation.json")
        st.download_button(
            "Download CSV", report.with_suffix(".csv").read_bytes(), "evaluation.csv"
        )
    st.stop()

st.markdown(
    f"""<section class="hero"><span class="eyebrow">TAMIL NADU &nbsp; / &nbsp; AGRICULTURE</span>
<h1>Find support for your work.</h1><div>{stats["records"]} schemes &nbsp; · &nbsp; {stats["departments"]} department{"s" if stats["departments"] != 1 else ""} &nbsp; · &nbsp; {"Offline demo · saved data" if demo else "Live search · Neo4j"}</div></section>""",
    unsafe_allow_html=True,
)
st.caption(
    (
        "Offline extracts from a saved snapshot. No OpenAI calls."
        if demo
        else "Your question and selected records go to OpenAI. Avoid personal details."
    )
    + "  •  Last refresh: "
    + stats["refreshed"]
)
q = None
if not state.turns:
    st.subheader("Start with a question")
    for col, (title, query) in zip(
        st.columns(3),
        [
            ("Gypsum subsidy", "What is the subsidy for gypsum?"),
            (
                "Farmer training",
                "What funding is available for farmer training and how do I apply?",
            ),
            (
                "Seed production",
                "What financial support covers certified seed production?",
            ),
        ],
    ):
        if col.button(title, use_container_width=True):
            q = query
    st.caption(
        "Or ask about equipment, oilseeds, water pipes or manufacturing support."
    )


def show(q, r):
    st.caption("YOUR QUESTION")
    st.text(q)
    with st.container(border=True):
        st.caption(
            f"{r['mode'].upper()}   /   {r['ms']} ms   •   {len(r['records'])} matches   •   Input {r['rails']['input']}   /   Output {r['rails']['output']}"
        )
        if r["status"] == "answered":
            st.text(r["answer"])
        else:
            st.info(r["answer"])
        if r["cited"]:
            st.caption("CITED GOVERNMENT PAGES")
        for n in r["cited"]:
            record = r["records"][n - 1]
            e = record["evidence"]
            st.link_button(f"[{n}]  {e['scheme_name']}  ↗", record["url"])
            st.caption(
                " · ".join(
                    e.get(field, "")
                    for field in ["department", "beneficiaries", "benefit_type"]
                )
            )
        if r["records"]:
            with st.expander("How this answer was found"):
                st.write(
                    "Local word overlap weighted toward titles, then saved graph links."
                    if r["mode"] == "demo"
                    else "Neo4j vector similarity, then connected records. Scores are not confidence estimates."
                )
                st.table([{"Stage": key, "Seconds": f"{value/1000:.3f}"} for key,value in r["stages"].items()])
                st.caption("Embedding is included in search time. Evidence check includes all checked records.")
                st.caption(f"Total {r['ms']/1000:.2f} s  •  Tokens {r['tokens'] or '—'}  •  Request {r['id']}")
                if r["filters"]:
                    st.text(" · ".join(f"{k}: {v}" for k,v in r["filters"].items()))
                for a in r["records"]:
                    st.text(
                        f"{a['ref']}   {a['evidence']['scheme_name']}  ·  {a['score']}  ·  "
                        + ("cited" if a["ref"] in r["cited"] else "retrieved")
                    )
            with st.expander("Explore graph connections"):
                choices = [x["evidence"] for x in r["records"]]
                item = st.selectbox(
                    "Select a scheme",
                    choices,
                    format_func=lambda e: e["scheme_name"],
                    key=r["id"],
                )
                paths = item.get("paths", [])
                if paths:
                    quote = lambda s: json.dumps(s, ensure_ascii=False)
                    lines = [
                        f's [label={quote(item["scheme_name"])},style=filled,fillcolor="#b9edda"]'
                    ]
                    for i, (rel, v) in enumerate(paths):
                        lines.append(
                            f"n{i} [label={quote(v)}]; s -> n{i} [label={quote(rel)}]"
                        )
                    st.graphviz_chart(
                        "digraph {node [shape=box];" + ";".join(lines) + "}"
                    )
                    st.table([dict(Relationship=a, Value=b) for a, b in paths])
            with st.expander("Supporting evidence"):
                records = r["records"]
                cited = set(r["cited"])
                order = sorted(range(len(records)), key=lambda i: records[i]["ref"] not in cited)
                def label(i):
                    x = records[i]
                    kind = "Cited" if x["ref"] in cited else "Retrieved only"
                    return f"[{x['ref']}] {kind} · {x['evidence']['scheme_name']}"
                st.caption(f"{len(cited)} cited in the answer  •  {len(records) - len(cited)} retrieved only")
                index = st.selectbox("View one scheme", order, format_func=label, key="source-"+r["id"])
                item = records[index]
                e = item["evidence"]
                st.caption("FUNDING AS RECORDED")
                st.text(e.get("funding_pattern") or "No separate funding field. Check the description below.")
                for field, name in [("description","Description"),("eligibility","Eligibility"),
                                    ("how_to_apply","How to apply")]:
                    if e.get(field):
                        st.markdown("**"+name+"**")
                        st.text(e[field])
                rows = [{"Field":name, "Value":str(e[field])} for field,name in [
                    ("beneficiaries","Beneficiaries"),("department","Department"),
                    ("benefit_type","Benefit type"),("sponsored_by","Sponsor"),("district","District")] if e.get(field)]
                if rows:
                    st.table(rows)
                st.link_button("Open government record",item["url"],key="visit-"+r["id"])
                st.download_button("Download all evidence (JSON)", json.dumps(records, ensure_ascii=False, indent=2),
                                   file_name="evidence-"+r["id"]+".json", mime="application/json",
                                   key="download-"+r["id"],on_click="ignore")
        st.caption("Check the linked page for current eligibility and deadlines.")


for previous, r in state.turns:
    show(previous, r)
q = st.chat_input("Ask about a scheme, benefit or application…", max_chars=600) or q
if q:
    try:
        with st.spinner("Checking the question and finding evidence…"):
            response = call("/ask", dict(question=q, filters=filters, top_k=k, language=language))
        state.turns.append(
            (q if response["status"] != "blocked" else "Input withheld", response)
        )
        st.rerun()
    except requests.RequestException:
        st.error(
            "Search unavailable. Check the API log and retry. Your request was not resubmitted."
        )
