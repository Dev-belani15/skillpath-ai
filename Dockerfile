FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home skillpath
COPY app app
COPY ml/engine.py ml/__init__.py ml/parameters.json ml/
COPY data/curriculum.json data/curriculum.json
COPY web web
COPY start.py .
RUN mkdir -p /app/var && chown -R skillpath:skillpath /app/var
USER skillpath
ENV HOST=0.0.0.0 PORT=8000 SKILLPATH_DB_PATH=/app/var/skillpath.db
EXPOSE 8000
CMD ["python", "start.py"]
