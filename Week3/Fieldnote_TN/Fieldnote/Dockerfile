FROM python:3.12-slim AS base
WORKDIR /work
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
COPY requirements.txt live.txt eval.txt ./
FROM base AS evaluation
RUN pip install --no-cache-dir -r eval.txt
COPY run_evaluation.py ./
COPY fixtures fixtures
ENTRYPOINT ["python","run_evaluation.py"]
FROM base AS live
RUN pip install --no-cache-dir -r live.txt && pip check
COPY . .
FROM live AS scrape
RUN python -m playwright install --with-deps chromium
ENTRYPOINT ["python","-m","scripts.refresh"]
FROM base AS demo
RUN pip install --no-cache-dir -r requirements.txt && pip check
COPY . .
