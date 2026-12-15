# 0015 — Fontes públicas seguem a Lei de Acesso à Informação

**Data:** 15/12/2026

**Problema.** Órgãos públicos fechavam a coleta com o robots.txt: a API do Diário Oficial de BH (`Disallow: /`), a API do Senado (403 até no robots.txt), o portal de dados abertos de Minas (`/api/` fechado). Nos três casos, o dado é público e o próprio órgão publica a API para sistemas externos. Em 15/12/2026, a API do Senado respondeu 200 ao nosso robô, identificado; só o robots.txt devolvia 403.

**A lei.** A Lei de Acesso à Informação (12.527/2011), no art. 8º, § 3º, III, manda os sites dos órgãos públicos "possibilitar o acesso automatizado por sistemas externos em formatos abertos, estruturados e legíveis por máquina". Vale para a União, os estados e os municípios. O robots.txt é uma convenção (RFC 9309), não lei: num órgão público, quando contradiz a LAI, é descuido de configuração, e a lei prevalece. Decisão do dono do projeto.

**Decisão.** Em órgãos públicos brasileiros:

- O robots.txt não proíbe. Ele só diz quanto esperar entre acessos, e a espera pedida é respeitada até 60 s.
- Termos de uso que proíbem robôs não valem contra a LAI para informação pública.
- Órgão público é quem está nos domínios que o registro.br só entrega a eles (`.gov.br`, `.leg.br`, `.jus.br`, `.mp.br`, `.def.br`) ou na lista `OUTROS_PUBLICOS` de `connectors/http.py` (hoje, a UFMG).

**O que continua igual, mesmo em órgão público:**

- O robô se identifica (`RadarCivico`, com contato). Nunca se passa por navegador.
- Coleta com baixa frequência e uma requisição por vez.
- O que a fonte recusa de fato continua recusado: 401, 403 na página, conexão derrubada. Não trocamos de endereço de saída nem de identidade para passar.
- Nada de login, captcha ou desafio de JavaScript. O que pede isso fica de fora.
- Formulário público de busca pode ser enviado como a página o envia, com os campos escondidos que ela entrega a qualquer visitante: isso é usar o formulário, não contorná-lo. Só para consultar (`ClienteEducado.consultar`).
- LGPD: agentes públicos e empresas, sim; cidadãos comuns, não.

**Fora dessa regra.** Veículos, empresas, ONGs e organismos internacionais (o Mercosul, por exemplo) seguem o princípio 3 como antes: robots.txt e termos de uso mandam. Exceções, só por decisão do dono e com ADR, como a [0006](0006-brazil-journal.md).

**Quando o órgão recusa mesmo.** Fica registrado com o motivo, e a recusa vira conteúdo no Placar da transparência (backlog).

## Como ficou cada fonte, em 15/12/2026

Testes feitos com o robô identificado, uma requisição por vez.

| Órgão | Porta | Resposta | Como ficou |
|---|---|---|---|
| Prefeitura de BH | API do Diário Oficial (`api-dom.pbh.gov.br`) | 200; o robots.txt tem `Disallow: /` | Ligada (`dom_bh`) |
| Câmara de BH | Busca de proposições | "Pesquisa de fonte não autorizada", mesmo com o formulário como a página envia | Recusa de fato |
| Câmara de BH | Busca de reuniões e resultado do plenário (.docx) | 200 | Ligada (`cmbh_plenario`) |
| Senado | API de dados abertos (`/dadosabertos/processo`) | 200; o robots.txt devolve 403 | Ligada (`senado`) |
| Presidência | `www.planalto.gov.br` | Conexão derrubada | Recusa de fato |
| Presidência | `legislacao.presidencia.gov.br` | "Sistema indisponível temporariamente" | Fora do ar; testar de novo |
| Presidência | RSS de notícias em `gov.br/planalto` | 200, mas a última notícia é de 27/09/2026 | Parado; não ligado |
| Imprensa Nacional | Diário Oficial da União (`in.gov.br`) | Tudo redireciona para a página da Imprensa Nacional; o INLABS pede conta | Sem porta aberta |
| STF | `portal.stf.jus.br`, `noticias.stf.jus.br`, `transparencia.stf.jus.br` | 403 em tudo, até no robots.txt | Recusa de fato |
| Governo de Minas | Portal de dados abertos (`dados.mg.gov.br`, API CKAN) | 200; o robots.txt fecha `/api/` e pede 10 s | Ligada (`emendas_mg`), com a espera |
| Governo federal | PNCP (`pncp.gov.br/api/consulta`) | 200 | Pronta para ligar; ver o backlog |
| Mercosul (fora da LAI) | Site e feed | Desafio de JavaScript (Cloudflare) | Fora; segue pela MercoPress |
