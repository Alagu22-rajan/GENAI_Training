import os, json, re, math, hashlib, yaml
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from dotenv import load_dotenv
import networkx as nx

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
CFG = yaml.safe_load((ROOT / "config/project.yml").read_text())
DATA = ROOT / "data"
FIXTURE = ROOT / "fixtures/schemes.json"
LIVE = os.getenv("MODE", "demo") == "live"
if os.getenv("MODE", "demo") not in ("demo", "live"):
    raise ValueError("MODE must be live or demo")


def digest(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True).encode()).hexdigest()[:20]


def trusted(url, listing=False):
    try:
        u = urlsplit(url)
        return (
            u.scheme == "https"
            and u.netloc in CFG["hosts"]
            and u.path == CFG["listing" if listing else "detail"]
            and bool(parse_qs(u.query).get("dep_id" if listing else "id"))
        )
    except (ValueError, TypeError):
        return False


def validate(rows):
    seen = set()
    if not rows:
        raise ValueError("Empty snapshot")
    for r in rows:
        url = r.get("source_url")
        if not trusted(url) or not (r.get("scheme_name") or "").strip() or url in seen:
            raise ValueError("Invalid or duplicate record")
        seen.add(url)
        r["id"] = digest(url)
    return rows


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf8")
    tmp.replace(path)


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def active():
    return (
        read(DATA / "active.json") if LIVE and (DATA / "active.json").exists() else None
    )


STOP = set(
    "a an any are available assistance apply can cost do for from financial give government how i in is me my of on or scheme schemes support tell the there to funding rate provide application financial what which with and about under tamil nadu does subsidy subsidies benefit benefits get am much who please".split()
)


def tokens(text):
    return [
        w.rstrip("s") for w in re.findall("[a-z0-9]+", text.lower()) if w not in STOP
    ]


def matches(r, filters):
    return all(r.get(k) == v for k, v in filters.items())


class Catalog:
    def __init__(self, path=FIXTURE):
        self.rows = validate(read(path))
        self.version = digest(self.rows)
        self.filters = {
            k: sorted({r[k] for r in self.rows if r.get(k)}) for k in CFG["filters"]
        }
        self.graph = nx.DiGraph()
        self.docs = {}
        df = Counter()
        for r in self.rows:
            for field, (rel, label) in CFG["relations"].items():
                if r.get(field):
                    self.graph.add_edge(r["id"], (label, r[field]), rel=rel)
            terms = tokens(
                " ".join(
                    str(r.get(k) or "")
                    for k in (
                        "scheme_name",
                        "beneficiaries",
                        "description",
                        "funding_pattern",
                        "benefit_type",
                    )
                )
            )
            df.update(set(terms))
            self.docs[r["id"]] = Counter(terms + tokens(r["scheme_name"]) * 6)
        self.idf = {
            w: 1 + math.log((1 + len(self.rows)) / (1 + n)) for w, n in df.items()
        }

    def search(self, q, filters, k):
        # Sparse word vectors for offline demonstration. No model download.
        query = set(tokens(q))

        def score(r):
            vec = self.docs[r["id"]]
            boost = 30 if r["scheme_name"].lower() in q.lower() else 0
            return boost + sum(
                vec[w] * self.idf.get(w, 0) ** 2 for w in sorted(query)
            ) / (1 + math.sqrt(sum(v * v for v in vec.values())))

        ranked = sorted(
            (r for r in self.rows if matches(r, filters)), key=score, reverse=True
        )
        return [
            dict(
                r,
                score=round(score(r), 4),
                paths=[
                    [d["rel"], v[1]]
                    for _, v, d in self.graph.out_edges(r["id"], data=True)
                ],
            )
            for r in ranked[:k]
            if score(r) > 0
            and (
                len(query & set(self.docs[r["id"]])) / len(query) >= 0.6
                or len(query & set(tokens(r["scheme_name"]))) >= 2
            )
        ]
