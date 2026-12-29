# The scanners as a web server with LLM Guard's API. Make the models first (build_models.py), then, in this folder:
#   docker build -t betterguard .
#   docker run -p 127.0.0.1:8000:8000 -e AUTH_TOKEN=choose-one betterguard
FROM python:3.12-slim

RUN useradd --create-home user
WORKDIR /app

COPY pyproject.toml ./
COPY betterguard ./betterguard
RUN pip install --no-cache-dir ".[server]"
# TokenLimit would download this list at every start. With it in the image the server needs no internet.
ENV TIKTOKEN_CACHE_DIR=/app/tiktoken
# Hands memory back that finished requests used, up to 1 GB.
ENV MALLOC_ARENA_MAX=2
RUN python -c "import tiktoken; tiktoken.get_encoding('cl100k_base')"

COPY models ./models
COPY config ./config

ENV BETTERGUARD_MODELS=/app/models PYTHONUNBUFFERED=1
USER user
EXPOSE 8000
CMD ["uvicorn", "--factory", "app.app:create_app", "--host", "0.0.0.0", "--port", "8000"]
