"""Public, scoped TN detail tables -> immutable snapshot -> versioned Neo4j graph."""

import argparse, time, re
from datetime import datetime, timezone
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser
from src.core import CFG, DATA, FIXTURE, read, write, digest, trusted, validate

STAGE = DATA / "staging"


def now():
    return datetime.now(timezone.utc).isoformat()


def clean(raw):
    aliases = {
        "Scheme Title/Name": "scheme_name",
        "Sponsered By": "sponsored_by",
        "Concerned Department": "department",
        "Concerned District": "district",
        "How To avail": "how_to_apply",
        "Types of Benefits": "benefit_type",
    }
    return {
        aliases.get(key, key.lower().replace(" ", "_")): value
        if value and value.lower() not in ("na", "n/a", "-")
        else None
        for key, value in raw.items()
        if key != "Scheme Details"
    }


def parse(rows, url):
    raw = {a.rstrip(":").strip(): b.strip() for a, b in rows if a.strip()}
    raw.update(source_url=url, fetched_at=now())
    return raw, validate([clean(raw)])[0]


def unique(items):
    return list(dict.fromkeys(items))


def scrape(args):
    import requests
    from playwright.sync_api import sync_playwright

    STAGE.mkdir(parents=True, exist_ok=True)
    policies = {}
    for host in CFG["hosts"]:
        r = requests.get(
            f"https://{host}/robots.txt", allow_redirects=False, timeout=20
        )
        if r.status_code == 404:
            body = ""
        elif r.status_code == 200 and "<html" not in r.text.lower():
            body = r.text
        else:
            raise RuntimeError("Cannot validate robots policy for " + host)
        policy = RobotFileParser()
        policy.parse(body.splitlines())
        policies[host] = policy

    def approved(url):
        return (trusted(url) or trusted(url, True)) and policies[
            urlsplit(url).hostname
        ].can_fetch("Fieldnote", url)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=not args.headed)
        ctx = browser.new_context(service_workers="block", user_agent="Fieldnote/1.0")
        page = ctx.new_page()

        def gate(route):
            url = route.request.url
            if route.request.resource_type != "document" or not approved(url):
                return route.abort()
            # Fetch one hop only. Never follow redirects outside the approved scope.
            time.sleep(
                max(
                    1,
                    CFG["interval"],
                    policies[urlsplit(url).hostname].crawl_delay("Fieldnote") or 0,
                )
            )
            response = route.fetch(max_redirects=0, timeout=30000)
            if 300 <= response.status < 400:
                return route.fulfill(status=403, body="Redirect refused")
            route.fulfill(response=response)

        ctx.route("**/*", gate)

        def visit(url):
            if not approved(url):
                raise PermissionError("Out of scope")
            for i in range(3):
                r = page.goto(url, wait_until="domcontentloaded", timeout=60000)
                if (
                    not r
                    or r.status in (401, 403, 429)
                    or re.search(
                        "captcha|access denied|sign in to continue",
                        page.locator("body").inner_text(),
                        re.I,
                    )
                ):
                    raise PermissionError("Site unavailable or access restricted")
                if r.ok:
                    return
                if r.status < 500:
                    break
                time.sleep(2**i)
            raise RuntimeError(f"HTTP {r.status}")

        checkpoint = STAGE / "progress.json"
        if args.resume or args.retry_failed:
            state = read(checkpoint)
            if state["settings"] != digest(CFG):
                raise ValueError("Configuration changed. Start a new refresh.")
        else:
            links = []
            queue = CFG["start"].copy()
            seen = set()
            while queue:
                u = queue.pop(0)
                if u in seen:
                    continue
                if len(seen) >= 50:
                    raise RuntimeError("Listing page limit")
                seen.add(u)
                visit(u)
                page.locator(CFG["selector"]).first.wait_for(
                    state="attached", timeout=12000
                )
                if len(seen) == 1:
                    page.screenshot(path=str(STAGE / "listing.png"), full_page=True)
                    (STAGE / "listing.txt").write_text(
                        page.locator("body").inner_text(), encoding="utf8"
                    )
                for key, dest in [("selector", links), ("next", queue)]:
                    for href in page.locator(CFG[key]).evaluate_all(
                        "(els)=>els.map(a=>a.href)"
                    ):
                        if trusted(href, key == "next"):
                            dest.append(href)
            links = unique(links)
            if not links or len(links) > CFG["limit"]:
                raise ValueError("Check link count and configured limit")
            state = dict(settings=digest(CFG), links=links, raw={}, failed={})
            write(checkpoint, state)
            write(STAGE / "links.json", links)
        for url in list(state["failed"]) if args.retry_failed else state["links"]:
            if url in state["raw"]:
                continue
            try:
                visit(url)
                page.get_by_text("Scheme Title/Name:", exact=True).first.wait_for(
                    timeout=10000
                )
                pairs = page.locator("tr").evaluate_all(
                    """rs=>rs.map(r=>Array.from(r.cells,c=>c.innerText.trim())).filter(a=>a.length===2)"""
                )
                raw, record = parse(pairs, url)
                if not state["raw"]:
                    write(STAGE / "sample.json", record)
                state["raw"][url] = raw
                state["failed"].pop(url, None)
            except PermissionError:
                raise
            except Exception as ex:
                state["failed"][url] = type(ex).__name__
            write(checkpoint, state)
            write(STAGE / "failed.json", state["failed"])
            if args.inspect:
                print("Inspect data/staging before continuing with --resume")
                return
        browser.close()
    if state["failed"] or len(state["links"]) != len(state["raw"]):
        raise RuntimeError("Incomplete snapshot. Inspect staging before retry.")
    return validate([clean(state["raw"][url]) for url in state["links"]])


def chunks(r, tokenizer):
    heading = r["scheme_name"] + " | " + str(r.get("beneficiaries") or "") + " | "
    ids = tokenizer.encode(heading, add_special_tokens=False)[:60]
    body = " ".join(
        f"{k}: {r[k]}"
        for k in (
            "funding_pattern",
            "eligibility",
            "description",
            "how_to_apply",
            "benefit_type",
            "department",
        )
        if r.get(k)
    )
    tokens = tokenizer.encode(body, add_special_tokens=False)
    for pos in range(0, max(1, len(tokens)), 148):
        yield tokenizer.decode(ids + tokens[pos : pos + 176])
        if pos + 176 >= len(tokens):
            break


def promote(rows):
    from src.live import run, encoder, check_index, schema

    def signature(r):
        return digest({k: v for k, v in r.items() if k != "fetched_at"})

    def keys(items):
        return {r["id"]: signature(r) for r in items}

    old = read(DATA / "active.json") if (DATA / "active.json").exists() else None
    before = keys(
        read(DATA / old["version"] / "schemes.json") if old else validate(read(FIXTURE))
    )
    after = keys(rows)
    delta = dict(
        added=list(after.keys() - before.keys()),
        missing=list(before.keys() - after.keys()),
        changed=[k for k in after.keys() & before.keys() if after[k] != before[k]],
    )
    write(STAGE / "changes.json", delta)
    if delta["missing"] and not args.accept_missing:
        raise ValueError(
            "Inspect missing records in data/staging/changes.json before using --accept-missing."
        )
    version = digest([after, CFG, "chunk-v1"])
    manifest = dict(version=version, at=now(), model=CFG["model"])
    label, index = schema(manifest)
    model = encoder()
    dim = model.get_sentence_embedding_dimension()
    manifest.update(dimensions=dim)
    docs = []
    for r in rows:
        for i, part in enumerate(chunks(r, model.tokenizer)):
            docs.append(
                dict(
                    uid=version + r["id"] + "_" + str(i),
                    sid=version + r["id"],
                    text=part,
                )
            )
    for doc in docs:
        doc["cache"] = digest([CFG["model"], dim, doc["text"]])
    missing = [d for d in docs if not (DATA / "vectors" / d["cache"]).exists()]
    if missing:
        values = model.encode(
            [d["text"] for d in missing], batch_size=16, normalize_embeddings=True
        )
        for d, v in zip(missing, values):
            write(DATA / "vectors" / d["cache"], v.tolist())
    for d in docs:
        d["embedding"] = read(DATA / "vectors" / d["cache"])
        if len(d["embedding"]) != dim:
            raise ValueError("Embedding size changed")
    run(
        "CREATE CONSTRAINT tn_scheme_uid IF NOT EXISTS FOR (s:TNScheme) REQUIRE s.uid IS UNIQUE"
    )
    run(
        "CREATE CONSTRAINT tn_chunk_uid IF NOT EXISTS FOR (c:TNChunk) REQUIRE c.uid IS UNIQUE"
    )
    run(
        "UNWIND $rows AS row MERGE (s:TNScheme {uid:row.uid}) SET s += row",
        rows=[
            dict(r, name=r["scheme_name"], uid=version + r["id"], version=version)
            for r in rows
        ],
    )
    for field, (rel, kind) in CFG["relations"].items():
        if not all(re.fullmatch("[A-Za-z_]+", w) for w in [field, rel, kind]):
            raise ValueError("Invalid schema")
        run(
            f"""MATCH (s:TNScheme {{version:$v}}) WHERE s.{field} IS NOT NULL
        MERGE (t:TN{kind} {{name:s.{field}}}) MERGE (s)-[:{rel}]->(t)""",
            v=version,
        )
    for i in range(0, len(docs), 50):
        run(
            f"""UNWIND $docs AS row MATCH (s:TNScheme {{uid:row.sid}})
        MERGE (c:TNChunk {{uid:row.uid}}) SET c:{label},c.embedding=row.embedding,c.embedding_model=$model
        MERGE (c)-[:PART_OF]->(s)""",
            docs=docs[i : i + 50],
            model=CFG["model"],
        )
    run(f"""CREATE VECTOR INDEX {index} IF NOT EXISTS FOR (c:{label}) ON (c.embedding)
        OPTIONS {{indexConfig: {{`vector.dimensions`: {dim}, `vector.similarity_function`: 'cosine'}}}}""")
    run("CALL db.awaitIndex($name,120)", name=index)
    check_index(index, label, dim)
    counts = run(
        f"MATCH (c:{label})-[:PART_OF]->(s:TNScheme) RETURN count(c) AS docs,count(distinct s) AS total"
    )[0]
    if counts != dict(docs=len(docs), total=len(rows)):
        raise RuntimeError("Verification failed")
    write(DATA / version / "schemes.json", rows)
    write(DATA / "active.json", manifest)
    print("Verified", counts, "Restart backend to activate", version)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in [
        "fixture",
        "headed",
        "inspect",
        "resume",
        "retry-failed",
        "accept-missing",
        "publish",
    ]:
        parser.add_argument("--" + name, action="store_true")
    args = parser.parse_args()
    rows = validate(read(FIXTURE)) if args.fixture else scrape(args)
    if rows:
        write(STAGE / "cleaned.json", rows)
        print(len(rows), "validated")
        if args.publish:
            promote(rows)
