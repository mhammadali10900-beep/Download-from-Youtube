FROM python:3.10-slim

RUN apt-get update && apt-get install -y ffmpeg nodejs && rm -rf /var/lib/apt-get/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -U -r requirements.txt

COPY . .

CMD ["python", "bot.py"]
