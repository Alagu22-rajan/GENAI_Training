"""Run separately from the app. --judge opts into paid DeepEval calls."""

import argparse, csv, json, math, statistics, os
from pathlib import Path
from datetime import datetime, timezone
import requests
from dotenv import load_dotenv

load_dotenv()
os.environ["DEEPEVAL_TELEMETRY_OPT_OUT"] = "YES"
BASE = os.getenv("API_URL", "http://127.0.0.1:8000")
session = requests.Session()
session.trust_env = False


def judge(case, result):
    from deepeval.metrics import (
        FaithfulnessMetric,
        AnswerRelevancyMetric,
        ContextualRecallMetric,
        ContextualPrecisionMetric,
        ContextualRelevancyMetric,
    )
    from deepeval.test_case import LLMTestCase

    data = LLMTestCase(
        input=case["question"],
        actual_output=result["answer"],
        expected_output=case["reference"],
        retrieval_context=[
            json.dumps(
                dict(ref=r["ref"], **{k: v for k, v in r["evidence"].items()
                                      if k not in r.get("omitted_fields", [])}),
                ensure_ascii=False, separators=(",", ":"),
            ) for r in result["records"]
        ],
    )
    scores = {}
    for cls in [
        FaithfulnessMetric,
        AnswerRelevancyMetric,
        ContextualRecallMetric,
        ContextualPrecisionMetric,
        ContextualRelevancyMetric,
    ]:
        metric = cls(
            model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
            threshold=0.7,
            async_mode=False,
        )
        metric.measure(data)
        scores[cls.__name__] = dict(score=metric.score, reason=metric.reason)
    return scores


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--live", action="store_true")
    p.add_argument("--judge", action="store_true")
    p.add_argument("--cases", nargs="+")
    args = p.parse_args()
    stats = session.get(BASE + "/stats", timeout=10).json()
    if stats["mode"] == "live" and not args.live:
        raise SystemExit("Live requests cost money. Explicitly select --live")
    if args.judge and stats["mode"] != "live":
        raise SystemExit("Use --judge only with live mode")
    cases = json.loads(Path("fixtures/golden.json").read_text(encoding="utf8"))
    if args.cases:
        unknown = set(args.cases) - {c["id"] for c in cases}
        if unknown:
            p.error(f"Unknown cases {unknown}")
        cases = [c for c in cases if c["id"] in args.cases]
    report = dict(
        date=datetime.now(timezone.utc).isoformat(),
        mode=stats["mode"],
        version=stats["version"],
        cases=[],
        threshold=0.7,
    )
    answers = []
    for c in cases:
        row = dict(
            id=c["id"],
            question=c["question"],
            status="error",
            ms=None,
            recall=None,
            rr=None,
            judge="skipped",
            reason="",
        )
        report["cases"].append(row)
        try:
            r = session.post(
                BASE + "/ask", json={"question": c["question"]}, timeout=95
            )
            r.raise_for_status()
            a = r.json()
            row["ms"] = a["ms"]
            ok = a["status"] == c["status"]
            if c["status"] == "answered":
                got = [v["id"] for v in a["records"]]
                expected = set(c["ids"])
                row["recall"] = len(expected.intersection(got)) / len(expected)
                row["rr"] = next(
                    (1 / (i + 1) for i, x in enumerate(got) if x in expected), 0
                )
                ok = (
                    ok
                    and row["recall"] == 1
                    and expected.issubset({got[n - 1] for n in a["cited"]})
                    and all(x in a["answer"].replace(",", "") for x in c["numbers"])
                )
                if args.judge and a["status"] == "answered":
                    scores = judge(c, a)
                    row["judge"] = json.dumps(scores, ensure_ascii=False)
                    ok = ok and all(s["score"] >= 0.7 for s in scores.values())
            row["status"] = "pass" if ok else "fail"
            if not ok:
                issues = []
                if a["status"] != c["status"]:
                    issues.append("Unexpected status " + a["status"])
                if c["status"] == "answered":
                    if row["recall"] < 1:
                        issues.append("Missing expected record")
                    if not expected.issubset({got[n-1] for n in a["cited"]}):
                        issues.append("Missing citation")
                    if any(x not in a["answer"].replace(",", "") for x in c["numbers"]):
                        issues.append("Missing expected number")
                    if row["judge"] != "skipped":
                        issues.extend(f"{k} {v['score']:.3f}" for k,v in scores.items() if v["score"] < 0.7)
                row["reason"] = ", ".join(issues)
            answers.append(dict(test=c, result=a))
        except requests.HTTPError as exc:
            resp = exc.response
            row["reason"] = "HTTPError"
            if resp is not None:
                row["reason"] += f" {resp.status_code}"
                try:
                    detail = str(resp.json().get("detail", ""))
                    if "unavailable. Check service settings" in detail:
                        row["reason"] += " " + detail[:180]
                except (ValueError, AttributeError):
                    pass
        except Exception as exc:
            row["reason"] = type(exc).__name__
        print(row["id"], row["status"], row["reason"])
    rows = report["cases"]
    times = sorted(r["ms"] for r in rows if r["ms"] is not None)

    def avg(key):
        vals = [r[key] for r in rows if r[key] is not None]
        return round(statistics.mean(vals), 3) if vals else None

    report["summary"] = dict(
        total=len(rows),
        passed=sum(r["status"] == "pass" for r in rows),
        errors=sum(r["status"] == "error" for r in rows),
        Recall_at_5=avg("recall"),
        MRR=avg("rr"),
        p50_ms=statistics.median(times) if times else None,
        p95_ms=times[math.ceil(0.95 * len(times)) - 1] if times else None,
        measured=len(times),
        judge_requested=args.judge,
    )
    folder = Path("reports") / ("subset" if args.cases else ".")
    folder.mkdir(parents=True, exist_ok=True)
    for name, content in [("evaluation", report), ("details", answers)]:
        (folder / (name + ".json")).write_text(
            json.dumps(content, ensure_ascii=False, indent=2), encoding="utf8"
        )
    with (folder / "evaluation.csv").open("w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    from html import escape

    (folder / "evaluation.html").write_text(
        "<meta charset=utf-8><title>Fieldnote QA</title><style>body{font:16px system-ui;padding:3%;color:#124943}td{padding:10px;border-bottom:1px solid #ddd}</style><h1>Fieldnote QA</h1>"
        + escape(str(report["summary"]))
        + "<table>"
        + "".join(
            "<tr>"
            + "".join(
                "<td>" + escape(str(r[k])) + "</td>"
                for k in ["id", "question", "status", "ms", "reason"]
            )
            + "</tr>"
            for r in rows
        )
        + "</table>",
        encoding="utf8",
    )
    print(report["summary"])
    if any(r["status"] != "pass" for r in rows):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
