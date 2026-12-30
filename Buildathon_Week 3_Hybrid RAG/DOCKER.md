# Run PaddyAI in Docker Desktop

Use the existing PaddyAI folder containing app.py, schemes.md and requirements.txt. Copy Dockerfile, compose.yaml and .dockerignore into that folder. Keep .model and .env in place. Start Docker Desktop with Linux containers. Stop any local Streamlit process with Ctrl+C to free port 8501.

From PowerShell in that folder run

    docker compose up --build -d
    docker compose ps

Open http://localhost:8501 and ask “What is the production incentive for hybrid rice seeds?” Check for source S05.4. The health check monitors the web server. A successful question also tests retrieval.

Compose passes OPENAI_API_KEY and OPENAI_MODEL from your existing .env at runtime. The image excludes .env, .venv, .model and other local data. Without a key, the app can show excerpts and accepts a key in the sidebar. Never share resolved Compose configuration or screenshots containing credentials. No Windows Python activation is needed.

The first build needs internet to install packages. The .model bind mount reuses downloaded models. Missing files download on demand (about 182 MB for both). Docker Desktop needs write access to the folder. On native Linux, create .model first and grant the container user UID 10001 write access.

## Useful commands

    docker compose logs --tail 60 paddyai
    docker compose exec paddyai python test_app.py
    docker compose down

The test suite runs real local retrieval and mocked OpenAI calls. After editing Python files or schemes.md, repeat the build command. If you change the key, recreate the container with docker compose up -d --force-recreate.

If port 8501 is busy, set PADDY_PORT=8502 on a new line in .env, rerun docker compose up -d and open http://localhost:8502. If docker compose ps cannot connect, wait for the Docker Desktop engine to start.
