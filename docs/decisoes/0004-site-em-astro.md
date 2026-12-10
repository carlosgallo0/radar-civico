# 0004 — Site em Astro, com os dados lidos na montagem

**Data:** 10/12/2026

**Decisão.** O site é feito em [Astro](https://astro.build) com TypeScript. O GitHub Actions exporta os dados do banco para um arquivo (`pipeline/exportar.py`), monta as páginas prontas e as publica.

**Por que Astro.** O Radar é, antes de tudo, leitura: páginas prontas abrem rápido no celular e custam zero para hospedar. E não limita a criação: cada parte interativa pode usar React, Svelte, D3, GSAP, mapas ou WebGL, e só essa parte pesa na página. O Next.js seria a alternativa mais comum, mas cobra o peso do React em todas as páginas e só compensa quando quase tudo é aplicativo com login. Se um dia for o caso, os componentes React são reaproveitados.

**Por que sem acesso público ao banco.** O briefing previa o site lendo o Supabase com a chave anônima. Como os dados mudam a cada 3 horas, basta lê-los na montagem: o banco segue fechado e o site continua no ar mesmo se o Supabase cair. As notas pessoais (fase 3), que exigem login, vão reabrir esta questão.

**Detalhe.** O Astro está fixo na 7.3.8: as 7.4.12 a 7.4.14 não montam páginas com script. A 7.5.0 corrige, mas saiu hoje; atualizar depois de algumas semanas.
