FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN groupadd --gid 10001 counter && useradd --uid 10001 --gid counter --no-create-home counter
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY server.py update.py index.html menu.html ./
USER counter
CMD ["python", "server.py", "--empty"]
