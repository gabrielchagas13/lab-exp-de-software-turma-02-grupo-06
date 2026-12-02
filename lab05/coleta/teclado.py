"""Verificação automática de teclado e zoom (RQ1) nas 4 telas do fluxo.

Substitui a parte "teclado" e "zoom" do checklist manual. O VoiceOver ficou fora
do escopo: as linhas dele recebem "nao_aplica" com a observação "não avaliado".

Para cada tela, abre a página no Chromium (Playwright), aperta Tab repetidas
vezes e registra o elemento focado. Critérios:
- 2.1.1 Teclado: todo controle interativo visível recebe foco por Tab (grupo de radio = 1 parada).
- 2.1.2 Sem armadilha: o foco percorre a página e volta ao início (não prende).
- 2.4.1 Pular blocos: há link "pular para o conteúdo" ou landmark <main>.
- 2.4.3 Ordem do foco: o foco não volta para cima na tela mais do que 2 vezes
  (saltos de > 100 px para cima, fora a volta final ao topo).
- 2.4.7 Foco visível: o elemento focado muda de outline/box-shadow/borda/fundo.
- 1.4.4 Zoom 200%: viewport de 640 px (= 1280 px a 200%) sem rolagem horizontal.

Navega como um usuário comum: uma tela por vez, com pausa entre elas, sem
preencher nem enviar formulário.

    python -m coleta.teclado
"""
import csv
import json
import time
from datetime import date
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = Path(__file__).resolve().parent.parent
CHECKLIST = BASE / "data" / "acessibilidade" / "checklist.csv"
DETALHE = BASE / "data" / "acessibilidade" / "teclado_detalhe.json"

TELAS = [
    ("mg_servico_perda_doc", "https://www.mg.gov.br/servico/solicitar-registro-de-ocorrencia-de-perda-de-documentos-e-objetos-pessoais"),
    ("dv_inicio", "https://www.delegaciavirtual.sids.mg.gov.br/sxgn/"),
    ("dv_alerta_perda_doc", "https://www.delegaciavirtual.sids.mg.gov.br/sxgn/ocorrencia/renderAlerta?tipoNatureza=2"),
    ("dv_identificacao_perda_doc", "https://www.delegaciavirtual.sids.mg.gov.br/sxgn/ocorrenciaPerdaDocumentosObjetos/renderIdentificacao"),
]
MAX_TABS = 150

JS_INTERATIVOS = """() => {
  const sel = 'a[href],button,input:not([type=hidden]),select,textarea,[tabindex]:not([tabindex="-1"])';
  const vis = e => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && !e.disabled; };
  // radio: o grupo inteiro é uma parada de Tab (setas movem dentro do grupo), então conta só o 1º
  const vistos = new Set();
  const els = [...document.querySelectorAll(sel)].filter(vis).filter(e => {
    if (e.type !== 'radio' || !e.name) return true;
    if (vistos.has(e.name)) return false; vistos.add(e.name); return true; });
  els.forEach((e, i) => e.setAttribute('data-kb-id', i));
  return els.length;
}"""

JS_FOCO = """() => {
  const e = document.activeElement;
  if (!e || e === document.body || e === document.documentElement) return null;
  const r = e.getBoundingClientRect();
  return {id: e.getAttribute('data-kb-id'), tag: e.tagName, y: r.top + window.scrollY,
          texto: (e.innerText || e.value || e.getAttribute('aria-label') || '').trim().slice(0, 40)};
}"""

JS_ESTILO = """(id) => {
  const e = document.querySelector(`[data-kb-id="${id}"]`); if (!e) return null;
  const s = getComputedStyle(e);
  return [s.outlineStyle, s.outlineWidth, s.outlineColor, s.boxShadow, s.borderColor, s.backgroundColor, s.textDecorationLine].join('|');
}"""

JS_PULAR = """() => {
  const main = !!document.querySelector('main,[role=main]');
  const skip = [...document.querySelectorAll('a[href^="#"]')].some(a => /pular|conte[uú]do|skip/i.test(a.innerText || ''));
  return {main, skip};
}"""


def avaliar(page, url):
    page.goto(url, wait_until="networkidle", timeout=60000)
    n_inter = page.evaluate(JS_INTERATIVOS)
    focados, sequencia = set(), []
    # começa do topo do documento: sem foco, o 1º Tab vai ao 1º elemento da ordem
    page.evaluate("() => { document.activeElement && document.activeElement.blur(); window.scrollTo(0, 0); }")
    voltou_inicio = False
    for _ in range(MAX_TABS):
        page.keyboard.press("Tab")
        f = page.evaluate(JS_FOCO)
        if f is None:  # foco saiu para a barra do navegador/body: segue apertando Tab
            continue
        if f["id"] is not None and f["id"] in focados:  # deu a volta: não há armadilha
            voltou_inicio = True
            break
        sequencia.append(f)
        if f["id"] is not None:
            focados.add(f["id"])
    nao_alcancados = page.evaluate("""(f) => [...document.querySelectorAll('[data-kb-id]')]
        .filter(e => !f.includes(e.getAttribute('data-kb-id')))
        .map(e => e.tagName.toLowerCase() + ' tabindex=' + e.getAttribute('tabindex') + ' "' + (e.innerText || e.value || '').trim().slice(0, 30) + '"')""", list(focados))

    # 2.4.3: saltos para cima > 100 px
    ys = [s["y"] for s in sequencia]
    saltos = sum(1 for a, b in zip(ys, ys[1:]) if b < a - 100)

    # 2.4.7: compara estilo com e sem foco em até 10 elementos
    amostra = [s["id"] for s in sequencia if s["id"] is not None][:10]
    sem_indicador = 0
    for i in amostra:
        page.evaluate("() => document.activeElement && document.activeElement.blur()")
        antes = page.evaluate(JS_ESTILO, i)
        page.keyboard.press("Shift")  # mantém a modalidade "teclado" para :focus-visible
        page.focus(f'[data-kb-id="{i}"]')
        page.wait_for_timeout(250)  # espera transições de CSS
        depois = page.evaluate(JS_ESTILO, i)
        if antes == depois:
            sem_indicador += 1

    pular = page.evaluate(JS_PULAR)

    page.set_viewport_size({"width": 640, "height": 900})
    page.wait_for_timeout(500)
    rolagem_h = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 1")
    page.set_viewport_size({"width": 1280, "height": 900})

    return {
        "interativos": n_inter, "focados": len(focados), "tabs": len(sequencia),
        "voltou_inicio": voltou_inicio, "saltos_para_cima": saltos,
        "amostra_foco": len(amostra), "sem_indicador_foco": sem_indicador,
        "landmark_main": pular["main"], "link_pular": pular["skip"], "rolagem_horizontal_200": rolagem_h,
        "nao_alcancados": nao_alcancados, "sequencia": sequencia,
    }


def resultados(d):
    cobertura = d["focados"] / d["interativos"] if d["interativos"] else 1
    return {
        "2.1.1": ("passa" if cobertura == 1 else "falha",
                  f"{d['focados']}/{d['interativos']} controles visíveis recebem foco por Tab"
                  + (f"; fora do Tab: {', '.join(d['nao_alcancados'][:4])}" if d["nao_alcancados"] else "")),
        "2.1.2": ("passa" if d["voltou_inicio"] or d["tabs"] < MAX_TABS else "falha",
                  "foco percorre a página e sai" if d["voltou_inicio"] else f"{d['tabs']} Tabs sem voltar ao início"),
        "2.4.1": ("passa" if d["landmark_main"] or d["link_pular"] else "falha",
                  f"link 'pular': {'sim' if d['link_pular'] else 'não'}; <main>: {'sim' if d['landmark_main'] else 'não'}"),
        "2.4.3": ("passa" if d["saltos_para_cima"] <= 2 else "falha",
                  f"{d['saltos_para_cima']} saltos do foco para cima (> 100 px)"),
        "2.4.7": ("passa" if d["sem_indicador_foco"] == 0 else "falha",
                  f"{d['sem_indicador_foco']}/{d['amostra_foco']} elementos sem mudança visual ao receber foco"),
        "1.4.4": ("falha" if d["rolagem_horizontal_200"] else "passa",
                  "rolagem horizontal a 200%" if d["rolagem_horizontal_200"] else "sem rolagem horizontal a 200%"),
    }


def main():
    detalhe = {}
    with sync_playwright() as p:
        nav = p.chromium.launch()
        ctx = nav.new_context(viewport={"width": 1280, "height": 900}, locale="pt-BR",
                              user_agent=json.loads((BASE / "config.json").read_text())["user_agent"])
        page = ctx.new_page()
        for i, (tela, url) in enumerate(TELAS):
            if i:
                time.sleep(2)
            try:
                detalhe[tela] = avaliar(page, url)
                print(tela, {k: v for k, v in detalhe[tela].items() if k != "sequencia"})
            except Exception as e:  # registra a falha sem inventar resultado
                detalhe[tela] = {"erro": f"{type(e).__name__}: {e}"}
                print(tela, "ERRO", e)
        nav.close()
    DETALHE.write_text(json.dumps(detalhe, ensure_ascii=False, indent=1), encoding="utf-8")

    with CHECKLIST.open(encoding="utf-8") as f:
        linhas = list(csv.DictReader(f))
        campos = list(linhas[0].keys())
    hoje = date.today().isoformat()
    for l in linhas:
        d = detalhe.get(l["tela"], {})
        if l["ferramenta"] == "voiceover":
            l.update(resultado="nao_aplica", observacao="VoiceOver fora do escopo final (não avaliado)",
                     avaliador="", data="")
        elif "erro" in d:
            l.update(resultado="", observacao=d["erro"][:120], avaliador="coleta/teclado.py", data=hoje)
        elif l["criterio_wcag"] in (r := resultados(d)):
            res, obs = r[l["criterio_wcag"]]
            l.update(resultado=res, observacao=obs, avaliador="coleta/teclado.py (automático)", data=hoje)
    with CHECKLIST.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        w.writerows(linhas)
    print(f"Checklist atualizado: {CHECKLIST}")


if __name__ == "__main__":
    main()
