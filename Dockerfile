# Dockerfile
FROM python:3.12-slim

# Evita prompts interativos
ENV DEBIAN_FRONTEND=noninteractive
WORKDIR /app

# Dependências do sistema para Chromium/Playwright
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl ca-certificates fonts-liberation libasound2 libatk1.0-0 libatk-bridge2.0-0 \
    libcairo2 libcups2 libdbus-1-3 libdrm2 libexpat1 libgtk-3-0 libnss3 libx11-6 \
    libxcomposite1 libxdamage1 libxext6 libxfixes3 libxkbcommon0 libxrandr2 xdg-utils \
    libgbm1 libu2f-udev libvulkan1 wget gnupg && \
    rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
# Instala os browsers do Playwright
RUN python -m playwright install --with-deps chromium

COPY . .

# Diretório para dados persistentes (montaremos um volume aqui)
VOLUME ["/data"]

# Variáveis de ambiente (configure no provedor)
# TELEGRAM_TOKEN, TELEGRAM_CHAT_ID, STATE_PATH=/data/state.json, RUN_AT=17:00

CMD ["python", "app.py"]
