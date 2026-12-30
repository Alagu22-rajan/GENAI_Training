import os
import textwrap
import graphviz
import streamlit as st
from dotenv import load_dotenv
from engine import Index
from semantic import Semantic
from scrape import FILE, URL

load_dotenv()
st.set_page_config(page_title="Paddy | TNAU", page_icon="🌾", layout="wide")


@st.cache_resource
def build(content):
    return Index(content)


from assistant_flow import Ranker, retrieve, respond


@st.cache_resource
def vectors(content):
    return Semantic(build(content).docs)


@st.cache_resource
def reranker():
    try:
        return Ranker()
    except Exception:
        return None


def diagram(ids):
    dot = graphviz.Digraph(
        graph_attr={"rankdir": "LR", "bgcolor": "transparent", "nodesep": "0.24"}
    )
    dot.attr(
        "node",
        shape="box",
        style="rounded,filled",
        fontname="Arial",
        fontsize="11",
        color="#c1d7cc",
        fontcolor="#163d32",
    )
    dot.attr("edge", color="#89a99b", fontname="Arial", fontsize="10")
    for fid in ids:
        sid = fid.split(".")[0]
        scope, title = db.names[sid]
        node = next(n for n, e in db.graph[sid].items() if e["id"] == fid)
        label, value = node
        dot.node(sid, textwrap.fill(title, 29), fillcolor="#d6f1e3")
        dot.node(
            fid,
            fid + "\n" + textwrap.fill(textwrap.shorten(value, 110), 36),
            fillcolor="#fff3d6",
        )
        dot.edge(sid, fid, label=label)
    st.graphviz_chart(dot)


md = FILE.read_text(encoding="utf8")
db = build(md)
history = st.session_state.setdefault("paddy_chat", [])
with st.sidebar:
    st.caption("TNAU  /  PADDY")
    st.header("Search settings")
    vector = st.toggle("Vector RAG", True, help="MiniLM embeddings and FAISS search")
    graph = st.toggle("Knowledge Graph", True, help="NetworkX scheme relationships")
    mode = (
        "Hybrid"
        if graph and vector
        else "Vector RAG" if vector else "Knowledge Graph" if graph else "Off"
    )
    st.info("Active mode · " + mode)
    k = st.slider("Maximum facts in answer context", 1, 10, 5)
    st.caption("Scheme lists include every matching title.")
    key = os.getenv("OPENAI_API_KEY") or st.text_input(
        "OpenAI API key", type="password"
    )
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    st.caption(
        "OpenAI generation and review · question and facts sent to OpenAI"
        if key
        else "Local source excerpts · no API calls"
    )
    st.divider()
    st.subheader("System status")
    st.write(f"{len(db.names)} entries · {len(db.docs)} facts")
    st.caption(f"NetworkX · {len(db.graph)} nodes · {db.graph.size()} edges")
    sem = None
    if vector:
        try:
            with st.spinner("Preparing FAISS · first use downloads MiniLM"):
                sem = vectors(md)
            st.caption(f"FAISS ready · {sem.index.ntotal} vectors")
        except Exception:
            st.error(
                "MiniLM unavailable. Turn Vector RAG off to use graph search or check your Hugging Face connection."
            )
    ranker = None
    if graph or sem:
        with st.spinner("Preparing cross-encoder · first use downloads about 91 MB"):
            ranker = reranker()
        if ranker:
            st.caption("Cross-encoder ready")
        else:
            st.warning(
                "Reranker unavailable. Using retrieval order. Restart to retry download."
            )
    if st.button("Clear chat"):
        history.clear()
        st.rerun()

st.caption("TAMIL NADU   /   AGRICULTURE")
st.title("🌾 Paddy schemes chatbot")
st.markdown(
    f"Answers use the [TNAU Agritech Portal]({URL}). Verify current benefits with the department because these records include historical rates."
)
disabled = mode == "Off" or (vector and sem is None)
if mode == "Off":
    st.info("Enable at least one search method.")
q = None
examples = {
    "Seed incentive": "What is the production incentive for hybrid rice seeds?",
    "Officials": "Who should I contact for the Seed Village Scheme?",
    "State schemes": "List the state level schemes",
}
for col, (label, question) in zip(st.columns(3), examples.items()):
    if col.button(label, disabled=disabled, width="stretch"):
        q = question
if history and st.button("Run last question with current settings", disabled=disabled):
    q = history[-1][0]
q = (
    st.chat_input(
        "Ask about a scheme, subsidy or contact…", disabled=disabled, max_chars=600
    )
    or q
)
if q:
    with st.spinner("Finding and checking evidence…"):
        data = retrieve(db, q, sem, graph, ranker, k)
        answer, status = respond(db, q, data, key, model)
        history.append((q, mode, data, answer, status))
    st.rerun()

for question, active, data, answer, status in history:
    with st.chat_message("user"):
        st.write(question)
    with st.chat_message("assistant"):
        st.caption(active + " · " + status)
        st.markdown(answer)
        attempts = len(data["trace"])
        if attempts > 1:
            st.caption("Search wording used · " + data["trace"][-1][0])
        if data["ids"]:
            with st.expander("Sources and relationships"):
                linked = []
                for fid in data["ids"]:
                    methods = []
                    if fid in data["vector"]:
                        methods.append("Vector")
                    if fid in data["graph"]:
                        methods.append("Graph")
                        linked.append(fid)
                    st.caption(fid + " · " + " + ".join(methods))
                    st.write(db.docs[fid])
                if linked and not data["listing"]:
                    for i in range(0, len(linked), 5):
                        diagram(linked[i : i + 5])
        with st.expander(
            f"Search details · {attempts} attempts · {max(0,attempts-1)} retries"
        ):
            if not attempts:
                st.write("No matching subject in this collection.")
            for i, (text, count) in enumerate(data["trace"], 1):
                st.write(f"{i}. {text} · {count} candidates")
            if data["scores"] and ranker:
                st.caption(
                    "Cross-encoder scores for selected facts · higher ranks first. These are not probabilities."
                )
                for fid in data["ids"]:
                    st.write(f"{fid} · {data['scores'][fid]:.2f}")
