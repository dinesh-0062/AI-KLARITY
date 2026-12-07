FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 SANDBOX_SOCKET_DIR=/run/sandbox
RUN apt-get update && apt-get install -y --no-install-recommends g++ openjdk-17-jdk-headless nodejs time && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY runner.py ./runner.py
CMD ["python", "/app/runner.py"]
