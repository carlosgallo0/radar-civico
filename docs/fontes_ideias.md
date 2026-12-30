# Ideias de fontes

Testadas em 11/12/2026, com o leitor do projeto e respeitando o robots.txt. **O dono escolhe; o que for escolhido vai para `fontes_iniciais.yaml`.** "Pronta" quer dizer que o RSS respondeu: conectar é só cadastrar. O teste foi feito no computador; a nuvem pode ser recusada, como aconteceu com o Substack.

## Imprensa internacional (20/12/2026)

Nove veículos, com robots.txt e termos lidos em 20/12/2026. Só o New York Times foi ligado ([ADR 0017](decisoes/0017-new-york-times.md)).

| Fonte | Caminho | O que os termos permitem | Situação |
|---|---|---|---|
| The New York Times | RSS oficial | [Permitem](https://static01.nyt.com/services/xml/rss/termsconditions.html) títulos e links em site não comercial, com crédito, sem arquivo e sem IA. De 12 a 21 por dia no Mundo | **Ligada** (`nytimes`) |
| The Guardian | [API](https://www.theguardian.com/open-platform/terms-and-conditions), com chave gratuita | Publicar, com o logo deles e apagando tudo em 24 horas. O RSS não serve: os termos do site vetam robôs | Próxima candidata; o dono cria a chave |
| BBC em inglês | RSS oficial | [Permitem](https://www.bbc.co.uk/usingthebbc/terms-of-use/) pôr o feed num site pessoal, com crédito e sem mudá-lo. Vetam tirar dados dele, e o robots.txt proíbe extração sistemática | De fora: escolher notícias pode contar como mudar o feed |
| Reuters | Nenhum | O robots.txt fecha para quem não está na lista e exige autorização por escrito | De fora |
| Associated Press | API, só falando com eles | O robots.txt fecha o RSS; o sitemap e os termos respondem 403 | De fora |
| Al Jazeera | RSS aberto | [Proíbem](https://www.aljazeera.com/terms-and-conditions/) robôs e mineração | De fora |
| Financial Times | RSS aberto | [Proíbem](https://help.ft.com/article/copyright) robôs e mostrar o conteúdo em outro site, feeds incluídos | De fora |
| The Economist | RSS aberto | [Proíbem](https://www.economistgroup.com/terms-of-use) coleta automática, salvo buscador público | De fora |
| Harvard Business Review | Nenhum achado | [Proíbem](https://hbr.org/terms-of-use) robôs para qualquer fim | De fora |

## Rios urbanos e o Arrudas (14/12/2026)

Levantamento feito a partir da audiência do Parque Linear Arrudas na Câmara. O caso e todos os atores estão em [O Arrudas e os rios urbanos de BH](ideias/rio-arruda.md). Cada feed foi lido uma vez com o `ClienteEducado`.

| Fonte | Feed | O que traz | Observação |
|---|---|---|---|
| Projeto Manuelzão (UFMG) | `https://manuelzao.ufmg.br/feed/` | Rio das Velhas, rios urbanos, Comam, Serra do Curral. 10 itens de 30/09 a 07/12 | **Ligada em 15/12/2026** (`manuelzao`). Robots aberto (ao contrário do da UFMG); sem termos publicados. Projeto de extensão com posição forte na defesa dos rios |
| CBH Rio das Velhas | `https://cbhvelhas.org.br/feed/` | Comitê de bacia: plenárias, enquadramento, subcomitês (há um do Arrudas). 6 itens de 04 a 14/12 | **Ligada em 15/12/2026** (`cbh_velhas`). O robots só barra o Scrapy. O servidor recusa clientes genéricos (403), mas aceita o nosso. Sem linha fina: o feed põe nela o começo do texto |
| Agência Peixe Vivo | `https://agenciapeixevivo.org.br/feed/` | Agência dos comitês: seleções, cobrança pelo uso da água | Fraca para o tema |
| Instituto Guaicuy | `https://guaicuy.org.br/feed/` | Quase só a reparação de Brumadinho | Fraca para o tema; serve a Minas |

**De fora:** UFMG (robots fecha), IAB-MG (certificado HTTPS vencido), Copasa (site só em JavaScript, sem RSS), Igam e Semad (sem RSS; o Estado chega pela Agência Minas), Change.org (termos proíbem acesso automatizado fora do robots; o abaixo-assinado entra só como link).

**Só no Instagram, ou sem site achado:** Aliança BH Verde, Coletivo Árvore Legal, Verdejar BH, Bora Plantar, Instituto Levante Verde, Pasme! Águas do Arrudas, Movimento Deixem o Onça Beber Água Limpa e BH em Ciclo (o domínio não responde mais). Pergunta ao dono em [ideias em aberto](ideias-em-aberto.md).

## Para os épicos (12/12/2026)

Levantamento para os subtemas com pouca notícia na [cobertura](epicos/cobertura.md): Saneamento, Moradia, Convivência, Vida longa e o épico Redes humanas. Cada feed foi lido uma vez com o leitor do projeto, e os títulos passaram pela marcação de épicos. A coluna "Cai em épico" diz quantos dos últimos itens ganharam épico pelo título.

**Já ligadas** (são feeds novos de fontes que o dono já escolheu):

| Fonte | Feeds | Cai em épico | Para quê |
|---|---|---|---|
| Agência Brasil | Saúde, Educação, Meio ambiente | 6, 7 e 6 de 10 | Vida longa, Aprendizado e atenção, Clima |
| Prefeitura de BH (`pbh_temas`) | Saúde, Educação, Meio ambiente, Defesa Civil, Habitação, Limpeza urbana, Políticas sociais, Transporte e trânsito, Emprego e renda | 6 a 9 de 10 | Todos os épicos, em BH: Moradia (habitação), Saneamento (limpeza urbana), Clima (Defesa Civil) |

**Recomendadas** (o dono escolhe):

| Fonte | Cai em épico | Para quê | Observação |
|---|---|---|---|
| Instituto Trata Brasil | 10 de 10 | Saneamento | **Ligada em 13/12/2026**, junto da ABES. Mantido por empresas do setor: defende o investimento privado |
| ABES | 9 de 10 | Saneamento | **Ligada em 13/12/2026**. Associação técnica de engenharia sanitária; sem termos de uso publicados |
| Portal do Envelhecimento | 3 de 5 | Vida longa | Publica pouco; termos por ler |
| Todos pela Educação | 10 de 10 | Aprendizado e atenção | Organização da sociedade civil com apoio empresarial. Termos por ler |
| Porvir | 7 de 15 | Aprendizado e atenção | Inovação em educação. Termos por ler |
| Habitat para a Humanidade Brasil | 6 de 10 | Moradia | ONG de moradia; publica pouco |
| Observatório das Metrópoles | 4 de 10 | Moradia, Direito à cidade | Rede de pesquisa (INCT); bom para Referências |
| Fiocruz (Agência) | 3 de 10 | Vida longa | Muita ciência sem épico |

**Fracas pela marcação** (vocabulário de Amazônia e biodiversidade, não de cidade): ClimaInfo (2 de 12), ((o))eco (1 de 12), Projeto Colabora (1 de 10), GIFE (3 de 10), Lunetas (3 de 10). Servem melhor ao capítulo de Referências que à lista de notícias.

**De fora:** Observatório do Clima (`robots.txt` fecha o feed); Instituto Pólis (recusa o robô, 403); MEC, Inep, ANA e Ministério das Cidades (sem RSS no gov.br); Cemaden (RSS parado em fevereiro de 2025); Mobilize Brasil (feed vazio); Movimento Nossa BH (último texto em agosto de 2026).

**Dados que pedem um conector:**

| Fonte | O que dá para mostrar | Esforço |
|---|---|---|
| INMET, avisos meteorológicos | Alerta de chuva, calor e vento valendo para BH, com grau de perigo. O RSS é nacional (77 avisos hoje): filtrar pela área | Baixo |
| FJP, déficit habitacional | Déficit de BH e de Minas, por componente | Baixo, uma vez por ano |
| Censo 2022 (IBGE) | Idosos por bairro, favelas e comunidades urbanas | Médio, uma vez |
| Sinisa | Água, esgoto e perdas de BH e das capitais | **Ligado em 30/12/2026**, à mão, uma vez por ano (`python -m pipeline.sinisa`) |

**Convivência** quase não aparece em notícia, e não há fonte que mude isso. O caminho é outro: estudos no capítulo de Referências (solidão, redes de vizinhança) e, mais adiante, as associações de bairro (V2, com o radar do bairro).

## Prontas

| Fonte | O que traz | Eixo e instância | Observação |
|---|---|---|---|
| Banco Central (notas) | Copom, crédito | Economia, Brasil | Público |
| Defensoria Pública de MG | Direitos, mutirões | Política, Minas | Pública |
| ArchDaily Brasil | Arquitetura | Cultura, Mundo | Termos por ler |
| Projeto Colabora | Clima e desigualdade | Economia, Brasil | Termos por ler |
| ((o))eco | Meio ambiente | Economia, Brasil | Termos por ler |
| SouBH | Agenda e gastronomia | Cultura, BH | Medir os repetidos antes |
| Tribuna de Minas | Juiz de Fora e Zona da Mata | Todos, Minas | Termos por ler |
| Mises Brasil | Opinião liberal | Política e Economia, Brasil | Para equilibrar com os de baixo |
| Le Monde Diplomatique Brasil | Opinião de esquerda | Política e Economia, Brasil | Para equilibrar com os de cima |
| CartaCapital | Política nacional | Política, Brasil | Já cadastrada e desligada: o par dela, a Gazeta do Povo, ficou de fora |
| Meio | Resumo do dia | Política, Brasil | Termos por ler |
| Global Voices em português | O mundo por quem vive nele | Todos, Mundo | Termos por ler |

## Dados, que pedem um conector

| Fonte | O que dá para mostrar | Esforço |
|---|---|---|
| Dados abertos da Prefeitura | Alvarás, áreas de risco, arrecadação, ônibus | Médio: escolher os conjuntos |
| IBGE (mais tabelas) | PIB e população de BH, aluguel no IPCA | Baixo |
| Banco Central (mais séries) | Endividamento das famílias, prévia do PIB de Minas | Baixo |
| Novo Caged | Emprego por cidade e setor | Médio |
| TSE | Votos por zona de BH, dinheiro de campanha | Alto, uma vez |
| Querido Diário | Diários do entorno (Contagem consta da lista) | Médio: conferir se está em dia. O de BH parou em 25/03/2026 |
| PNCP | Licitações, compras e contratos da Prefeitura de BH, com fornecedor e valor | Baixo: API aberta, JSON, por CNPJ e data |

## De fora, e por quê

- **Termos proíbem robôs:** Gazeta do Povo, RFI, BBC (proíbe tirar dados do feed), Metrópoles, NeoFeed, Quatro Cinco Um (`robots.txt` aberto não basta). Poder360 pede contrato para usar textos.
- **`robots.txt` fecha:** CNN Brasil, InfoAmazonia, Itatiaia (o sitemap de notícias). Em órgão público, o robots.txt não fecha mais ([ADR 0015](decisoes/0015-fontes-publicas-seguem-a-lai.md)): a UFMG pode ser testada de novo.
- **Órgão público que recusa de fato** (403 ou conexão derrubada para qualquer visitante): STF, Planalto. Vão para o Placar da transparência.
- **Desafio de JavaScript:** Mercosul (Cloudflare).
- **Espera pedida longa demais:** Pesquisa Fapesp e Notícias de Mineração.
- **Sem feed que funcione:** Hoje em Dia, TJMG, Ministério Público de MG, Tribunal de Contas de MG, Fiemg (parou em 2025).
