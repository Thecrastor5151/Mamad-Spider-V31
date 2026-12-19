FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0 fonts-dejavu-core && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN useradd --create-home appuser && mkdir -p /app/database && chown -R appuser:appuser /app
COPY --chown=appuser:appuser ai_engine.py bot.py config.py database.py main.py media_tools.py menus.py migrate_v2.py runner.py telegram.py termux_run.py /app/
USER appuser
CMD ["sh","-c","exec uvicorn main:app --host 0.0.0.0 --port ${PORT:-10000} --workers 1"]
