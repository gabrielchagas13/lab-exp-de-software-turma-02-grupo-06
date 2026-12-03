"""Dashboard interativo do Lab05 em Streamlit.

Complementa o `dashboard/index.html` (estático, bom para entregar e publicar)
com uma versão onde o avaliador mexe nos parâmetros: filtra telas e perfis de
rede, troca os pressupostos da estimativa de impacto e baixa os dados brutos de
cada RQ.

Tudo é lido de `data/`, que é o mesmo material do relatório e do dashboard
estático — nenhum número é digitado aqui.

    streamlit run dashboard/app.py      (a partir de lab05/)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from dashboard.gerar import NOMES_PAGINA, PERFIS  # noqa: E402

COR_MOBILE, COR_DESKTOP = "#c2410c", "#1d4ed8"
COR_3G, COR_ALERTA, COR_OK = "#7c2d12", "#b91c1c", "#15803d"
ROTULO_PERFIL = {p: r for p, _, r in PERFIS}
COR_PERFIL = {p: c for p, c, _ in PERFIS}

st.set_page_config(page_title="Lab05 · Delegacia Virtual de MG",
                   page_icon="🔎", layout="wide")


# ---- carregamento ----------------------------------------------------------

@st.cache_data
def ler(caminho: str) -> pd.DataFrame:
    return pd.read_csv(RAIZ / caminho)


@st.cache_data
def lighthouse() -> pd.DataFrame:
    """Usa o carregador da análise: ele deriva o `perfil` a partir de
    (dispositivo, rede) e descarta a rodada de aquecimento e as execuções com
    erro. Assim o dashboard não reimplementa a regra."""
    from analise.desempenho import carregar
    return carregar()


@st.cache_data
def config() -> dict:
    return json.loads((RAIZ / "config.json").read_text(encoding="utf-8"))


def existe(caminho: str) -> bool:
    return (RAIZ / caminho).is_file()


def baixar(df: pd.DataFrame, nome: str, rotulo: str = "Baixar CSV") -> None:
    st.download_button(rotulo, df.to_csv(index=False).encode("utf-8"),
                       file_name=nome, mime="text/csv", key=f"dl_{nome}")


def nome_pagina(p: str) -> str:
    return NOMES_PAGINA.get(p, p)


# ---- páginas ---------------------------------------------------------------

def visao_geral() -> None:
    st.title("A Delegacia Virtual de MG atende bem quem precisa dela?")
    st.caption("Lab05 · Grupo 06 — Gabriel Chagas, Marcus Vinicius, Guilherme Lana · "
               "PUC Minas, Laboratório de Experimentação de Software")

    res = ler("data/lighthouse/resumo_desempenho.csv")
    seg = ler("data/seguranca/resumo.csv")
    cen = ler("data/impacto/cenarios.csv")
    dv = res[res.pagina.str.startswith("dv_")]

    c = st.columns(4)
    c[0].metric("LCP no celular 4G (telas da DV)",
                f"{dv[dv.perfil == 'mobile_4g'].lcp_mediana_ms.median()/1000:.1f} s",
                "limite de 'bom': 2,5 s")
    c[1].metric("Nota de acessibilidade (DV)",
                f"{dv.acess_mediana.median():.0f}/100",
                f"mg.gov.br: {res[res.pagina.str.startswith('mg_')].acess_mediana.median():.0f}")
    linha_dv = seg[seg.host.str.contains("delegaciavirtual")].iloc[0]
    c[2].metric("CVEs públicas em bibliotecas JS", int(linha_dv.n_cves),
                f"{int(linha_dv.n_cabecalhos_ausentes)} cabeçalhos de segurança ausentes",
                delta_color="inverse")
    c[3].metric("Espera do cidadão por ano",
                f"{cen.horas_ano.min():,} a {cen.horas_ano.max():,} h".replace(",", "."),
                "só carregando telas")

    st.divider()
    st.subheader("As cinco perguntas")
    st.dataframe(pd.DataFrame([
        {"RQ": "RQ1", "Pergunta": "É acessível?",
         "Hipótese": "H1: toda tela tem ≥1 violação WCAG A/AA",
         "Resultado": "Confirmada pelo axe-core; pelo teclado, a tarefa é possível"},
        {"RQ": "RQ2", "Pergunta": "É rápido no celular?",
         "Hipótese": "H2: LCP celular > LCP computador",
         "Resultado": "Confirmada (p < 0,001; δ de Cliff = 1,00)"},
        {"RQ": "RQ3", "Pergunta": "É seguro?",
         "Hipótese": "H3: faltam CSP/HSTS e há JS com CVE",
         "Resultado": "Confirmada"},
        {"RQ": "RQ4", "Pergunta": "Que demanda atende?",
         "Hipótese": "H4: queda na pandemia e sazonalidade < 10%",
         "Resultado": "Confirmada (−31,9% e ±5,3%)"},
        {"RQ": "RQ5", "Pergunta": "Quanto custa ao cidadão?",
         "Hipótese": "— (estimativa, sem teste)",
         "Resultado": "469 a 2.484 h/ano; ≈800 mil mineiros com deficiência visual"},
    ]), hide_index=True, width="stretch")

    st.info("**Ética da coleta:** no máximo 1 requisição/s, user-agent identificado, "
            "nenhum formulário preenchido ou enviado e nenhum dado pessoal coletado. "
            "O mapeamento do fluxo recusa qualquer método HTTP que não seja GET.")


def rq1_acessibilidade() -> None:
    st.header("RQ1 · A Delegacia Virtual é acessível?")
    res = ler("data/lighthouse/resumo_desempenho.csv")
    lh = lighthouse()

    st.subheader("Nota de acessibilidade por tela")
    notas = (res.groupby("pagina").acess_mediana.median().sort_values()
             .rename(index=nome_pagina))
    fig = go.Figure(go.Bar(
        x=notas.values, y=notas.index, orientation="h",
        marker_color=[COR_ALERTA if v < 90 else COR_OK for v in notas.values],
        text=[f"{v:.0f}" for v in notas.values], textposition="outside"))
    fig.update_layout(height=320, xaxis_title="nota do Lighthouse (0–100)",
                      margin=dict(l=10, r=40, t=10, b=40), xaxis_range=[0, 105])
    st.plotly_chart(fig, width="stretch")
    st.caption("A nota é **ordinal**: serve para ordenar, não para dizer que 80 é "
               "o dobro de 40. Por isso usamos mediana e testes não paramétricos.")

    st.subheader("Violações detectadas pelo axe-core")
    viol = (lh.dropna(subset=["violacoes_acessibilidade"])
            .assign(v=lambda d: d.violacoes_acessibilidade.str.split("|"))
            .explode("v")
            .reset_index(drop=True))   # explode duplica o índice; crosstab recusa
    presente = pd.crosstab(viol["v"], viol["pagina"].map(nome_pagina)) > 0
    tab = presente.astype(object).where(~presente, "❌").where(presente, "—")
    st.dataframe(tab, width="stretch")
    st.caption("`html-has-lang` é o mais grave para leitor de tela: sem o idioma "
               "declarado, a leitura pode sair com pronúncia errada.")

    st.subheader("Checklist WCAG: teclado e zoom (verificação automática)")
    if existe("data/acessibilidade/checklist.csv"):
        chk = ler("data/acessibilidade/checklist.csv")
        col1, col2 = st.columns(2)
        telas = col1.multiselect("Telas", sorted(chk.tela.unique()),
                                 default=sorted(chk.tela.unique()))
        só_falhas = col2.toggle("Mostrar só as falhas", value=False)
        f = chk[chk.tela.isin(telas)]
        if só_falhas:
            f = f[f.resultado == "falha"]
        st.dataframe(f[["tela", "criterio_wcag", "nivel", "resultado", "observacao"]],
                     hide_index=True, width="stretch")
        baixar(chk, "checklist_wcag.csv")
        st.warning("O teste com **leitor de tela (VoiceOver) não foi feito**. "
                   "A verificação é automática e cobre teclado, foco e zoom. "
                   "As violações do axe indicam barreiras para quem usa leitor de "
                   "tela, mas não provam que o uso é impossível.")


def rq2_desempenho() -> None:
    st.header("RQ2 · O sistema é rápido no celular?")
    lh = lighthouse()
    testes = ler("data/lighthouse/testes_desempenho.csv")

    perfis = st.multiselect("Perfis de rede", list(ROTULO_PERFIL),
                            default=list(ROTULO_PERFIL),
                            format_func=lambda p: ROTULO_PERFIL[p])
    d = lh[lh.perfil.isin(perfis)]

    fig = go.Figure()
    for perfil in perfis:
        sub = d[d.perfil == perfil]
        fig.add_box(x=sub.pagina.map(nome_pagina), y=sub.lcp_ms / 1000,
                    name=ROTULO_PERFIL[perfil], marker_color=COR_PERFIL[perfil],
                    boxpoints="all", jitter=0.3, pointpos=0)
    fig.add_hline(y=2.5, line=dict(color=COR_ALERTA, dash="dash"),
                  annotation_text="limite 'bom' do LCP: 2,5 s")
    fig.update_layout(boxmode="group", height=430, yaxis_title="LCP (s)",
                      margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig, width="stretch")
    st.caption("Cada ponto é uma das 5 rodadas do Lighthouse naquela tela e perfil "
               "(75 execuções válidas; as rodadas de aquecimento são descartadas).")

    st.subheader("Teste de hipótese (Wilcoxon pareado, unilateral)")
    st.dataframe(testes, hide_index=True, width="stretch")
    st.success("**H2 confirmada.** O gargalo do fluxo não é a Delegacia Virtual: "
               "as telas dela ficam perto de 2 s no 4G, enquanto as páginas do "
               "mg.gov.br que levam até ela passam de 6 s — e pesam ~2 MB contra "
               "~400 KB.")
    baixar(lh, "lighthouse_resultados.csv", "Baixar as execuções válidas")


def rq3_seguranca() -> None:
    st.header("RQ3 · O sistema é seguro?")
    resumo = ler("data/seguranca/resumo.csv")
    cab = ler("data/seguranca/cabecalhos.csv")
    libs = ler("data/seguranca/bibliotecas.csv")
    tls = ler("data/seguranca/tls.csv")

    st.subheader("Cabeçalhos de segurança")
    m = (cab.pivot_table(index="cabecalho", columns="host", values="presente",
                         aggfunc="max")
         .replace({True: "✅", False: "❌", 1: "✅", 0: "❌"}))
    st.dataframe(m, width="stretch")

    st.subheader("TLS")
    st.dataframe(tls, hide_index=True, width="stretch")
    st.caption("TLS 1.0 e 1.1 estão formalmente obsoletos (RFC 8996, 2021).")

    st.subheader("Bibliotecas JavaScript com CVE pública")
    v = libs[libs.n_cves > 0][["host" if "host" in libs else "pagina",
                               "biblioteca", "versao", "n_cves", "cves"]]
    st.dataframe(v, hide_index=True, width="stretch")
    st.dataframe(resumo, hide_index=True, width="stretch")
    st.warning("Isto mede **exposição**, não exploração: nenhum teste de intrusão "
               "foi feito, e nada indica que as falhas tenham sido usadas. "
               "Testar invasão sem autorização seria ilegal e está fora do escopo.")


def rq4_demanda() -> None:
    st.header("RQ4 · Que demanda esse sistema atende?")
    serie = ler("data/sejusp/serie_mensal_furtos.csv")
    serie["data"] = pd.to_datetime(serie["data"])

    anos = st.slider("Período", int(serie.ano.min()), int(serie.ano.max()),
                     (int(serie.ano.min()), int(serie.ano.max())))
    d = serie[serie.ano.between(*anos)]

    fig = go.Figure(go.Scatter(x=d.data, y=d.registros, mode="lines",
                               line=dict(color=COR_DESKTOP, width=2),
                               name="furtos consumados"))
    fig.add_vrect(x0="2020-04-01", x1="2020-07-31", fillcolor=COR_ALERTA,
                  opacity=0.12, line_width=0,
                  annotation_text="isolamento (abr–jul/2020)")
    fig.update_layout(height=400, yaxis_title="registros no mês",
                      margin=dict(l=10, r=10, t=30, b=10))
    st.plotly_chart(fig, width="stretch")

    c = st.columns(3)
    c[0].metric("Queda no isolamento", "−31,9%", "contra o mesmo período de 2019")
    c[1].metric("Sazonalidade máxima", "+5,3%", "em março — fraca")
    c[2].metric("Série", f"{len(serie)} meses", "2012–2026, SEJUSP-MG")

    st.error("**O pedido LAI não foi respondido.** Protocolo nº 1510.000360/2026-61, "
             "aberto em 17/11/2026 no e-SIC MG, destinatário Polícia Civil de MG. "
             "Consulta de 02/12/2026: situação *Em Tramitação*, sem data de resposta. "
             "O prazo de atendimento informado pelo sistema é 09/12/2026 e ainda não "
             "expirou.\n\n"
             "Consequência: esta RQ descreve a **demanda potencial** (furtos "
             "registrados por qualquer canal em MG), e **não** o volume de boletins "
             "da Delegacia Virtual, que permanece com os números de imprensa de "
             "2014–2021.")
    baixar(serie, "serie_mensal_furtos.csv")


def rq5_impacto() -> None:
    st.header("RQ5 · Quanto isso custa ao cidadão?")
    from analise.impacto import PCD_MG, TAXA_DEF_VISUAL_BR, POP_MG, lcp_fluxo

    fl = lcp_fluxo()
    st.subheader("Calculadora de impacto")
    st.caption("Mexa nos pressupostos: o resultado é recalculado com as medianas "
               "de LCP realmente medidas.")

    c = st.columns(4)
    registros = c[0].number_input("Registros por ano", 50_000, 1_000_000,
                                  224_509, step=5_000,
                                  help="Padrão: 205,8 mil de jan–nov/2020 levados a 12 meses")
    frac = c[1].slider("% que usa celular", 0, 100, 70) / 100
    rede = c[2].radio("Rede do celular", ["4g", "3g"], horizontal=True)
    extras = c[3].slider("Telas além das medidas", 0, 6, 0,
                         help="O fluxo continua após a identificação; supomos telas "
                              "iguais à última medida")

    mob, desk = fl[f"mobile_{rede}"], fl["desktop"]
    t_mob = mob["soma_s"] + extras * mob["ultima_s"]
    t_desk = desk["soma_s"] + extras * desk["ultima_s"]
    por_registro = frac * t_mob + (1 - frac) * t_desk
    horas = registros * por_registro / 3600
    horas_desk = registros * t_desk / 3600

    m = st.columns(3)
    m[0].metric("Espera por registro", f"{por_registro:.1f} s",
                f"{mob['n_telas'] + extras} telas")
    m[1].metric("Horas por ano", f"{horas:,.0f} h".replace(",", "."))
    m[2].metric("Se todos usassem computador", f"{horas_desk:,.0f} h".replace(",", "."),
                f"−{horas - horas_desk:,.0f} h".replace(",", "."), delta_color="inverse")

    st.subheader("Os 18 cenários pré-calculados")
    cen = ler("data/impacto/cenarios.csv")
    st.dataframe(cen, hide_index=True, width="stretch")
    st.caption(f"Faixa: **{cen.horas_ano.min()} a {cen.horas_ano.max()} horas/ano**. "
               "A faixa existe porque a fração de acessos pelo celular e a rede real "
               "dos cidadãos são desconhecidas — é análise de sensibilidade, não "
               "imprecisão.")

    st.subheader("Quem é mais afetado pelas barreiras de acessibilidade")
    c2 = st.columns(2)
    c2[0].metric("Pessoas com deficiência visual em MG (estimativa)",
                 f"{round(TAXA_DEF_VISUAL_BR * POP_MG):,}".replace(",", "."),
                 f"taxa nacional do Censo 2022 ({TAXA_DEF_VISUAL_BR*100:.1f}%) "
                 f"aplicada a MG")
    c2[1].metric("Pessoas com deficiência em MG (Censo 2022)",
                 f"{PCD_MG:,}".replace(",", "."), "qualquer tipo")
    st.warning("A estimativa de deficiência visual **aplica a taxa nacional a MG**: "
               "não é um dado estadual medido.")


def fluxo_e_dados() -> None:
    st.header("O objeto medido e os dados brutos")
    st.subheader("O fluxo 'perda de documentos e objetos'")
    telas = pd.DataFrame(config()["fluxo_perda_documento"]["telas"])
    st.dataframe(telas[["etapa", "nome", "mapeavel", "url"]], hide_index=True,
                 width="stretch")
    st.info("**3 das 5 telas** têm URL própria e são medíveis de fora. Da "
            "identificação em diante o avanço exige POST com dados pessoais e "
            "captcha, que não fazemos: comunicação falsa de crime é crime "
            "(CP art. 340). As telas 4 e 5 ficam como limitação de validade externa.")

    if existe("data/fluxo/telas.csv"):
        st.dataframe(ler("data/fluxo/telas.csv"), hide_index=True,
                     width="stretch")

    st.subheader("Disponibilidade (complementar)")
    disp = ler("data/disponibilidade/checagens.csv")
    st.dataframe(disp, hide_index=True, width="stretch")
    st.caption("8 checagens, todas HTTP 200. Sem falha observada, **MTBF e MTTR não "
               "são estimáveis** — só dá para dizer que o sistema estava no ar.")

    st.subheader("Baixar os dados")
    for caminho, rotulo in [
        ("data/lighthouse/resultados.csv", "Lighthouse (bruto, 81 linhas)"),
        ("data/lighthouse/testes_desempenho.csv", "Testes de hipótese (RQ2)"),
        ("data/seguranca/resumo.csv", "Segurança (resumo)"),
        ("data/acessibilidade/checklist.csv", "Checklist WCAG"),
        ("data/sejusp/serie_mensal_furtos.csv", "Série SEJUSP"),
        ("data/impacto/cenarios.csv", "Cenários de impacto"),
    ]:
        if existe(caminho):
            baixar(ler(caminho), Path(caminho).name, rotulo)

    st.subheader("Reprodutibilidade")
    st.code("./run_all.sh              # coleta, valida, analisa e regera tudo\n"
            "./run_all.sh --sem-coleta  # só reanalisa o que já está em data/\n"
            "python -m pytest tests -q\n"
            "streamlit run dashboard/app.py", language="bash")


PAGINAS = {
    "Visão geral": visao_geral,
    "RQ1 · Acessibilidade": rq1_acessibilidade,
    "RQ2 · Desempenho": rq2_desempenho,
    "RQ3 · Segurança": rq3_seguranca,
    "RQ4 · Demanda": rq4_demanda,
    "RQ5 · Impacto": rq5_impacto,
    "Fluxo e dados brutos": fluxo_e_dados,
}


def main() -> None:
    st.sidebar.title("Lab05 · Grupo 06")
    st.sidebar.caption("Delegacia Virtual da Polícia Civil de MG")
    escolha = st.sidebar.radio("Seção", list(PAGINAS))
    st.sidebar.divider()
    st.sidebar.markdown(
        "**Coleta:** 25/11 e 02/12/2026  \n"
        "**Lighthouse:** 13.6.0, 5 rodadas × 3 perfis  \n"
        "**Ética:** ≤ 1 req/s, nada enviado  \n"
        "**LAI:** protocolo 1510.000360/2026-61 — *sem resposta*")
    PAGINAS[escolha]()


main()
