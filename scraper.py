# scraper.py
import re
import time
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

URL = "https://sistemas.institutoverbena.ufg.br/2024/concurso-tae-ufg/"

def _abs_url(href: str) -> str:
    if not href:
        return URL
    if href.startswith("http://") or href.startswith("https://"):
        return href
    if href.startswith("/"):
        return "https://sistemas.institutoverbena.ufg.br" + href
    # relativo
    return URL.rstrip("/") + "/" + href.lstrip("/")

def fetch_sixth_list_items(wait_seconds: int = 15):
    """
    Abre a página com Chromium headless, aguarda o JS e retorna os itens (data, título, link)
    da 6ª lista <ul>/<ol> (índice 5). A data é inferida por linhas com padrão 'dd/mm/yyyy hh:mm'.
    """
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_page()
        page.goto(URL, wait_until="domcontentloaded")
        # aguardar carregamento de JS/XHR
        page.wait_for_load_state("networkidle", timeout=30000)  # até 30s
        time.sleep(wait_seconds)  # margem extra para widgets no DOM

        html = page.content()
        browser.close()

    soup = BeautifulSoup(html, "html.parser")
    lists = soup.find_all(["ul", "ol"])
    if len(lists) < 6:
        # debug opcional: salvar html
        with open("page_debug.html", "w", encoding="utf-8") as f:
            f.write(html)
        return []

    target = lists[5]
    date_re = re.compile(r"\b\d{2}/\d{2}/\d{4}\s+\d{2}:\d{2}\b")
    current_date = ""
    items = []

    # caminhar por <li> diretos
    for li in target.find_all("li", recursive=False):
        txt = li.get_text(" ", strip=True)
        m = date_re.search(txt)
        if m:
            current_date = m.group(0)

        for a in li.find_all("a", href=True):
            title = a.get_text(" ", strip=True)
            href = _abs_url(a["href"].strip())
            if title and href:
                items.append({"date": current_date, "title": title, "link": href})

    # fallback: se por algum motivo não veio nada acima, pega todos <a> da lista
    if not items:
        for a in target.find_all("a", href=True):
            title = a.get_text(" ", strip=True)
            href = _abs_url(a["href"].strip())
            if title and href:
                items.append({"date": "", "title": title, "link": href})

    return items
