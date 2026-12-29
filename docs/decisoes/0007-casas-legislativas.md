# 0007 — De onde vêm os projetos e as leis

**Data:** 10/12/2026

| Lugar | Projetos | Leis e decretos |
|---|---|---|
| BH | resultado das reuniões do plenário (desde 15/12/2026) | busca de legislação do site da Câmara de BH |
| Minas | API da Assembleia | API da Assembleia |
| Brasil | API da Câmara dos Deputados e API do Senado (desde 15/12/2026) | busca de legislação do site da Câmara dos Deputados |

**Projetos de BH.** A busca de proposições responde "Pesquisa de fonte não autorizada" a quem não manda um código que a página gera, e os termos de uso proíbem violar a proteção do portal. Copiar o código seria contornar a trava: não fazemos. A saída é pedir autorização à Câmara, ou ler os arquivos da pauta do plenário, que são públicos. O site avisa e leva à busca deles.

**Atualização de 15/12/2026.** Com a [ADR 0015](0015-fontes-publicas-seguem-a-lai.md), testamos de novo a busca de proposições enviando o formulário como a página envia, com o campo escondido que ela entrega: a resposta continua "Pesquisa de fonte não autorizada". É recusa de fato, e não insistimos. Os projetos de BH vêm agora do resultado de cada reunião do plenário (`cmbh_plenario`), publicado pela busca de reuniões, que responde.

**Atualização de 26/12/2026: comissões e vereadores de BH.** A página "Projetos e +" de cada vereador usa a mesma busca de proposições que recusa robôs, com o mesmo código gerado pela página: fica de fora. O que é aberto:

- a lista dos vereadores e a de blocos e bancadas (`cmbh_vereadores`, 2 acessos a cada 3 dias): nome parlamentar, partido, foto oficial, bloco e lideranças. Telefone e e-mail do gabinete ficam no site da Câmara;
- a página de cada comissão, com membros, cargos, assuntos e reuniões, e o resultado (ou a pauta) em .docx de cada reunião (`cmbh_comissoes`, uma vez por dia, até 5 reuniões por rodada). A pauta traz cada projeto e requerimento com ementa ou finalidade, autoria, relator e o que aconteceu.

Quase todo projeto passa pela Comissão de Legislação e Justiça, e os requerimentos de comissão (pedidos de informação, audiências públicas) passam pela comissão do tema. Por isso "o que cada vereador assina" sai dessas pautas e do resultado do plenário, cruzados pelo nome parlamentar sem acento (as páginas escrevem o endereço do vereador de vários jeitos, às vezes errado). É uma amostra que cresce a cada dia, não a lista completa, e o site diz isso. Com a lista dos vereadores, as leis de BH passam a mostrar o partido de quem as assina.

**Carga de 29/12/2026.** As pautas antigas das comissões permanentes entram por uma carga à mão (workflow "Carga das comissões"), pela mesma busca de reuniões aberta do plenário, filtrada pelo código de cada comissão. Respeita os 10 s, para no prazo e continua de onde parou. A conta de cada vereador passa a cobrir 12 meses de pautas.

**Senado.** *Revisto em 15/12/2026 pela [ADR 0015](0015-fontes-publicas-seguem-a-lai.md): a API responde ao robô e passou a ser a fonte, com a situação atual e os projetos votados na semana. O texto abaixo é o histórico.* A API (`legis.senado.leg.br`) responde 403 até no robots.txt, que o nosso cliente lê como proibição. As páginas de `www25.senado.leg.br` permitem robôs, com 10 s entre acessos, e mostram o que chegou ao Senado em 7 dias. Perdemos a situação de cada projeto.

**Planalto.** Derruba a conexão. As leis federais vêm da Câmara.

**Formulários.** A busca de BH só aceita POST. `ClienteEducado.consultar` faz isso com as mesmas regras de `obter`, só para consultar: nunca para entrar, votar ou gravar.

**Tempo.** A coleta corta quem passa de 6 minutos. Por isso cada casa lê só os textos mais novos, e o banco acumula os antigos. Câmara dos Deputados leva uns 4 minutos e Senado, 2, uma vez por dia; BH, uns 5, a cada dois dias. Somam perto de 250 minutos do GitHub por mês.

**Temas.** A API da Câmara e a da Assembleia dão o tema. Nos outros, ele sai das palavras do texto (`classificar.temas_da_lei`), com os nomes que a Câmara usa.

**Situação.** A Assembleia e, desde 15/12/2026, o Senado informam a situação atual; a Câmara de BH, o resultado de cada votação no plenário. Nos projetos federais, o site diz só quando o projeto chegou à casa.
