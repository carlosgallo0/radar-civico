# Mapa das referências de BH: prédios históricos e seus arquitetos

Ideia de 15/12/2026, do dono. Épico **Ocupar a cidade**. Nada construído, nenhuma base testada ainda.

## A ideia

Um grande catálogo dos edifícios de referência de Belo Horizonte, num mapa: qual é o prédio, o endereço, o ano de construção e quem projetou. Quem passa na rua descobre o que está à vista.

## Como começar

1. **A base do ITBI como ponto de partida.** É a base aberta da Prefeitura com as compras e vendas de imóveis (imposto de transmissão). Traz endereço e, ao que parece, ano de construção e padrão do imóvel, mas não traz arquiteto: serve de lista de endereços e datas, e o arquiteto vem dos catálogos e contatos abaixo. A conferir no portal de dados abertos antes de usar. Só endereços e características do imóvel; nada de quem comprou ou vendeu (LGPD).
   - **Aproveitar o Radar Imobiliário**, o outro projeto do dono, que já baixa a base do ITBI da Prefeitura e faz várias operações sobre ela. Antes de escrever código aqui: ler o código de lá (download, limpeza, geocodificação, se houver) e as anotações e conclusões das sessões do Claude naquele projeto (o que já foi feito, o que deu certo, o que dá para fazer). Daí sai como reaproveitar a coleta e como cruzar o ITBI com o mapa: por exemplo, idade dos prédios por região, onde se concentram os edifícios antigos e o que acontece com o preço perto de bens tombados.
2. **Cruzar com catálogos que já existem**, como a lista de bens tombados e protegidos do patrimônio municipal e o conjunto da Pampulha.
3. **Contato com quem sabe**, a cargo do dono: Prefeitura (patrimônio) e Escola de Arquitetura da UFMG, para ir mapeando endereços e autores.
4. **Contribuição de pessoas**: alguém aponta uma obra que conhece; entra depois de conferida.

## Cuidados

- Arquitetos e obras são informação pública e profissional: cabe (LGPD). Moradores e donos de imóveis comuns, não.
- Fotos só com autorização ou licença aberta, com crédito ([ADR 0006](../decisoes/0006-fotos-dos-itens.md)).
- Bases da Prefeitura seguem a LAI ([ADR 0015](../decisoes/0015-fontes-publicas-seguem-a-lai.md)); o BHMap, já usado nas [ideias da água](hidrografia.md), pode ter camada de patrimônio.
