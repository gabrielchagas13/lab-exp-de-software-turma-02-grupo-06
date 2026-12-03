# Relatório de Laboratório

| | |
|---|---|
| **Curso** | Engenharia de Software |
| **Disciplina** | Laboratório de Experimentação de Software |
| **Turno / Período** | Noite / 6º |
| **Professor(a)** | Danilo Maia |
| **Laboratório** | Lab05 — Experimento em software real: a Delegacia Virtual da Polícia Civil de Minas Gerais |
| **Grupo (trio)** | Gabriel Chagas · Marcus Vinicius · Guilherme Lana |
| **Link do repositório / GitHub Projects** | https://github.com/gabrielchagas13/lab-exp-de-software-turma-02-grupo-06 (board "KANBAN - Lab Grupo 06") |
| **Data de entrega** | 02/12/2026 |

**Artefatos deste laboratório:** dashboard estático `dashboard/index.html` · dashboard interativo `dashboard/app.py` (Streamlit) · pipeline `./run_all.sh` · dados em `data/` · proposta em `docs/proposta_s01.md`.

---

## 1. Introdução

Serviços públicos digitais passaram a ser, para muita gente, o único canal de acesso a um direito. A Delegacia Virtual da Polícia Civil de Minas Gerais é um caso extremo disso: desde 2014 ela absorveu mais de 1,5 milhão de registros de ocorrência, e cerca de 68% deles são de perda de documentos — situação em que o cidadão normalmente precisa do boletim com urgência, para tirar a segunda via de um documento ou provar que não é responsável pelo uso indevido dele. Quando um serviço assim é lento ou inacessível, o custo não aparece em nenhuma métrica de engenharia: ele é pago em tempo e em exclusão, por quem muitas vezes não tem alternativa.

O problema que investigamos é que **quase nunca se mede a qualidade desses serviços do ponto de vista de quem os usa**. Há painéis de disponibilidade e relatórios de adesão, mas raramente uma medição de acessibilidade, desempenho e segurança feita de fora, como um cidadão comum faria, e traduzida em custo social. Este laboratório faz exatamente isso.

**Questões de pesquisa e hipóteses** (registradas em `docs/proposta_s01.md` antes da coleta completa):

| RQ | Pergunta | Hipótese informal |
|---|---|---|
| **RQ1** | A Delegacia Virtual é acessível? | **H1:** o sistema não atende à WCAG 2.1 AA — há ao menos uma violação de nível A ou AA em toda tela do fluxo |
| **RQ2** | O sistema é rápido no celular? | **H2:** o LCP no celular é maior que no computador |
| **RQ3** | O sistema é seguro? | **H3:** faltam cabeçalhos de segurança recomendados (CSP, HSTS) e há bibliotecas JS com CVE conhecida |
| **RQ4** | Que demanda ele atende, e como ela mudou? | **H4:** houve queda nas ocorrências durante o isolamento (abr–jul/2020) e a sazonalidade é fraca (< 10%) |
| **RQ5** | Quanto isso custa ao cidadão? | — (estimativa por cenários, sem teste de hipótese) |

**O que o grupo propôs por conta própria** (detalhado em 3.6): simulação de poder para dimensionar o número de rodadas do Lighthouse; mapeamento automatizado do fluxo com trava de ética no código; verificação automática de teclado e zoom com Playwright; coleta passiva de segurança com cruzamento de CVEs; modelo de impacto em horas de espera com análise de sensibilidade de 18 cenários; e um segundo dashboard, interativo, em Streamlit.

## 2. Contexto

**Contexto acadêmico.** Este é o quinto e último laboratório da disciplina, e o mais aberto: o grupo escolhe o software, a pergunta, o tipo de estudo e o formato da entrega. Ele fecha um arco: o Lab01 ensinou coleta automatizada via API e o uso do GitHub Projects; o Lab02, desenho experimental com tratamentos; o Lab03, métricas de operação (DORA); o Lab04, escolha de teste de hipótese, simulação de erro tipo I e poder, e construção de dashboard. O Lab05 aplica tudo isso a um sistema que não é nosso e que não podemos controlar — o que muda o desenho de experimental para **quase-experimental e observacional**, e torna a discussão de validade a parte mais delicada do trabalho.

**Objeto de estudo.** A Delegacia Virtual de MG (`delegaciavirtual.sids.mg.gov.br`), integrada ao REDS/SIDS, medida de fora pelo fluxo público de **"perda de documentos e objetos"**, mais as duas páginas do portal `mg.gov.br` por onde o cidadão chega até ela. O enunciado veda repositórios do GitHub como objeto de pesquisa; aqui o objeto é o **sistema em produção**, não o seu código.

Os três critérios do enunciado, com evidência:

| Critério | Evidência | Fonte (acesso em 17/11/2026) |
|---|---|---|
| **Real** | Sistema oficial da PCMG, listado como serviço no portal do Estado | [mg.gov.br — Registrar ocorrência (REDS)](https://www.mg.gov.br/servico/registrar-ocorrencia-policial-reds) |
| **Em operação** | No ar desde 30/04/2014; respondeu HTTP 200 em todas as checagens; o registro online tem a mesma validade do presencial | idem; `data/disponibilidade/checagens.csv` |
| **Alto impacto** | 1.099.340 registros em 2014–2019; 205,8 mil de jan. a nov. de 2020; mais de 1,5 milhão até abr./2021; "perda de documentos" ≈ 68% dos registros | [Tribuna de Minas, 30/04/2021](https://tribunademinas.com.br/noticias/minas/30-04-2021/delegacia-virtual-da-pcmg-tem-mais-de-15-milhao-de-registros-em-sete-anos.html); [Agência Minas](https://www.agenciaminas.mg.gov.br/noticia/policia-civil-incentiva-uso-da-delegacia-virtual-107798) |

**Base teórica.** Método GQM no template de Basili, Caldiera & Rombach; características de qualidade da ISO/IEC 25010 (usabilidade/acessibilidade, eficiência de desempenho, segurança); WCAG 2.1 nível AA como critério de acessibilidade; Core Web Vitals (LCP) como métrica de desempenho percebido; Wohlin et al. (2012) para o desenho experimental e a tipologia de ameaças à validade; Lei de Goodhart e falácia de McNamara como alertas de medição.

## 3. Metodologia

### 3.1 Principais Desafios

**1. O fluxo não é inteiramente mensurável, e descobrir isso mudou o escopo.** A hipótese inicial era medir as telas do registro "até a revisão". O mapeamento (`coleta/mapa_fluxo.py`) mostrou que **só 3 das 5 telas têm URL própria**: da identificação em diante, o wizard avança por `POST` para um endpoint único, exigindo nome, CPF, RG, data de nascimento, celular, e-mail e um **captcha em imagem**. Chegar às telas 4 e 5 por script significaria preencher dados pessoais e derrotar captcha — inaceitável eticamente e, no caso de enviar, crime (CP art. 340, comunicação falsa de crime). O estudo passou a cobrir o trecho público e a tratar o resto como limitação declarada.

**2. Obter os números de uso reais.** Os dados públicos de volume param em 2021 e vêm de imprensa. Protocolamos um pedido pela Lei de Acesso à Informação (nº 1510.000360/2026-61, e-SIC MG, 17/11/2026) pedindo registros por mês, por natureza e por município. **Até o fechamento deste relatório não houve resposta** (detalhes em 4.1). Foi preciso reescrever a RQ4 para falar de **demanda potencial** (série de furtos da SEJUSP) em vez de volume efetivo da Delegacia Virtual.

**3. Medir sem derrubar e sem violar termos de uso.** O enunciado proíbe teste de carga em sistema de terceiros. Toda a coleta foi limitada a **1 requisição por segundo**, com user-agent identificado. Isso inviabilizou qualquer medição de comportamento sob carga e tornou MTBF/MTTR inestimáveis (nenhuma falha foi observada em 8 checagens).

**4. O portal de dados abertos bloqueia robôs.** `dados.mg.gov.br` responde HTTP 403 a clientes automatizados. Em vez de burlar o bloqueio (mudando user-agent), respeitamos e documentamos o download manual do CSV da SEJUSP — o que custa reprodutibilidade automática, e está dito no README.

**5. Dimensionar quantas rodadas do Lighthouse seriam necessárias.** A nota do Lighthouse varia entre execuções. Não havia, no piloto, estimativa da variância **entre rodadas** (cada tela fora medida uma vez por dispositivo). Resolvemos com simulação de poder sobre uma grade de variâncias plausíveis (3.6, inovação A).

**6. Pseudo-replicação.** Com 5 telas × 5 rodadas temos 25 pares, mas as rodadas da mesma tela não são independentes. Tratá-las como pares independentes infla a significância. Reportamos os dois testes: o pareado por (tela, rodada) e a confirmação por tela.

**7. Ambiente Windows e saída UTF-8.** Os scripts quebravam com `UnicodeEncodeError` no console do Windows (issue #93), resolvido forçando UTF-8 na saída dos módulos de coleta e análise.

### 3.2 Tomadas de Decisão

| Decisão | Alternativas consideradas | Por que esta |
|---|---|---|
| **Medir de fora, como cidadão** | Rodar o software no nosso ambiente | O código da Delegacia Virtual não é público e o sistema não é distribuível. Medir de fora é o único caminho viável — e é o ponto de vista do GQM (o cidadão) |
| **Combinar dois caminhos** (qualidade do produto + dados de operação) | Um só caminho | O enunciado valoriza a combinação, e as RQ4/RQ5 só fazem sentido com dados de operação para dar escala ao achado de qualidade |
| **Parar na tela de identificação** | Preencher com dados fictícios para seguir adiante | Ética e legalidade. A trava está no código: `SessaoSomenteLeitura` recusa POST/PUT/DELETE/PATCH, e um teste automatizado verifica |
| **5 rodadas por tela e perfil** | 1 rodada (bastaria para H2) ou 10 | A simulação de poder (3.6 A) mostrou que 5 bastam para detectar 1,25× com 5 telas na pior variância da grade. Rodadas extras servem também para estimar variância e as notas |
| **Três perfis de rede** (4G, 3G, computador) | Só mobile × desktop | O 3G distingue "lento para quem tem rede boa" de "inviável para quem não tem" — e é a realidade de parte do interior de MG |
| **Testes não paramétricos** (Wilcoxon, δ de Cliff) | Teste t | LCP e peso são assimétricos e a nota do Lighthouse é **ordinal**. Decisão herdada do Lab04, que mostrou o t de Welch perder poder nesse tipo de dado |
| **Impacto em faixa de cenários** | Um número único de horas/ano | A fração de acessos pelo celular é desconhecida. Publicar um número único seria falsa precisão; a faixa é análise de sensibilidade |
| **Verificação de teclado automatizada** | Teste manual com VoiceOver | Falta de tempo e de equipamento para o teste com leitor de tela. Automatizamos o que dá (teclado, foco, zoom) e **declaramos o resto como não feito**, em vez de alegar cobertura que não temos |
| **Respeitar o HTTP 403 do dados.mg.gov.br** | Trocar user-agent para contornar | Contornar bloqueio é violar termo de uso. O custo foi reprodutibilidade; o benefício, integridade |
| **Limite de WIP = 10 na coluna "In progress"** | Sem limite | Trio pequeno e tarefas curtas; o limite existe para impedir acúmulo de tarefas abertas ao fim da sprint |

### 3.3 Etapas

| Sprint | Entregas | Responsável(is) | Issues |
|---|---|---|---|
| **Lab05S01** | Proposta: software e os 3 critérios, RQ1–RQ5, GQM, hipóteses e 1ª versão das 7 categorias | Gabriel Chagas | [#85](../../issues/85) |
| **Lab05S01** | Série mensal da SEJUSP: pandemia, sazonalidade, RMBH × interior (RQ4) | Gabriel Chagas | [#86](../../issues/86) |
| **Lab05S01** | Dashboard com as seções de todas as RQs | Gabriel Chagas | [#87](../../issues/87) |
| **Lab05S01** | Mapeamento do fluxo "perda de documento" (3 de 5 telas, sem enviar nada) | Marcus Vinicius | [#90](../../issues/90) |
| **Lab05S01** | Protocolo do pedido de acesso à informação (LAI) | Marcus Vinicius | [#88](../../issues/88) |
| **Lab05S01** | Plano de análise detalhado: teste por hipótese, escalas, α e tamanho de efeito | Guilherme Lana | [#103](../../issues/103) |
| **Lab05S01** | Simulação de poder para definir o nº de rodadas do Lighthouse | Guilherme Lana | [#104](../../issues/104) |
| **Lab05S02** | Lighthouse com 4G/3G e 5 rodadas por tela (RQ1, RQ2) | Marcus Vinicius | [#91](../../issues/91) |
| **Lab05S02** | Coleta de segurança: cabeçalhos HTTP, TLS e bibliotecas JS (RQ3) | Marcus Vinicius | [#92](../../issues/92) |
| **Lab05S02** | Validação dos dados coletados | Marcus Vinicius | [#93](../../issues/93) |
| **Lab05S02** | Descritiva, Wilcoxon pareado celular × computador e tamanho do efeito (RQ2) | Guilherme Lana | [#94](../../issues/94) |
| **Lab05S02** | Ameaças à validade (4 tipos) | Guilherme Lana | [#95](../../issues/95) |
| **Lab05S02** | Verificação de teclado, foco e zoom (RQ1) — VoiceOver ficou fora do escopo | Gabriel Chagas | [#89](../../issues/89) |
| **Lab05S03** | Rodada final de coleta e pipeline de um comando (`run_all.sh`) | Marcus Vinicius | [#99](../../issues/99) |
| **Lab05S03** | Análise de segurança (RQ3) e testes automatizados | Marcus Vinicius | [#100](../../issues/100) |
| **Lab05S03** | Impacto: horas de espera/ano e população com deficiência (RQ5) + sensibilidade | Guilherme Lana | [#101](../../issues/101) |
| **Lab05S03** | 7 categorias revisadas, conclusões e limitações | Gabriel Chagas | [#96](../../issues/96) |
| **Lab05S03** | Incorporar a resposta da LAI na série de demanda — **encerrada sem os dados**, por falta de resposta do órgão | Gabriel Chagas | [#97](../../issues/97) |
| **Final** | Dashboard final (preencher as seções em construção) | Gabriel Chagas | [#98](../../issues/98) |
| **Final** | Relatório: disponibilidade, conceitos aplicados e reaproveitamento dos labs anteriores | Gabriel Chagas | [#105](../../issues/105) |
| **Final** | Roteiro da apresentação de 10 min | Gabriel Chagas · Marcus Vinicius · Guilherme Lana | [#102](../../issues/102) |
| **Final** | Documento final e apresentação (entrega de 5 pts) | Gabriel Chagas · Marcus Vinicius · Guilherme Lana | [#106](../../issues/106) |

**Distribuição do trabalho:** o Lab05 tem **22 issues** (#85 a #106), todas fechadas — **8** do Gabriel (planejamento, método e dashboard), **7** do Marcus (instrumentação e coleta), **5** do Guilherme (análise e impacto) e **2** compartilhadas pelo trio (roteiro e entrega final). A divisão segue os papéis A, B e C sugeridos pelo enunciado. Nenhuma issue ficou aberta, o que é o que o board mostra no fechamento: nada em *Backlog*, *In progress* ou *In review*.

**Configuração do processo.** Board **GitHub Projects (v2)**, "KANBAN - Lab Grupo 06", vinculado ao repositório do grupo, com cinco visões (*Backlog*, *Priority board*, *Team items*, *Roadmap*, *My items*).

| Coluna | Limite de WIP | Significado |
|---|---|---|
| **Backlog** | 10 | Item ainda não iniciado |
| **In progress** | 10 | Em execução por alguém |
| **In review** | 10 | Em revisão por outro integrante |
| **Done** | — | Concluído |

**Política de WIP:** limite de **10 itens simultâneos** em cada uma das três colunas de trabalho. A justificativa é o tamanho do trio e a granularidade das tarefas: com issues curtas, um teto de 10 impede que a sprint termine com trabalho pela metade espalhado pelo board, sem ser tão apertado a ponto de bloquear três pessoas trabalhando em paralelo em frentes diferentes (método, coleta e análise).

O board tem quatro colunas, e não as cinco sugeridas pelo template (`Backlog → To Do → Doing → Review → Done`): o grupo manteve *Backlog* acumulando também o papel de *To Do*, e usa *In progress* e *In review* como *Doing* e *Review*. A etapa de revisão por um segundo integrante, que é o ponto do *Review*, está preservada.

Cada tarefa das tabelas acima corresponde a uma issue, e **quem fecha a issue apresenta o bloco correspondente** — regra que o grupo adotou desde o Lab04.

![Board KANBAN - Lab Grupo 06 ao final do Lab05](img/kanban_board.png)

*Board no fechamento do laboratório: **Backlog 0/10, In progress 0/10, In review 0/10 e 101 itens em Done**, acumulados ao longo dos cinco laboratórios. Nenhum item ficou aberto.*

### 3.4 Ferramentas

| Ferramenta | Versão | Para quê |
|---|---|---|
| **Google Lighthouse** | 13.6.0 (fixada via `npx lighthouse@13.6.0`) | Acessibilidade (axe-core), desempenho (LCP, FCP, TBT, CLS), peso de página |
| **axe-core** | embutido no Lighthouse | Detecção automática de violações WCAG |
| **Playwright** | ≥ 1.40 (Chromium) | Verificação automática de teclado, foco e zoom (`coleta/teclado.py`) |
| **Python** | 3.12 | Toda a coleta e análise |
| **pandas / NumPy** | — | Manipulação e estatística descritiva |
| **SciPy** | — | Wilcoxon pareado, Kruskal-Wallis, binomial exato |
| **Plotly** | 7.1.0 | Gráficos do dashboard e as figuras da seção 4.2 |
| **Streamlit** | 1.68.0 | Dashboard interativo (`dashboard/app.py`) |
| **requests** | — | Coleta de disponibilidade, cabeçalhos HTTP e mapeamento do fluxo |
| **ssl / socket** (biblioteca padrão) | — | Versões de TLS aceitas e validade do certificado |
| **pytest** | — | 29 testes automatizados da coleta e da análise |
| **GitHub Projects (v2)** | — | Processo: board "KANBAN - Lab Grupo 06" |
| **e-SIC MG** | — | Pedido de acesso à informação (LAI) |

Nenhuma biblioteca de terceiros foi usada para consultar APIs: os scripts de coleta são próprios do grupo.

### 3.5 Tabela de Métricas

| RQ | Métrica | Definição Operacional | Unidade / Escala | Ferramenta / Fonte |
|---|---|---|---|---|
| RQ1 | **M1** Nota de acessibilidade | Mediana, entre as 5 rodadas, da nota da categoria *accessibility* do Lighthouse na tela | 0–100, **ordinal** | Lighthouse 13.6.0 |
| RQ1 | **M2** Violações WCAG | Nº de auditorias de acessibilidade com *score* = 0 e peso > 0, por tela; e a lista dos identificadores | contagem (razão) / nominal | axe-core via Lighthouse |
| RQ1 | **M3** Conclusão só com teclado | Para cada um dos 6 critérios (2.1.1, 2.1.2, 2.4.1, 2.4.3, 2.4.7, 1.4.4): passa / falha, por tela | nominal | `coleta/teclado.py` (Playwright) |
| RQ2 | **M4** LCP | *Largest Contentful Paint* em ms, por (tela, perfil, rodada); agregado pela mediana das 5 rodadas | ms, **razão** | Lighthouse, com *throttling* simulado |
| RQ2 | **M5** Peso da página | Soma dos bytes transferidos (`total-byte-weight`) ÷ 1024 | KB, **razão** | Lighthouse |
| RQ2 | **M6** Nota de performance | Mediana da nota da categoria *performance* | 0–100, **ordinal** | Lighthouse |
| RQ3 | **M7** Configuração de TLS | Versões aceitas (1.0/1.1/1.2/1.3) por handshake direto; dias até expirar o certificado | nominal + dias (razão) | `ssl`/`socket` |
| RQ3 | **M8** Cabeçalhos ausentes | Nº de cabeçalhos da lista de referência (CSP, HSTS, X-Frame-Options, X-Content-Type-Options, Referrer-Policy, Permissions-Policy) não presentes na resposta HTTP | contagem (razão) | `coleta/seguranca.py` |
| RQ3 | **M9** Bibliotecas com CVE | Nº de CVEs distintas associadas às versões de bibliotecas JS identificadas no HTML, por cruzamento com tabela de CVEs públicas | contagem (razão) | `coleta/seguranca.py` + CVE/NVD |
| RQ4 | **M10** Registros online/ano | Nº de boletins da Delegacia Virtual por ano | contagem (razão) | Imprensa (2014–2021); LAI — **sem resposta** |
| RQ4 | **M11** Ocorrências/mês | Furtos consumados registrados em MG, por mês | contagem (razão) | SEJUSP-MG, dados abertos |
| RQ4 | **M12** Desvio sazonal | (média do mês ÷ média geral − 1) × 100, sobre a série dessazonalizada por ano | %, razão | `analise/sejusp.py` |
| RQ5 | **M13** Horas de espera/ano | registros/ano × [fração celular × Σ LCP das telas no perfil celular + (1 − fração) × Σ LCP no computador] ÷ 3600 — **medida derivada** | horas/ano, razão | `analise/impacto.py` |
| RQ5 | **M14** População com deficiência visual em MG | População de MG × taxa nacional de deficiência visual do Censo 2022 (7,9 mi ÷ 203,1 mi) | pessoas, razão | IBGE, Censo 2022 |

### 3.6 Inovações Propostas pelo Grupo (30% da nota)

**A. Simulação de poder para dimensionar a coleta** *(metodologia alternativa)*. Em vez de escolher "5 rodadas" por hábito, reaproveitamos a técnica do Lab04: simular o experimento 1.000 vezes com a verdade conhecida e contar as rejeições. Modelamos, em escala log, a diferença celular − computador como efeito + variação entre telas + ruído de rodada, e varremos uma grade de σ entre rodadas (0,05 a 0,30), porque essa variância **não** saía do piloto. Resultado em `data/poder/poder_rodadas.csv`: com as 5 telas, 5 rodadas dão poder ≥ 80% até para um efeito de 1,25×; com apenas 3 telas, cobrem 1,5×. **Onde aparece:** seção 4.3, e justifica o *n* da coleta inteira.

**B. Trava de ética no código, não no combinado** *(arquitetura de coleta)*. O mapeador do fluxo usa uma sessão HTTP que **recusa qualquer método que não seja GET ou HEAD** (`SessaoSomenteLeitura`), com teste automatizado que falha se alguém trocar por POST. A regra ética deixa de depender da disciplina de quem edita o arquivo. **Onde aparece:** 3.2, 4.1 e `tests/test_mapa_fluxo.py`.

**C. Verificação automática de teclado e zoom** *(métrica adicional)*. O Lighthouse não avalia navegação por teclado. Escrevemos um verificador em Playwright que percorre a página com Tab e checa 6 critérios WCAG: alcance por teclado (2.1.1), ausência de armadilha (2.1.2), landmarks (2.4.1), ordem de foco (2.4.3), foco visível (2.4.7) e ausência de rolagem horizontal a 200% (1.4.4). **Onde aparece:** 4.2/4.3 (RQ1) — e é o que separou "barreira para leitor de tela" de "barreira para teclado", conclusão que o axe sozinho não permitiria.

**D. Coleta passiva de segurança com cruzamento de CVEs** *(RQ adicional)*. A RQ3 não estava no roteiro óbvio de "medir desempenho de site". Identificamos versões de bibliotecas JS pelo HTML, cruzamos com CVEs públicas e medimos TLS por handshake direto — tudo passivo, sem nenhum teste de intrusão. **Onde aparece:** 4.2/4.3 (RQ3).

**E. Modelo de impacto com análise de sensibilidade** *(métrica derivada)*. M13 traduz LCP em horas de espera por ano da população. Como dois parâmetros são desconhecidos (fração de acessos pelo celular e rede real), publicamos **18 cenários** em vez de um número. **Onde aparece:** 4.2/4.3 (RQ5) e na conclusão.

**F. Dois dashboards, um deles interativo** *(ferramenta)*. Além do `dashboard/index.html` estático (bom para publicar e entregar), um dashboard em **Streamlit** (`dashboard/app.py`) com sete seções, filtros por tela e perfil, download dos dados brutos de cada RQ e uma **calculadora de impacto ao vivo**: o avaliador muda registros/ano, fração de celular, rede e número de telas, e vê o resultado recalculado com as medianas de LCP realmente medidas. **Onde aparece:** é o artefato de apresentação do trabalho.

## 4. Resultados

### 4.1 Coleta de Dados

| Fonte | Volume coletado | Observações |
|---|---|---|
| **Lighthouse** | **75 execuções válidas** (5 telas × 3 perfis × 5 rodadas), de 81 registradas — as 6 rodadas de aquecimento são descartadas | Nenhuma execução com erro (`coleta/validar.py`) |
| **Mapeamento do fluxo** | 3 telas alcançáveis por GET, de 5 identificadas | 2 telas exigem POST com dados pessoais e captcha — não coletadas |
| **Acessibilidade (teclado/zoom)** | **56 verificações** (4 telas × 14 critérios) | Automáticas; VoiceOver **não** executado |
| **Segurança** | 30 checagens de cabeçalho, 2 hosts com TLS, 16 referências a bibliotecas JS | Coleta passiva |
| **SEJUSP** | **175 meses** (2012–2026) de furtos consumados | Download manual: o portal bloqueia robôs (HTTP 403) |
| **Disponibilidade** | **8 checagens** (5 páginas × 2 horários), todas HTTP 200 | Insuficiente para MTBF/MTTR |
| **LAI (PCMG)** | **0 registros recebidos** | Ver abaixo |

**Tratamento de dados.** A primeira rodada de cada combinação (tela, perfil) é descartada como aquecimento, e execuções com erro são excluídas (`analise/desempenho.carregar`). Não houve outlier removido: a variação entre rodadas é pequena nas telas da Delegacia Virtual e grande nas do `mg.gov.br`, e essa diferença é um achado, não ruído a limpar.

> ### ⚠️ O pedido de acesso à informação não foi respondido
>
> Protocolamos em **17/11/2026** um pedido pela Lei de Acesso à Informação (Lei 12.527/2011) no e-SIC MG, destinatário **Polícia Civil do Estado de Minas Gerais**, pedindo cinco conjuntos de contagens agregadas sobre o uso da Delegacia Virtual: registros por mês, por natureza, por município, proporção online × presencial e registros de indisponibilidade.
>
> | | |
> |---|---|
> | Protocolo | **1510.000360/2026-61** |
> | Abertura | 17/11/2026, 17:49 |
> | Órgão | Polícia Civil do Estado de Minas Gerais — PCMG |
> | Prazo de atendimento informado pelo sistema | **09/12/2026** |
> | Situação em 02/12/2026 | **Em Tramitação** — campo "Data da Resposta" vazio |
>
> **Nenhum dos cinco itens foi respondido até o fechamento deste relatório.** A issue #97 ("Incorporar resposta da LAI na série de demanda") foi encerrada **sem os dados**, justamente por isso. O prazo legal ainda não expirou, então não cabe recurso (LAI, art. 15): cabe registrar a ausência como limitação. As consequências assumidas são: (i) os números de uso permanecem os da imprensa, de 2014 a 2021; (ii) a RQ4 responde sobre **demanda potencial**, não sobre o volume efetivo da Delegacia Virtual; (iii) a estimativa de impacto usa ~225 mil registros/ano derivados de 2020 e por isso aparece sempre em faixa de cenários. O acompanhamento está em `docs/protocolo_lai.md`.

### 4.2 Visualização Gráfica

**RQ1 — A Delegacia Virtual é acessível?**

![Nota de acessibilidade por tela](img/fig_rq1_acessibilidade.png)

As telas da Delegacia Virtual ficam entre **77 e 80**; as do `mg.gov.br`, entre **92 e 96**. Nenhuma tela da DV alcança a faixa "boa" (≥ 90). As cinco violações presentes em **todas** as telas da DV são `color-contrast`, `html-has-lang`, `image-alt`, `link-name` e `tabindex`.

**RQ2 — O sistema é rápido no celular?**

![LCP por tela e perfil](img/fig_rq2_desempenho.png)

Cada ponto é uma das 5 rodadas. As telas da DV ficam entre **1,8 e 2,1 s no 4G** (dentro do limite "bom" de 2,5 s) e passam de **3,9 s no 3G**. As páginas do `mg.gov.br` — por onde o cidadão chega — levam **6,5 a 6,7 s no 4G** e **10 a 14 s no 3G**, e pesam ~2 MB contra ~400 KB das telas da DV.

| Comparação | Mediana A | Mediana B | Razão | Wilcoxon | δ de Cliff | Telas na direção |
|---|---|---|---|---|---|---|
| Celular 4G × computador | 2,08 s | 0,57 s | **3,6×** | p = 6,15×10⁻⁶ (n = 25) | **1,00** (grande) | 5/5 |
| Celular 3G × celular 4G | 4,28 s | 2,08 s | **2,1×** | p = 6,15×10⁻⁶ | 0,52 (grande) | 5/5 |

**RQ3 — O sistema é seguro?**

![Exposição de segurança por host](img/fig_rq3_seguranca.png)

| | Delegacia Virtual | mg.gov.br |
|---|---|---|
| Content-Security-Policy | ❌ | ❌ |
| HSTS | ✅ | ❌ |
| X-Frame-Options / X-Content-Type-Options | ❌ / ❌ | ✅ / ✅ |
| Aceita TLS 1.0 e 1.1 (obsoletos, RFC 8996) | sim | sim |
| TLS 1.3 | não | não |
| Bibliotecas com CVE | jQuery 1.9.1 e 1.11.1, jQuery UI 1.10.3, Bootstrap 4.0.0 | jQuery 1.9.1 (também carrega 3.7.1) |
| **CVEs distintas** | **10** | **4** |

**RQ4 — Que demanda ele atende, e como ela mudou?**

![Furtos consumados em MG por mês](img/fig_rq4_demanda.png)

Furtos consumados caíram de 315 mil (2015) para 207 mil (2025). No isolamento (abr–jul/2020) a média mensal ficou **31,9% abaixo** do mesmo período de 2019. A sazonalidade é fraca: maior desvio **+5,3%** (março). A região metropolitana de BH responde por 11% a 14% da série, em leve alta (10,9% em 2012 → 13,7% em 2025).

**RQ5 — Quanto isso custa ao cidadão?**

![Horas de espera por ano nos 18 cenários](img/fig_rq5_impacto.png)

Somando o LCP das 4 telas do fluxo, a espera por registro é de **12,3 s no celular 4G**, 26,6 s no 3G e 2,8 s no computador. Com ~225 mil registros/ano e 70% deles no celular em 4G, são **≈ 587 horas/ano** apenas esperando telas aparecerem. Nos 18 cenários a faixa vai de **469 a 2.484 h/ano**; se todos usassem computador, de 172 a 298 h.

### 4.3 Discussão

**RQ1 / H1 — confirmada pelo axe-core, com uma ressalva que muda a recomendação.** As cinco violações aparecem em todas as telas da DV, então a proporção de telas com ≥ 1 violação A/AA é 5/5 (binomial exato unilateral, p = 0,031). Mas a verificação de teclado **passou** nas três telas da DV: todos os controles recebem foco, não há armadilha, há landmark `<main>`, o foco é visível e não há rolagem horizontal a 200%. **Dá para chegar à identificação só com o teclado.** Quem falha no teclado é o `mg.gov.br`, com 4 links de rodapé em `tabindex=-1`, fora da ordem de Tab (falha 2.1.1).

A conclusão correta é mais precisa do que a hipótese: as barreiras da Delegacia Virtual são para **quem usa leitor de tela** — página sem idioma declarado (`html-has-lang`), imagens sem alternativa textual, links sem nome acessível — e não para quem navega por teclado. Essa distinção só existe por causa da inovação C; com o axe sozinho, teríamos dito "inacessível" sem saber para quem.

**RQ2 / H2 — confirmada, e o culpado não é quem parecia.** O efeito é grande e unânime: δ de Cliff = 1,00 significa que **toda** medição no celular 4G foi mais lenta que **toda** medição no computador. O Wilcoxon sobre os 25 pares dá p = 6,15×10⁻⁶; a confirmação por tela (5/5 na mesma direção, p = 0,031) sustenta a conclusão mesmo sob a crítica de pseudo-replicação do desafio 6.

O achado útil é outro: **o gargalo do fluxo não é a Delegacia Virtual**. As telas dela respeitam o limite de 2,5 s no 4G. O que estoura são as páginas do portal que levam até ela, com ~2 MB e mais de 6 s. Uma recomendação ingênua ("otimizem a Delegacia Virtual") erraria o alvo.

**RQ3 / H3 — confirmada.** Faltam CSP nos dois hosts e HSTS no `mg.gov.br`; ambos aceitam TLS 1.0/1.1, formalmente obsoletos desde a RFC 8996 (2021), e nenhum oferece TLS 1.3. A Delegacia Virtual carrega quatro bibliotecas com **10 CVEs públicas distintas**, predominantemente XSS (CVE-2020-11022/11023 no jQuery < 3.5; CVE-2021-41182 a 41184 no jQuery UI < 1.13). **Isto mede exposição, não exploração:** nenhum teste de intrusão foi feito, e nada indica que as falhas tenham sido usadas.

**RQ4 / H4 — confirmada, mas respondendo uma pergunta menor do que a planejada.** A queda de 31,9% no isolamento e a sazonalidade máxima de +5,3% confirmam H4. Porém, sem a resposta da LAI, a série mede **furtos registrados por qualquer canal**, não boletins da Delegacia Virtual. A hipótese se confirma; a pergunta original — "que demanda *este sistema* atende?" — fica respondida apenas por aproximação, e isso é uma limitação de construto, não um resultado.

**RQ5 — a tradução do achado técnico em custo social.** As 469 a 2.484 h/ano são o custo agregado de esperar telas carregarem. Para dimensionar: no cenário central (70% celular, 4G), são ~587 horas — **o equivalente a uma pessoa esperando, sem parar, por 24 dias**. E a faixa não é imprecisão: é sensibilidade declarada sobre dois parâmetros que não temos como conhecer sem a LAI.

Para as ~800 mil pessoas com deficiência visual em MG (estimativa pela taxa nacional do Censo 2022), o custo relevante não é o tempo, e sim as barreiras da RQ1 — que são corrigíveis com mudanças de uma linha.

**O que as inovações acrescentaram.** A simulação de poder (A) tirou o *n* do chute e mostrou que 5 rodadas bastavam — evitando tanto subdimensionar quanto desperdiçar coleta. A trava de ética (B) transformou uma promessa em invariante testável. A verificação de teclado (C) **contradisse parcialmente** a leitura ingênua de H1 e mudou a recomendação final. A análise de segurança (D) acrescentou uma dimensão inteira de qualidade que o enunciado não pedia. O modelo de impacto (E) é o que conecta "LCP de 2,1 s" a "24 dias de espera", sem o qual o trabalho terminaria em números sem significado. O dashboard interativo (F) permite ao avaliador testar os pressupostos em vez de aceitá-los.

**Ameaças à validade.** As completas estão em `docs/proposta_s01.md` §6; as principais:

- **Conclusão:** as 5 rodadas da mesma tela não são independentes (pseudo-replicação). *Mitigação:* teste por tela reportado ao lado, correção de Holm para a família de 4 hipóteses, tamanho de efeito sempre junto do p-valor.
- **Interna:** o *throttling* é simulado e o servidor pode ter variado entre as medições. *Mitigação:* mesma máquina e rede, rodadas em dias e horários diferentes, horário registrado.
- **Construto:** LCP não é a experiência completa; o axe detecta parte das violações WCAG; a verificação de teclado é heurística e **não substitui leitor de tela**; segurança avaliada só passivamente; a série da SEJUSP não é o uso da Delegacia Virtual.
- **Externa:** só as telas públicas (3 de 5), só MG, janela curta de medição, aparelho emulado (Moto G Power).

**O que não é possível afirmar:** que a Delegacia Virtual é inutilizável por quem usa leitor de tela (há barreiras, não houve teste com usuários); que alguma CVE foi explorada; quanto tempo os cidadãos de fato esperam; que o resultado vale para outras delegacias virtuais ou para o formulário após a identificação; qual é a disponibilidade de longo prazo do sistema.

## 5. Conclusão

**A Delegacia Virtual de Minas Gerais carrega rápido, mas não é acessível nem está atualizada em segurança.** As telas dela respeitam o limite de 2,5 s no celular 4G — o trecho lento do fluxo é o portal `mg.gov.br` que leva até ela, com mais de 6 s no 4G e até 14 s no 3G. Dá para completar a identificação só com o teclado, mas todas as telas têm barreiras WCAG que afetam especificamente quem usa leitor de tela, e o sistema carrega bibliotecas JavaScript com 10 CVEs públicas, sem CSP e aceitando TLS obsoleto. A demanda potencial do serviço caiu ao longo da década e é pouco sazonal, com uma queda clara no isolamento de 2020.

**Recomendações, como consultoria para o órgão gestor:**

1. **Acessibilidade — alto retorno, custo quase nulo.** Declarar `lang="pt-BR"`, dar texto alternativo às imagens, dar nome acessível aos links e remover `tabindex` positivo. São correções de uma linha cada, que atingem uma população estimada em **800 mil mineiros com deficiência visual**.
2. **Segurança — atualização de rotina.** Atualizar jQuery (≥ 3.5), jQuery UI (≥ 1.13.2) e Bootstrap (≥ 4.3.1); adicionar CSP, X-Frame-Options e X-Content-Type-Options; desativar TLS 1.0/1.1 e habilitar TLS 1.3.
3. **Desempenho — otimizar o portal, não o sistema.** Reduzir o peso das páginas do `mg.gov.br` que levam à Delegacia Virtual (~2 MB), ou apontar os canais de busca direto para a DV. É aqui que estão as centenas de horas de espera.

**Limitações principais:** o pedido LAI não foi respondido, então o volume real de uso é de 2021; só 3 das 5 telas do fluxo são mensuráveis de fora; o teste com leitor de tela não foi executado; a disponibilidade tem 8 checagens, insuficientes para MTBF/MTTR; e a taxa de deficiência visual é nacional, aplicada a MG.

**O que faríamos com mais tempo ou recursos:** executar o teste com usuários reais de leitor de tela — é a lacuna que mais pesa, porque é a única forma de transformar "violação detectada" em "barreira vivida"; manter a coleta de disponibilidade por semanas para estimar MTBF/MTTR de verdade; e, se a LAI chegasse, cruzar o volume real de registros por natureza com a série da SEJUSP para medir que fração da demanda migrou para o canal digital. Das inovações, as que mais valeriam expandir são a **verificação automática de acessibilidade** (C) — que poderia virar uma ferramenta de auditoria contínua de serviços gov.br — e o **modelo de impacto** (E), que dá linguagem de política pública a métricas de engenharia.

## 6. Referências

- BASILI, V.; CALDIERA, G.; ROMBACH, H. D. *The Goal Question Metric Approach*. Encyclopedia of Software Engineering, 1994.
- WOHLIN, C. et al. *Experimentation in Software Engineering*. Springer, 2012.
- ZUSE, Horst. *A framework of software measurement*. Walter de Gruyter, 2013.
- ISO/IEC 25010:2011 — *Systems and software Quality Requirements and Evaluation (SQuaRE)*.
- W3C. *Web Content Accessibility Guidelines (WCAG) 2.1*, 2018. https://www.w3.org/TR/WCAG21/
- IETF. *RFC 8996 — Deprecating TLS 1.0 and TLS 1.1*, 2021. https://www.rfc-editor.org/rfc/rfc8996
- BRASIL. *Lei nº 12.527, de 18 de novembro de 2011* (Lei de Acesso à Informação).
- IBGE. *Censo Demográfico 2022: pessoas com deficiência*. https://agenciadenoticias.ibge.gov.br/agencia-noticias/2012-agencia-de-noticias/noticias/43463-censo-2022-brasil-tem-14-4-milhoes-de-pessoas-com-deficiencia
- SEJUSP-MG. *Dados abertos: ocorrências policiais*. https://dados.mg.gov.br
- TRIBUNA DE MINAS. *Delegacia Virtual da PCMG tem mais de 1,5 milhão de registros em sete anos*, 30/04/2021.
- AGÊNCIA MINAS. *Polícia Civil incentiva uso da Delegacia Virtual*. https://www.agenciaminas.mg.gov.br/noticia/policia-civil-incentiva-uso-da-delegacia-virtual-107798
