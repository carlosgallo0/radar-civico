# 0014 — Disparo automático pelo Cloudflare

**Data:** 11/12/2026

**Problema.** O agendador do GitHub nunca disparou neste repositório: os seis primeiros horários da coleta passaram em branco, com tudo configurado certo. No Radar Imobiliário, da mesma conta, ele cumpriu 54 de 118 horários em um mês, com atraso típico de 2 horas. Há relatos iguais de outros repositórios privados, sem solução.

**Decisão.** Um Worker do Cloudflare (`disparador/`), sem endereço público, chama as rotinas Coleta, Diário e Backup nos horários certos. Cabe no plano gratuito.

**Por que não o Supabase.** O projeto é compartilhado, e seria preciso instalar extensões no banco.

**A chave.** É do GitHub, do tipo *fine-grained*: só este repositório, só *Actions: write*. Fica guardada como segredo do Worker, e quem a cria é o dono do projeto. Quando vencer, o disparo para: é preciso criar outra.

**Os horários do GitHub continuam ligados, de reserva.** A repetição não pesa: a coleta pula o que leu há menos de 5 horas.

**Situação em 14/12/2026.** Publicado: desde a noite de 11/12, o Worker dispara a Coleta nos quatro horários, sem falhar um. O cron do GitHub dispara de vez em quando, fora de hora.

**Mudança em 20/12/2026.** O Worker passa aos horários que o dono escolheu: dias úteis às 6h30, 11h, 12h30 e 18h; fim de semana às 7h e 15h. O cron do GitHub da Coleta foi desligado. Ele tinha voltado a disparar e, somado ao Worker, dava umas 7 coletas por dia. O mesmo vale para o Diário, que no mesmo dia deixou de testar as fontes (o teste sempre estourava os 10 minutos) e só faz o commit de status. O Backup continua com os dois.
