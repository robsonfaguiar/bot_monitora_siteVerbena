# app.py
import json
import os
import time
import requests
from datetime import datetime, timedelta
from scraper import fetch_sixth_list_items

# ===== Config por variáveis de ambiente =====
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
STATE_PATH = os.environ.get("STATE_PATH", "/data/state.json")  # /data é um volume no servidor
RUN_AT = os.environ.get("RUN_AT", "17:00")  # HH:MM (hora local do container)

URL = "https://sistemas.institutoverbena.ufg.br/2024/concurso-tae-ufg/"

def now():
    return datetime.now().strftime("%d/%m/%Y %H:%M:%S")

def load_state():
    if not os.path.exists(STATE_PATH):
        return []
    try:
        with open(STATE_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except Exception:
        return []

def save_state(items):
    base_dir = os.path.dirname(STATE_PATH)
    if base_dir and not os.path.exists(base_dir):
        os.makedirs(base_dir, exist_ok=True)
    with open(STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)

def telegram_send(text: str):
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        print("[WARN] TELEGRAM_TOKEN / TELEGRAM_CHAT_ID não configurados.")
        return
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {"chat_id": TELEGRAM_CHAT_ID, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True}
    try:
        r = requests.post(url, data=payload, timeout=20)
        if r.status_code != 200:
            print(f"[WARN] Telegram status {r.status_code}: {r.text}")
    except Exception as e:
        print(f"[WARN] Falha ao enviar Telegram: {e}")

def diff(old: list, new: list) -> list:
    # comparação por conteúdo (dicts)
    old_set = {json.dumps(i, sort_keys=True, ensure_ascii=False) for i in old}
    result = []
    for i in new:
        key = json.dumps(i, sort_keys=True, ensure_ascii=False)
        if key not in old_set:
            result.append(i)
    return result

def run_once():
    print(f"[{now()}] Rodando verificação…")
    current = fetch_sixth_list_items(wait_seconds=15)
    if not current:
        print(f"[{now()}] Nada encontrado (verifique page_debug.html se necessário).")
        return

    prev = load_state()
    if not prev:
        # primeira execução: armazena tudo e avisa opcionalmente
        save_state(current)
        print(f"[{now()}] State inicial salvo com {len(current)} itens.")
        telegram_send(f"📁 State inicial criado com {len(current)} itens.")
        return

    new_items = diff(prev, current)
    if new_items:
        print(f"[{now()}] {len(new_items)} novo(s) item(ns) detectado(s). Enviando…")
        lines = ["📢 <b>Novos itens em: Comunicados / Resultados</b>\n"]
        for it in new_items:
            date = it.get("date") or "Data não informada"
            title = it.get("title") or "(sem título)"
            link = it.get("link") or URL
            lines.append(f"🗓️ <b>{date}</b>\n📄 {title}\n🔗 {link}\n")
        telegram_send("\n".join(lines).strip())
        save_state(current)
    else:
        print(f"[{now()}] Nenhuma novidade.")

def seconds_until(target_hhmm: str) -> int:
    hh, mm = map(int, target_hhmm.split(":"))
    now_dt = datetime.now()
    target = datetime(now_dt.year, now_dt.month, now_dt.day, hh, mm)
    if now_dt >= target:
        target += timedelta(days=1)
    return max(1, int((target - now_dt).total_seconds()))

def main_loop():
    print(f"[{now()}] Iniciando loop diário. Próxima execução às {RUN_AT}.")
    # roda uma vez ao subir (opcional comente se não quiser)
    run_once()
    while True:
        sleep_s = seconds_until(RUN_AT)
        time.sleep(sleep_s)
        try:
            run_once()
        except Exception as e:
            print(f"[{now()}] ERRO na execução: {e}")

if __name__ == "__main__":
    main_loop()
