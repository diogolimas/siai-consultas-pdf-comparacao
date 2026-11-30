"""Gera index.html (GitHub Pages) a partir da saída do harness curl-conversao-pdf/comparar.

Uso (depois de `python comparar.py` no harness):
    python gerar_relatorio.py [pasta_saida_do_harness]
Copia itext.pdf -> hotfix_<caso>.pdf e weasy.pdf -> local_<caso>.pdf e reescreve index.html.
Depois: git add -A && git commit -m "..." && git push origin main main:gh-pages
(o Pages serve a branch gh-pages; não há workflow de deploy).
"""
import html
import json
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

AQUI = Path(__file__).parent
SAIDA = Path(sys.argv[1]) if len(sys.argv) > 1 else AQUI.parent / "curl-conversao-pdf" / "comparar" / "saida"
METRICAS = ("paginas_excedentes", "sobreposicoes", "cruzam_borda", "numeros_faltando",
            "numeros_partidos", "fora_da_pagina", "fora_da_margem", "colunas_divergentes")
ESTILO = ("body{font-family:Segoe UI,sans-serif;margin:16px} table{border-collapse:collapse;width:100%}"
          " td,th{border:1px solid #ccc;padding:4px 8px;font-size:13px} .ok{color:#0a6} .fail{color:#b00}"
          " .grid{display:grid;grid-template-columns:1fr 1fr;gap:12px} iframe{width:100%;height:480px;border:1px solid #999}"
          " a{color:#036}")


def nome_caso(caso):
    arquivo, anexo, tipo = caso.split("_")
    return f"Arquivo {arquivo} — anexo {anexo[1:]} (tipo {tipo[1:]})"


def main():
    resultado = json.loads((SAIDA / "resultado.json").read_text(encoding="utf-8"))
    teste = datetime.fromtimestamp((SAIDA / "resultado.json").stat().st_mtime)
    for antigo in AQUI.glob("*.pdf"):
        antigo.unlink()
    linhas, secoes, ok_total = [], [], 0
    for caso in sorted(resultado, key=lambda c: (c.split("_")[0], int(c.split("_")[1][1:]))):
        m = resultado[caso].get("weasy", {})
        pasta = SAIDA / caso
        if not (pasta / "weasy.pdf").exists() or not (pasta / "itext.pdf").exists():
            continue
        shutil.copy(pasta / "weasy.pdf", AQUI / f"local_{caso}.pdf")
        shutil.copy(pasta / "itext.pdf", AQUI / f"hotfix_{caso}.pdf")
        ok = bool(m.get("ok"))
        ok_total += ok
        status = '<span class=ok>OK</span>' if ok else '<span class=fail>FALHA</span>'
        celulas = "".join(f"<td>{m.get(k, '-')}</td>" for k in METRICAS)
        linhas.append(f'<tr><td><a href="#{caso}">{caso}</a></td><td>{m.get("paginas", "-")}/{m.get("paginas_ref", "-")}</td>{celulas}<td>{status}</td></tr>')
        secoes.append(
            f'<h2 id="{caso}">{html.escape(nome_caso(caso))} — {status}</h2><div class=grid>'
            f'<div><h3>local WeasyPrint</h3><iframe src="local_{caso}.pdf"></iframe></div>'
            f'<div><h3>hotfix iText</h3><iframe src="hotfix_{caso}.pdf"></iframe></div></div>')
    total = len(linhas)
    cab = "".join(f"<th>{k}</th>" for k in METRICAS)
    pagina = (
        f"<!doctype html><html lang=pt-BR><head><meta charset=utf-8><title>Comparacao PDF LRF</title>"
        f"<style>{ESTILO}</style></head><body>"
        f"<h1>Relatório HTML→PDF (TCE.IO WeasyPrint vs iText hotfix)</h1>"
        f"<p style='font-size:18px;background:#eef6ff;padding:8px;border-left:4px solid #036'>"
        f"<b>Teste executado em {teste:%d/%m/%Y às %H:%M:%S}</b> · relatório gerado em {datetime.now():%d/%m/%Y %H:%M}</p>"
        f"<p>Local: API desta branch + WeasyPrint <code>{os.environ.get('WEASY_URL', 'https://10.24.0.21:8443')}</code>. "
        f"Referência: iText do hotfix (siaiconsultashotfix.tce.govrn). Harness <code>curl-conversao-pdf/comparar</code>. "
        f"Critério: todas as métricas zeradas. <code>fora_da_margem</code> = conteúdo além da margem @page de 36pt; <code>colunas_divergentes</code> = tabelas cuja fração de largura de alguma coluna difere mais de 6 pontos percentuais do iText.</p>"
        f"<h2 id=resultado>RESULTADO: {'OK' if ok_total == total else 'FALHA'} ({ok_total}/{total} casos)</h2>"
        f"<table><tr><th>Caso</th><th>páginas</th>{cab}<th>status</th></tr>{''.join(linhas)}</table>"
        f"{''.join(secoes)}</body></html>")
    (AQUI / "index.html").write_text(pagina, encoding="utf-8")
    (AQUI / "README.md").write_text(
        "# Comparação HTML→PDF — SIAI Consultas (LRF)\n\n"
        f"Relatório {ok_total}/{total} OK: WeasyPrint (TCE.IO) vs iText (hotfix). Teste de {teste:%d/%m/%Y %H:%M}.\n\n"
        "Abrir: https://diogolimas.github.io/siai-consultas-pdf-comparacao/\n\n"
        "Regerar: rodar `python comparar.py` em `../curl-conversao-pdf/comparar`, depois `python gerar_relatorio.py` e `git push origin main main:gh-pages`.\n",
        encoding="utf-8")
    print(f"{ok_total}/{total} OK -> {AQUI / 'index.html'}")


if __name__ == "__main__":
    main()
