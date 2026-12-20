# 0006 — Foto em cada item

**Data:** 10/12/2026

**Decisão.** Cada notícia, evento, filme e lei mostra uma foto pequena, levemente torta e parada, na cor do eixo. O banco guarda só o endereço e o crédito da foto, dentro de `raw_item.payload`, sem migração. Na montagem do site, `pipeline/fotos.py` baixa a foto, reduz, tira a cor e publica a miniatura, que sai do ar junto com o item.

**Que fotos são próprias.** Só as de quem autoriza:

- **Agência Minas:** uso sem fins lucrativos, com crédito.
- **Agência Brasil:** [uso jornalístico, com crédito](https://agenciabrasil.ebc.com.br/sobre). Só as assinadas pela agência; as de parceiras, como a Reuters, ficam de fora.
- **Eventos e filmes:** a imagem de divulgação da página. Não há licença explícita: é um uso pequeno, com link, e sai se alguém pedir. Decisão do dono do projeto. Ficam de fora os cartazes da Cineart, porque os [termos de uso](https://cineart.com.br/termos) proíbem reproduzir o conteúdo do site, e os do Belas Artes, porque o servidor das imagens nega acesso ao robots.txt.

- **Cartazes que faltam:** do [TMDB](https://www.themoviedb.org/api-terms-of-use), pela API oficial, gratuita para uso não comercial. Os termos pedem o logo e o aviso (estão nos créditos do rodapé), nada guardado por mais de 6 meses e nenhuma obra derivada. Por isso o cartaz é guardado inteiro e em cores; o corte e a cor vêm do CSS. Também proíbem o uso com inteligência artificial: **nada do TMDB pode entrar na classificação nem na síntese semanal.** Sem o secret `TMDB_TOKEN`, ou na dúvida sobre qual é o filme, vai uma foto geral. Quando a fonte informa o título original, como o Cine Santa Tereza, a busca começa por ele; uma parte do título brasileiro só vale com o mesmo nome, o mesmo ano e um único filme achado. Decisão do dono do projeto em 11/12/2026. A nota do IMDb vem do [arquivo oficial](https://developer.imdb.com/non-commercial-datasets/), liberado para uso pessoal e não comercial, como este site (decisão de 12/12/2026).

Jornais ficam de fora, e a Câmara de BH também: ela [libera as fotos do Flickr](https://www.cmbh.mg.gov.br/printpdf/8718), mas não diz nada das do portal. Esses, e tudo o que falhar, usam as fotos gerais da Wikimedia Commons (`site/src/lib/fotos.json`). Crimes, acidentes e famosos não têm foto.

**Por que não mostrar a foto direto do site de origem.** Pesaria na banda da fonte, entregaria a ela o endereço de quem visita o Radar e quebraria a cada mudança de lá.

**Custo.** A primeira montagem baixa umas 250 fotos, com pausa entre elas e no máximo 5 minutos por vez, para poupar os minutos do GitHub; o que faltar fica para a seguinte. Depois, só as novas: as outras vêm do cache do GitHub.
