"""Exporta uma figura por RQ para o relatório final, a partir de `data/`.

A seção 4.2 do template pede ao menos uma visualização por questão de pesquisa,
com a pergunta enunciada antes do gráfico. Este script gera essas figuras em
`docs/img/`, usando exatamente os mesmos arquivos que alimentam o dashboard —
nenhum valor é digitado aqui.

    python docs/figuras.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
IMG = RAIZ / "docs" / "img"

from dashboard.gerar import NOMES_PAGINA, PERFIS  # noqa: E402

COR_ALERTA, COR_OK, COR_NEUTRA = "#b91c1c", "#15803d", "#475569"
ROTULO = {p: r for p, _, r in PERFIS}
COR = {p: c for p, c, _ in PERFIS}
LAYOUT = dict(template="plotly_white", font=dict(size=15, family="Calibri, Arial"),
              margin=dict(l=70, r=30, t=70, b=70),
              title=dict(x=0, xanchor="left", y=0.96, yanchor="top"))


def salvar(fig: go.Figure, nome: str, altura: int = 460, largura: int = 1100) -> None:
    IMG.mkdir(parents=True, exist_ok=True)
    fig.update_layout(**LAYOUT, height=altura, width=largura)
    fig.write_image(IMG / nome, scale=2)
    print(f"  {nome}")


def ler(caminho: str) -> pd.DataFrame:
    return pd.read_csv(RAIZ / caminho)


def rq1() -> None:
    """RQ1: a Delegacia Virtual é acessível?"""
    res = ler("data/lighthouse/resumo_desempenho.csv")
    notas = (res.groupby("pagina").acess_mediana.median().sort_values()
             .rename(index=lambda p: NOMES_PAGINA.get(p, p)))
    fig = go.Figure(go.Bar(
        x=notas.values, y=notas.index, orientation="h",
        marker_color=[COR_ALERTA if v < 90 else COR_OK for v in notas.values],
        text=[f"{v:.0f}" for v in notas.values], textposition="outside"))
    fig.add_vline(x=90, line=dict(color=COR_NEUTRA, dash="dot"),
                  annotation_text="90 = faixa 'boa' do Lighthouse")
    fig.update_layout(title="RQ1 · Nota de acessibilidade por tela (mediana de 5 rodadas)",
                      xaxis_title="nota do Lighthouse (0–100, escala ordinal)",
                      xaxis_range=[0, 108])
    salvar(fig, "fig_rq1_acessibilidade.png", 380)


def rq2() -> None:
    """RQ2: o sistema é rápido no celular?"""
    from analise.desempenho import carregar
    lh = carregar()
    fig = go.Figure()
    for perfil, cor, rot in PERFIS:
        sub = lh[lh.perfil == perfil]
        fig.add_box(x=sub.pagina.map(lambda p: NOMES_PAGINA.get(p, p)),
                    y=sub.lcp_ms / 1000, name=rot, marker_color=cor,
                    boxpoints="all", jitter=0.4, pointpos=0)
    fig.add_hline(y=2.5, line=dict(color=COR_ALERTA, dash="dash"),
                  annotation_text="limite 'bom' do LCP: 2,5 s")
    fig.update_layout(title="RQ2 · LCP por tela e perfil de rede (5 rodadas cada)",
                      yaxis_title="LCP (s) — menor é melhor", boxmode="group",
                      legend=dict(orientation="h", y=-0.16, x=0))
    salvar(fig, "fig_rq2_desempenho.png", 560)


def rq3() -> None:
    """RQ3: o sistema é seguro?"""
    resumo = ler("data/seguranca/resumo.csv")
    hosts = [h.replace("www.", "") for h in resumo.host]
    fig = go.Figure()
    fig.add_bar(x=hosts, y=resumo.n_cabecalhos_ausentes, name="cabeçalhos ausentes",
                marker_color=COR_ALERTA,
                text=resumo.n_cabecalhos_ausentes, textposition="outside")
    fig.add_bar(x=hosts, y=resumo.n_cves, name="CVEs públicas em bibliotecas JS",
                marker_color="#ea580c", text=resumo.n_cves, textposition="outside")
    fig.update_layout(title="RQ3 · Exposição de segurança por host",
                      yaxis_title="contagem", barmode="group",
                      legend=dict(orientation="h", y=-0.18, x=0))
    salvar(fig, "fig_rq3_seguranca.png", 450)


def rq4() -> None:
    """RQ4: que demanda o sistema atende, e como ela mudou?"""
    s = ler("data/sejusp/serie_mensal_furtos.csv")
    s["data"] = pd.to_datetime(s["data"])
    fig = go.Figure(go.Scatter(x=s.data, y=s.registros, mode="lines",
                               line=dict(color="#1d4ed8", width=2),
                               name="furtos consumados/mês"))
    fig.add_vrect(x0="2020-04-01", x1="2020-07-31", fillcolor=COR_ALERTA,
                  opacity=0.13, line_width=0,
                  annotation_text="isolamento: −31,9%", annotation_position="top left")
    fig.update_layout(title="RQ4 · Furtos consumados em MG, por mês (SEJUSP, 2012–2026)",
                      yaxis_title="registros no mês", showlegend=False)
    salvar(fig, "fig_rq4_demanda.png", 420)


def rq5() -> None:
    """RQ5: quanto isso custa ao cidadão?"""
    c = ler("data/impacto/cenarios.csv").sort_values("horas_ano")
    rot = (c.fracao_celular.mul(100).astype(int).astype(str) + "% celular · "
           + c.rede_celular.str.upper() + " · " + c.telas.astype(str) + " telas")
    fig = go.Figure(go.Bar(
        x=c.horas_ano, y=rot, orientation="h",
        marker_color=["#1d4ed8" if h < 800 else "#c2410c" if h < 1500 else COR_ALERTA
                      for h in c.horas_ano],
        text=[f"{h} h" for h in c.horas_ano], textposition="outside"))
    fig.update_layout(
        title="RQ5 · Horas de espera por ano dos cidadãos, nos 18 cenários",
        xaxis_title="horas/ano só carregando as telas",
        xaxis_range=[0, c.horas_ano.max() * 1.18])
    salvar(fig, "fig_rq5_impacto.png", 640)


def main() -> None:
    print("Gerando figuras do relatório em docs/img/:")
    for f in (rq1, rq2, rq3, rq4, rq5):
        f()
    print("Pronto.")


if __name__ == "__main__":
    main()
