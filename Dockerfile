FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 HF_HOME=/home/forge/.cache/huggingface
RUN useradd --create-home --uid 1000 forge
WORKDIR /app
COPY . .
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch \
    && pip install --no-cache-dir '.[ui,dense]' \
    && mkdir -p /app/runs \
    && chown forge:forge /app/runs
USER forge
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2',revision='1110a243fdf4706b3f48f1d95db1a4f5529b4d41')"
EXPOSE 7860
CMD ["streamlit","run","app/dashboard.py","--server.address=0.0.0.0","--server.port=7860","--server.headless=true"]
