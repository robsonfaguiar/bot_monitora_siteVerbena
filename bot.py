import os
import re
import json
import time
import threading
from datetime import datetime, timedelta

from bs4 import BeautifulSoup
import telebot
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service as ChromeService
from webdriver_manager.chrome import ChromeDriverManager

# ========================
# CONFIGURAÇÕES DO BOT
# ========================
TOKEN = "7988064700:AAGM9tJXLYzpfj45v0oSgUTF6Yu2LeAxa_o"
CHAT_ID = "1067108359"
URL = "https://sistemas.institutoverbena.ufg.br/2024/concurso-tae-ufg/"
STATE_FILE = "state.json"
HORA_VERIFICACAO = "17:00"

bot = telebot.TeleBot(TOKEN, parse_mode="HTML")
lock = threading.Lock()

# ========================
# FUNÇÕES DE APOIO
# ========================
def agora():
    return datetime.now().strftime("%d/%m/%Y %H:%M:%S")

def carregar_estado():
    if not os.path.exists(STATE_FILE):
        return []
    with open(STATE_FILE, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []

def salvar_estado(dados):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)

def iniciar_driver():
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    service = ChromeService(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=options)

def coletar_lista():
    print(f"[INFO {agora()}] Carregando site...")
    driver = iniciar_driver()
    driver.get(URL)
    time.sleep(15)  # espera JS carregar

    soup = BeautifulSoup(driver.page_source, "html.parser")
    driver.quit()

    listas = soup.find_all(["ul", "ol"])
    if len(listas) < 6:
        print("[AVISO] Menos de 6 listas encontradas.")
        return []

    lista_alvo = listas[5]
    itens = []
    padrao_data = re.compile(r"\d{2}/\d{2}/\d{4}\s+\d{2}:\d{2}")
    data_atual = ""

    for li in lista_alvo.find_all("li", recursive=False):
        texto = li.get_text(strip=True)
        if padrao_data.search(texto):
            data_atual = padrao_data.search(texto).group(0)
        for a in li.find_all("a", href=True):
            titulo = a.get_text(strip=True)
            link = a["href"]
            if not link.startswith("http"):
                link = f"https://sistemas.institutoverbena.ufg.br{link}"
            itens.append({"data": data_atual, "titulo": titulo, "link": link})
    print(f"[INFO] {len(itens)} itens capturados na 6ª lista.")
    return itens

def verificar_uma_vez():
    with lock:
        print(f"[{agora()}] Verificando site...")
        atuais = coletar_lista()
        antigos = carregar_estado()

        if not antigos:
            salvar_estado(atuais)
            print(f"[INFO] Primeira execução — {len(atuais)} itens armazenados.")
            return

        novos = [i for i in atuais if i not in antigos]
        if novos:
            msg = "📢 <b>Novos comunicados encontrados:</b>\n\n"
            for n in novos:
                msg += f"🗓️ {n['data']}\n📄 {n['titulo']}\n🔗 {n['link']}\n\n"
            bot.send_message(CHAT_ID, msg)
            salvar_estado(atuais)
            print(f"[INFO] {len(novos)} novo(s) comunicado(s) enviado(s).")
        else:
            print(f"[INFO] Nenhuma novidade encontrada.")

def segundos_ate_17h():
    agora_ = datetime.now()
    alvo = datetime.combine(agora_.date(), datetime.strptime(HORA_VERIFICACAO, "%H:%M").time())
    if agora_ >= alvo:
        alvo += timedelta(days=1)
    return (alvo - agora_).total_seconds()

def agendar_diario():
    print(f"[INFO] Agendado para {HORA_VERIFICACAO} diariamente.")
    while True:
        time.sleep(segundos_ate_17h())
        try:
            verificar_uma_vez()
        except Exception as e:
            print(f"[ERRO {agora()}] {e}")

# ========================
# COMANDOS TELEGRAM
# ========================
@bot.message_handler(commands=["start"])
def start(m):
    bot.reply_to(m, "👋 Bot ativo.\nComandos:\n/verificar\n/status")

@bot.message_handler(commands=["verificar"])
def manual(m):
    bot.reply_to(m, "🔎 Verificando...")
    verificar_uma_vez()
    bot.reply_to(m, "✅ Verificação concluída.")

@bot.message_handler(commands=["status"])
def status(m):
    estado = carregar_estado()
    bot.reply_to(m, f"📂 Itens armazenados: {len(estado)}\n🕓 {agora()}")

# ========================
# EXECUÇÃO
# ========================
if __name__ == "__main__":
    threading.Thread(target=agendar_diario, daemon=True).start()
    print(f"[BOT] Iniciado às {agora()}. Aguardando comandos...")
    bot.infinity_polling()
