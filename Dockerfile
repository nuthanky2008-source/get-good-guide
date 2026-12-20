FROM python:3.12-slim

WORKDIR /app
COPY . .

ENV HOST=0.0.0.0
ENV PORT=8080
ENV GGG_DATA_DIR=/app/data

EXPOSE 8080
CMD ["python", "server.py"]
