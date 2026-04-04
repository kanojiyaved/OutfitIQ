FROM python:3.11-slim

WORKDIR /app

# System deps for Playwright Chromium
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc curl wget gnupg \
    libnss3 libatk1.0-0 libatk-bridge2.0-0 libcups2 libdbus-1-3 \
    libdrm2 libgbm1 libgtk-3-0 libxcomposite1 libxdamage1 libxfixes3 \
    libxrandr2 libxshmfence1 libxss1 libasound2 libpangocairo-1.0-0 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN playwright install chromium

# Copy spider code
COPY . .

RUN mkdir -p data/raw data/processed

CMD ["python", "scheduler.py"]
