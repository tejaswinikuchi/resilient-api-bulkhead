FROM python:3.11-slim

WORKDIR /app

COPY api/ /app

RUN pip install fastapi uvicorn asyncpg slowapi pybreaker

EXPOSE 8080

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8080"]