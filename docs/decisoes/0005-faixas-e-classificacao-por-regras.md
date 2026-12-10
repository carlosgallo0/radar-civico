# 0005 — Três faixas no site e classificação por regras

**Data:** 10/12/2026

**Decisão.** O site vira uma matriz: três faixas verticais (os eixos) que abrem e recolhem, e um menu de instâncias que vale para todas. O eixo tem cor; a instância, nunca. O endereço guarda a posição (`#cultura-bh`).

**Quem decide o eixo.** Por enquanto, `pipeline/classificar.py`: primeiro a seção do jornal, que acerta mais, depois palavras do título. Crimes, acidentes e previsão do tempo (28 de 45 notícias de BH no segundo eixo) e vida de famosos ficam recolhidos num botão, em vez de apagados. Isso se aplica só na exportação: nada é gravado no banco, então a IA pode substituir as regras sem migração.

**Leis.** Cada texto da Assembleia cai em um de três tipos: muda regra, homenagem ou rotina. O site abre no primeiro.

**Notícias antigas.** A página nasce com uma semana de notícias; o resto vai para `noticias.json`, buscado só por quem pede o mês ou o ano.
