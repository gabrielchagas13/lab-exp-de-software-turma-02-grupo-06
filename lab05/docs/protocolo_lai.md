# Acompanhamento do pedido LAI (issue #88)

Ficha de registro do protocolo. O texto do pedido e o passo a passo para
protocolar estão em [pedido_lai.md](pedido_lai.md).

## Protocolo

| Campo | Valor |
|---|---|
| Número do protocolo | **1510.000360/2026-61** |
| Data do envio | 17/11/2026 |
| Canal | e-SIC MG — <https://acessoainformacao.mg.gov.br/sistema/site/index.aspx> |
| Forma de recebimento | Pelo sistema, com avisos por e-mail |
| Órgão destinatário | Polícia Civil do Estado de Minas Gerais - PCMG |
| Solicitante | Marcus Vinicius |
| Prazo de atendimento (informado pelo e-SIC) | **09/12/2026** |
| Data de abertura (e-SIC) | 17/11/2026 17:49 |
| Prorrogação possível (+10 dias) | até 19/12/2026 |
| Situação (consulta de 02/12/2026) | **Em Tramitação** — sem resposta e sem data de resposta |

## Itens pedidos e o que voltou

| # | Item | Situação | Observação |
|---|---|---|---|
| 1 | Registros por mês (2014→) | ⏳ sem resposta | |
| 2 | Registros por natureza | ⏳ sem resposta | |
| 3 | Registros por município | ⏳ sem resposta | |
| 4 | Proporção online × presencial | ⏳ sem resposta | |
| 5 | Indisponibilidade e registros não concluídos | ⏳ sem resposta | |

## Diário

| Data | O que aconteceu |
|---|---|
| 17/11/2026 | Texto do pedido finalizado e canal confirmado (e-SIC MG). |
| 17/11/2026 | **Protocolado no e-SIC MG sob o nº 1510.000360/2026-61**, destinatário PCMG, resposta pelo sistema com avisos por e-mail, sem anexos e sem preservação de identidade. O e-SIC fixou o prazo de atendimento em 09/12/2026. |
| 02/12/2026 | Consulta ao e-SIC: situação **Em Tramitação**, campo "Data da Resposta" vazio. **Nenhuma informação recebida até o fechamento do relatório.** O prazo ainda não expirou, então não cabe recurso: cabe registrar a ausência de dados como limitação (RQ4). |
| | |

## Se a resposta chegar

1. Salvar o arquivo bruto em `data/lai/<AAAA-MM-DD>_<nome>.<ext>`, sem editar.
2. Anotar acima quais itens vieram e quais não.
3. Avisar o Gabriel: a análise (`analise/lai.py`) e a entrada no dashboard são da
   semana 2.

## Se for negado ou o prazo estourar

- Cabe recurso em **10 dias** à autoridade superior (LAI, art. 15). Registrar aqui
  a data da negativa e a do recurso.
- De qualquer modo, registrar como **limitação** no relatório final. O estudo
  segue com os números públicos de 2014–2021 citados na proposta; a resposta da
  LAI atualizaria esses números, mas não é condição para nenhuma das RQs.

## Situação no fechamento do Lab05 (02/12/2026)

**Nenhum dos cinco itens foi respondido.** O pedido continua *Em Tramitação* no
e-SIC, dentro do prazo legal (09/12/2026). Consequências assumidas no relatório:

- Os números de uso da Delegacia Virtual permanecem os da imprensa (2014–2021):
  mais de 1,5 milhão de registros até abril de 2021 e ~205,8 mil em jan–nov/2020.
- A RQ4 responde sobre a **demanda potencial** (série de furtos da SEJUSP), não
  sobre o volume efetivo da Delegacia Virtual.
- A estimativa de impacto (RQ5) usa ~225 mil registros/ano, derivada de 2020, e
  por isso aparece sempre em **faixa de cenários**, nunca como número único.
- Não cabe recurso: recurso só é cabível após negativa ou após o prazo vencido
  (LAI, art. 15). Se a resposta chegar depois da entrega, os dados entram como
  adendo, sem alterar as conclusões.
