# Lab 05: Delegacia Virtual de MG em produção

Experimento sobre um software real, em operação e de alto impacto: a **Delegacia Virtual da Polícia Civil de Minas Gerais**, que recebeu mais de 1,5 milhão de boletins online desde 2014.

**Pergunta:** a Delegacia Virtual atende bem, em acessibilidade, desempenho e disponibilidade, a demanda que absorveu? Quanto isso custa ao cidadão?

- Proposta completa (critérios, GQM, hipóteses, 7 categorias, ameaças, plano, piloto): [docs/proposta_s01.md](docs/proposta_s01.md)
- Mapa do fluxo "perda de documento": [docs/fluxo_perda_documento.md](docs/fluxo_perda_documento.md)
- Texto do pedido pela LAI: [docs/pedido_lai.md](docs/pedido_lai.md) e acompanhamento em [docs/protocolo_lai.md](docs/protocolo_lai.md)

## Requisitos
- Python 3.12+, Node.js 18+ e Google Chrome (para o Lighthouse)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest -q
```

## Coleta
```bash
python -m coleta.disponibilidade   # 1 GET por página, ≥ 1 s entre elas
python -m coleta.teclado           # teclado e zoom (WCAG) nas 4 telas, preenche o checklist
python -m coleta.lighthouse        # 5 rodadas × (mobile 4G, mobile 3G, desktop), Lighthouse 13.6.0 fixado
python -m coleta.seguranca         # cabeçalhos HTTP, versões TLS, bibliotecas JS com CVE (só GET)
python -m coleta.validar           # confere os dados coletados
python -m analise.desempenho       # RQ2: descritiva + Wilcoxon pareado + delta de Cliff
python -m analise.checklist_wcag   # RQ1: resumo do teste manual (teclado + VoiceOver)
python -m coleta.mapa_fluxo        # telas do fluxo perda de documento (GET apenas)
```
Fluxo medido ("perda de documento"): página do serviço no mg.gov.br → início da Delegacia Virtual → alerta → identificação. A tela seguinte exige nome, CPF e e-mail reais, então a medição para na identificação (nada é preenchido nem enviado).
As páginas medidas ficam em `config.json`. Para o estudo longitudinal, agende com cron (a partir de `lab05/`):
```
*/15 * * * *    cd <caminho>/lab05 && .venv/bin/python -m coleta.disponibilidade
0 8,12,18,23 * * * cd <caminho>/lab05 && .venv/bin/python -m coleta.lighthouse
```

### Dados da SEJUSP (download manual)
O portal dados.mg.gov.br responde HTTP 403 para clientes automatizados, e nós respeitamos o bloqueio. Baixe pelo navegador o conjunto **"Dados abertos: ocorrências policiais"** da SEJUSP, salve em `data/sejusp/ocorrencias.csv` e rode:
```bash
python -m analise.perfil_sejusp
```

## Ética
Nenhum boletim é enviado (comunicação falsa de crime é crime, CP art. 340). Nenhum formulário é preenchido automaticamente, nenhum dado pessoal é coletado, e o limite é de 1 requisição/s. No mapeamento do fluxo a proibição está no código: `SessaoSomenteLeitura` recusa POST, e um teste automatizado verifica isso.

## Dados
| Arquivo | Conteúdo |
|---|---|
| `data/disponibilidade/checagens.csv` | timestamp, página, status HTTP, ok, tempo (s), bytes, erro |
| `data/lighthouse/resultados.csv` | perfil (dispositivo + rede), repetição (0 = piloto), notas (perf., acess., boas práticas, SEO), LCP, FCP, TBT, CLS, peso, violações de acessibilidade |
| `data/lighthouse/raw/` | JSON bruto do Lighthouse (não versionado: é grande) |
python -m coleta.lighthouse        # mobile + desktop, Lighthouse 13.6.0 fixado
python -m coleta.mapa_fluxo        # telas do fluxo perda de documento (GET apenas)
| `data/seguranca/` | cabeçalhos, TLS e bibliotecas JS (com CVEs) |
| `data/acessibilidade/checklist.csv` | teste manual WCAG por tela (preenchido à mão) |
| `data/sejusp/` | CSV da SEJUSP baixado manualmente |

## Processo de desenvolvimento (2 semanas)

A semana 1 cobre as sprints Lab05S01 e Lab05S02, e a semana 2 cobre a Lab05S03 e a entrega final. Cada tarefa vira uma issue no GitHub Projects, e quem fecha a issue apresenta o bloco correspondente (regra do Lab04).

Papéis: **Gabriel Chagas** (A: planejamento, método e dashboard), **Marcus Vinicius** (B: instrumentação e coleta), **Guilherme Lana** (C: análise e impacto).

### Semana 1: proposta, coleta e análise (Lab05S01 + Lab05S02)
| Tarefa | Responsável | Código / artefato | Status |
|---|---|---|---|
| Proposta com as RQ1–RQ5, GQM, hipóteses e 7 categorias (1ª versão) | Gabriel Chagas | `docs/proposta_s01.md` | ✅ Pronto |
| Série mensal da SEJUSP: pandemia, sazonalidade, RMBH × interior (RQ4) | Gabriel Chagas | `analise/sejusp.py` | ✅ Pronto |
| Dashboard com as seções de todas as RQs | Gabriel Chagas | `dashboard/gerar.py` → `dashboard/index.html` | ✅ Pronto |
| Protocolar o pedido LAI | Marcus Vinicius | `docs/pedido_lai.md`, `docs/protocolo_lai.md` | ✅ Protocolado em 17/11/2026 (nº 1510.000360/2026-61); **sem resposta até 02/12/2026**, prazo 09/12 |
| Verificação de teclado, foco e zoom (RQ1) — issue #89 | Gabriel Chagas | `coleta/teclado.py`, `data/acessibilidade/checklist.csv`, `analise/checklist_wcag.py` | ✅ Automática em 4 telas × 14 critérios. **VoiceOver ficou fora do escopo** e está declarado como limitação no relatório |
| Mapear as telas do fluxo "perda de documento" até a revisão (sem enviar) | Marcus Vinicius | `coleta/mapa_fluxo.py`, `docs/fluxo_perda_documento.md`, `config.json` | ✅ Pronto (3 de 5 telas medíveis por GET; as 2 seguintes exigem dados pessoais) |
| Lighthouse com 4G/3G e 5 rodadas por tela (RQ1, RQ2) | Marcus Vinicius | `coleta/lighthouse.py` | ✅ Pronto |
| Coleta de segurança: cabeçalhos HTTP, TLS, bibliotecas JS (RQ3) | Marcus Vinicius | `coleta/seguranca.py` | ✅ Pronto |
| Validação dos dados coletados | Marcus Vinicius | `coleta/validar.py` | ✅ Pronto |
| Descritiva + Wilcoxon pareado celular × computador + tamanho do efeito (RQ2) | Guilherme Lana | `analise/desempenho.py` | ✅ Pronto |
| Ameaças à validade (4 tipos) | Guilherme Lana | `docs/proposta_s01.md` §6 | ✅ Pronto |
| Plano de análise detalhado: teste por hipótese, escalas, α e efeito | Guilherme Lana | `docs/proposta_s01.md` §9 | ✅ Pronto |
| Simulação de poder para o nº de rodadas do Lighthouse | Guilherme Lana | `analise/poder.py`, `data/poder/poder_rodadas.csv`, `docs/proposta_s01.md` §8 | ✅ Pronto (5 rodadas mantidas; σ entre rodadas a confirmar na S02) |

### Semana 2: impacto, conclusões e entrega (Lab05S03 + Final)
| Tarefa | Responsável | Código / artefato | Status |
|---|---|---|---|
| 7 categorias revisadas, conclusões e limitações | Gabriel Chagas | `docs/relatorio_final.md` | ✅ Pronto (atualizar RQ1 após o teste manual) |
| Resposta da LAI na série de demanda (se chegar) | Gabriel Chagas | `analise/lai.py` | ❌ Não realizada: pedido sem resposta até a entrega (registrado como limitação) |
| Dashboard final (preencher as seções "em construção") | Gabriel Chagas | `dashboard/gerar.py` | ✅ Pronto (RQ1 manual e LAI como pendentes) |
| Rodada final de coleta e pipeline de um comando | Marcus Vinicius | `run_all.sh` | ✅ Pronto |
| Análise de segurança (RQ3) e testes automatizados | Marcus Vinicius | `analise/seguranca.py`, `tests/` | ✅ Pronto |
| Impacto: horas de espera/ano e população com deficiência (RQ5) + sensibilidade | Guilherme Lana | `analise/impacto.py` | ✅ Pronto |
| Roteiro da apresentação de 10 min | Todo o grupo | `docs/roteiro_apresentacao.md` | ✅ Pronto |
| Relatório final no formato do template da disciplina | Todo o grupo | `docs/relatorio_final.md` + `docs/img/` | ✅ Pronto |
| Dashboard interativo (Streamlit) | Marcus Vinicius | `dashboard/app.py` | ✅ Pronto |

### Dashboards
São dois, com o mesmo conteúdo e públicos diferentes:

```bash
python -m dashboard.gerar       # estático -> dashboard/index.html (entrega e publicação)
streamlit run dashboard/app.py  # interativo: filtros, download dos dados e calculadora de impacto
./run_all.sh --sem-coleta       # valida, testa, reanalisa e regera o dashboard estático
python docs/figuras.py          # exporta as figuras do relatório para docs/img/
```

Relatório: [docs/relatorio_final.md](docs/relatorio_final.md) · Roteiro: [docs/roteiro_apresentacao.md](docs/roteiro_apresentacao.md)
