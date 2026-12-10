FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml ./
COPY src/ src/
# O serviço usa embeddings em CPU. Instale o wheel de CPU antes dos extras.
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu 'torch==2.10.0+cpu'
RUN pip install --no-cache-dir -e '.[api-a0,embeddings,llm,pg]'
COPY bases_pdf/ bases_pdf/
COPY fixtures/ fixtures/
COPY web/dist/ web/dist/

ARG A2_PRECARREGAR_EMBEDDINGS=1
ENV HF_HOME=/app/cache_embeddings
RUN if [ "$A2_PRECARREGAR_EMBEDDINGS" = "1" ]; then \
      python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2')"; \
    fi

ENV A2_HOST_API=0.0.0.0
EXPOSE 8102
CMD ["python", "-m", "agente_a2.api_a0"]
