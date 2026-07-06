FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY O360TicketLoggingAgent/Tools/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY O360TicketLoggingAgent /app/O360TicketLoggingAgent

WORKDIR /app/O360TicketLoggingAgent/Tools

CMD ["sh", "-c", "uvicorn webhook_listener:app --host 0.0.0.0 --port ${PORT:-8080}"]
