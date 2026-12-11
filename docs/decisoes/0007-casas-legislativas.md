# 0007 — De onde vêm os projetos e as leis

**Data:** 10/12/2026

| Lugar | Projetos | Leis e decretos |
|---|---|---|
| BH | nada, por enquanto | busca de legislação do site da Câmara de BH |
| Minas | API da Assembleia | API da Assembleia |
| Brasil | API da Câmara dos Deputados e páginas do Senado | busca de legislação do site da Câmara dos Deputados |

**Projetos de BH.** A busca de proposições responde "Pesquisa de fonte não autorizada" a quem não manda um código que a página gera, e os termos de uso proíbem violar a proteção do portal. Copiar o código seria contornar a trava: não fazemos. A saída é pedir autorização à Câmara, ou ler os arquivos da pauta do plenário, que são públicos. O site avisa e leva à busca deles.

**Senado.** A API (`legis.senado.leg.br`) responde 403 até no robots.txt, que o nosso cliente lê como proibição. As páginas de `www25.senado.leg.br` permitem robôs, com 10 s entre acessos, e mostram o que chegou ao Senado em 7 dias. Perdemos a situação de cada projeto.

**Planalto.** Derruba a conexão. As leis federais vêm da Câmara.

**Formulários.** A busca de BH só aceita POST. `ClienteEducado.consultar` faz isso com as mesmas regras de `obter`, só para consultar: nunca para entrar, votar ou gravar.

**Tempo.** As três fontes somam uns 14 minutos. Câmara e Senado rodam uma vez por dia; BH, a cada dois. O limite da coleta passou de 15 para 30 minutos.

**Temas.** A API da Câmara e a da Assembleia dão o tema. Nos outros, ele sai das palavras do texto (`classificar.temas_da_lei`), com os nomes que a Câmara usa.

**Situação.** Só a Assembleia informa a situação atual. Nos projetos federais, o site diz só quando o projeto chegou à casa.
