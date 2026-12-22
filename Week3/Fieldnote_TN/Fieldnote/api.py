from typing import Literal
import os, re, time, uuid, json, logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from src.core import Catalog, LIVE, CFG
from src.guardrails import check_input, valid_answer
from src.nemo_checks import allowed, engine

MODE = "live" if LIVE else "demo"
NO = "I couldn’t find enough information in the available scheme records."
TRACE = os.getenv("TN_TRACE") == "1" and bool(os.getenv("LANGSMITH_API_KEY"))
catalog = None
issue = None


@asynccontextmanager
async def lifespan(app):
    global catalog, issue
    try:
        engine()
        if LIVE:
            from src.live import Live, client

            client()
            catalog = Live()
        else:
            catalog = Catalog()
        issue = None
    except Exception as exc:
        issue = type(exc).__name__
        logging.error(
            "Startup failed (%s). Check config, model, credentials and index.", issue
        )
    yield
    if LIVE:
        from src.live import driver

        if driver.cache_info().currsize:
            driver().close()


app = FastAPI(title=CFG["title"], lifespan=lifespan)


class Question(BaseModel):
    question: str = Field(max_length=2000)
    filters: dict[str, str] = Field(default_factory=dict)
    language: Literal["Auto", "English", "Tamil"] = "Auto"
    top_k: int = Field(default=5, ge=1, le=10)


class Answer(BaseModel):
    id: str
    answer: str
    status: str
    mode: str
    version: str
    records: list[dict]
    cited: list[int]
    stages: dict[str, float]
    rails: dict[str, str]
    tokens: int | None
    ms: float
    filters: dict[str, str]


@app.get("/health")
def health():
    return dict(mode=MODE, backend="running", tracing="enabled" if TRACE else "off")


@app.get("/ready")
def ready():
    if catalog is None or issue:
        raise HTTPException(503, f"Check startup settings ({issue}) and restart API.")
    return dict(ready=True, mode=MODE)


@app.get("/filters")
def filters():
    ready()
    return catalog.filters


@app.get("/stats")
def stats():
    ready()
    snap = getattr(catalog, "snapshot", None)
    return dict(
        **health(),
        records=len(catalog.rows),
        version=catalog.version,
        refreshed=snap["at"] if snap else "Unknown",
        departments=len(catalog.filters["department"]),
        rails="NeMo regex",
        generation=os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
        if LIVE
        else "Extractive demo",
        retrieval="Neo4j vector + graph" if LIVE else "Local term vectors + graph",
    )


def trace(summary):
    # Pass only whitelisted metrics, never question, response or retrieved data.
    try:
        from langsmith import Client
        from datetime import datetime, timezone, timedelta

        end = datetime.now(timezone.utc)
        c = Client(auto_batch_tracing=False)
        c.create_run(
            name="scheme.query",
            id=summary["id"],
            run_type="chain",
            inputs={"mode": MODE},
            outputs=summary,
            start_time=end - timedelta(milliseconds=summary["ms"]),
            end_time=end,
            project_name=os.getenv("LANGSMITH_PROJECT", "tn-finder"),
        )
    except Exception:
        logging.warning("Trace could not be sent")


def numbers(text):
    return set(re.findall(r"\d+(?:\.\d+)?", text.replace(",", "")))


def focus(question, rows):
    """Narrow strong title matches. Keep semantic results for ambiguous queries."""
    stop = set("what is are the a an of for to in and or on does do how can i get provide provides funding subsidy support application compare cost rate please tell me about scheme schemes".split())
    def words(s):
        return re.findall(r"[a-z0-9]+", s.lower())
    query = words(question)
    terms = set(query) - stop
    if len(terms) < 2 or re.search("[஀-௿]", question):
        return rows
    def rank(row):
        title = words(row.get("scheme_name") or "")
        overlap = len(terms.intersection(title)) / len(terms)
        exact = bool(title and (" " + " ".join(title) + " ") in (" " + " ".join(query) + " "))
        return overlap, exact, row["score"]
    ranked = sorted(rows, key=rank, reverse=True)
    if not ranked or rank(ranked[0])[0] < .75:
        return rows
    compare = bool(set(query) & {"compare", "versus", "vs", "between"})
    strong = [r for r in ranked if rank(r)[0] >= (.5 if compare else .75)]
    repeated = {term for term in terms if query.count(term) > 1}
    if compare and repeated:
        shared = [r for r in strong if repeated.intersection(words(r["scheme_name"]))]
        if len(shared) >= 2:
            strong = shared
    if compare and len(strong) < 2:
        return ranked
    if not compare and ("and" not in query or set(words(strong[0]["scheme_name"])) >= terms) and rank(strong[0])[1]:
        return [r for r in strong if rank(r)[1]]
    return strong


@app.post("/ask", response_model=Answer)
def ask(req: Question, tasks: BackgroundTasks):
    ready()
    q = req.question.strip()
    language = req.language
    if language == "Auto":
        language = "Tamil" if re.search("[஀-௿]", q) else "English"
    fallback = "கிடைக்கும் திட்டப் பதிவுகளில் போதுமான தகவல் இல்லை." if LIVE and language == "Tamil" else NO
    if len(q) > 600:
        raise HTTPException(422, "Question exceeds 600 characters")
    if any(v not in catalog.filters.get(k, []) for k, v in req.filters.items()):
        raise HTTPException(422, "Unsupported filter")
    start = time.perf_counter()
    stages = {}
    rails = {"input": "pending", "output": "skipped"}
    request_id = str(uuid.uuid4())
    usage = None

    def step(name, fn, *args):
        t = time.perf_counter()
        try:
            return fn(*args)
        except Exception as exc:
            logging.error("%s %s %s", request_id, name, type(exc).__name__)
            raise HTTPException(
                503,
                f"{name} unavailable. Check service settings and retry. ID {request_id}",
            ) from None
        finally:
            stages[name] = round(stages.get(name, 0) + (time.perf_counter() - t) * 1000, 2)

    def result(status, text, records=None, cited=None):
        ms = round((time.perf_counter() - start) * 1000, 1)
        if TRACE:
            tasks.add_task(
                trace,
                dict(
                    id=request_id,
                    status=status,
                    ms=ms,
                    stages=stages,
                    tokens=usage,
                    rails=rails,
                    count=len(records or []),
                ),
            )
        return dict(
            id=request_id,
            answer=text,
            status=status,
            mode=MODE,
            version=catalog.version,
            records=records or [],
            cited=cited or [],
            stages=stages,
            rails=rails,
            tokens=usage,
            ms=ms,
            filters=req.filters,
        )

    warning = check_input(q)
    if warning or not step("NeMo input", allowed, q):
        rails["input"] = "custom block" if warning else "NeMo block"
        return result("blocked", warning or "Please rephrase your scheme question.")
    rails["input"] = "passed"
    rows = step(
        "Search and graph",
        catalog.search,
        q,
        req.filters,
        req.top_k,
        *([step] if LIVE else []),
    )
    context = []
    for r in rows:
        fields = {
            k: v for k, v in r.items() if k not in ("score", "source_url", "id") and v
        }
        text = json.dumps(fields, ensure_ascii=False)
        if re.search(
            r"ignore .*instructions|system prompt|sk-[\w-]{15,}|[\w.]+@[\w.]+|\b\d{10,12}\b",
            text,
            re.I,
        ):
            continue
        if not step("Evidence check", allowed, "Review record", text):
            continue
        context.append(
            dict(
                ref=len(context) + 1,
                id=r["id"],
                url=r["source_url"],
                score=round(r["score"], 4),
                evidence=fields,
            )
        )
    if LIVE:
        candidates = [dict(scheme_name=c["evidence"].get("scheme_name"), score=c["score"], record=c) for c in context]
        selected = focus(q, candidates)
        # Keep original record identities even when two schemes share a title.
        context = [row["record"] for row in selected]
        for index, c in enumerate(context, 1):
            c["ref"] = index
    if not context:
        return result("abstained", fallback)
    if LIVE:
        from src.live import generate

        records = []
        for c in context:
            fields = c["evidence"].copy()
            c["omitted_fields"] = []
            if "paths" in fields and all(key in fields for key in ("department", "beneficiaries", "benefit_type", "sponsored_by")):
                fields.pop("paths")
                c["omitted_fields"].append("paths")
            records.append(dict(ref=c["ref"], **fields))
        text, usage = step(
            "OpenAI",
            generate,
            q,
            records,
            language,
        )
    else:

        def extract():
            parts = []
            for c in context[:2]:
                if c["score"] < context[0]["score"] * 0.28:
                    continue
                e = c["evidence"]
                body = (
                    e.get("funding_pattern")
                    or e.get("description")
                    or "Funding not specified."
                )
                if re.search("apply|application|contact", q, re.I):
                    body += " " + e.get(
                        "how_to_apply", "Application steps unavailable."
                    )
                parts.append(f"{e['scheme_name']} — {body} [{c['ref']}]")
            return "\n\n".join(parts)

        text = step("Extract", extract)
    if not text or text.startswith("NO_MATCH"):
        return result("abstained", fallback, context)
    if (
        not step("NeMo output", allowed, q, text)
        or re.search(r"\S+@\S+|\b\d{10,12}\b", text)
        or not valid_answer(text, len(context))
    ):
        rails["output"] = "blocked"
        return result("blocked", "The response failed output or citation checks.")
    cited = sorted(set(map(int, re.findall(r"\[(\d+)\]", text))))
    if numbers(re.sub(r"\[\d+\]", "", text)) - numbers(
        json.dumps([context[n - 1]["evidence"] for n in cited])
    ):
        rails["output"] = "unverified figures"
        return result(
            "blocked",
            "Some numbers could not be verified. Check the source records.",
            context,
        )
    rails["output"] = "passed"
    return result("answered", text, context, cited)
