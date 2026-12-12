# 0012 — Épicos por palavras-chave, antes do Haiku

**Decisão (12/12/2026, aprovada pelo dono).** Os épicos e subtemas saem de palavras-chave, na exportação, sem IA e sem custo. O briefing pede a reclassificação com o Haiku, mas ainda não há chave da Anthropic, e a IA seria um custo recorrente novo, que o dono precisa aprovar.

**Como funciona.**

- As palavras ficam em [`taxonomia.yaml`](../taxonomia.yaml), junto dos nomes. `pipeline/epicos.py` lê o arquivo; `pipeline/exportar.py` põe em cada notícia e em cada projeto ou lei do `radar.json` a lista de épicos, cada um com peso e subtemas.
- Palavra no título vale peso 1; só na linha fina, 0,5. Sem acento nem maiúsculas, com `*` para qualquer final; siglas, exatas ("IA" não pega "ia").
- Como os temas e o eixo ([ADR 0005](0005-faixas-e-classificacao-por-regras.md)), nada vai para o banco: o Haiku pode substituir as regras sem migração.
- Ocorrências, famosos e leis de homenagem ficam sem épico. O boletim policial não é política de segurança, e nome de rua não é política urbana.
- Os eventos da agenda ainda não recebem épico. Entram quando o átomo tiver o esqueleto comum.

**Medir antes de mexer.** `uv run python -m pipeline.cobertura [radar.json]` refaz a marcação com a taxonomia atual e mostra quantos itens caem em cada épico e subtema, por eixo e por instância, e uma amostra dos que ficaram sem épico. Um épico abaixo de 5% ou acima de 40% dos itens ganha um aviso. A primeira medição está em [`epicos/cobertura.md`](../epicos/cobertura.md).

**Depois, com a chave.** As tabelas `epico`, `subtema`, `item_epico` (peso 0–1) e `item_fluxo`, e o Haiku marcando épico, subtema e fluxo. As palavras-chave continuam como reserva e como base de comparação.

**Limites.** A palavra não entende o contexto: "lixo" numa fala sobre o IPVA cai em Saneamento. A correção é ajustar a lista, com um exemplo novo na taxonomia (os testes conferem que cada exemplo cai no seu subtema).
