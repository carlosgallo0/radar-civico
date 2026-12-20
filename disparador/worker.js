// O agendador do GitHub não dispara (ADR 0014). O Cloudflare acorda este código e ele manda rodar.

const REPOSITORIO = 'carlosgallo0/radar-civico';
const TENTATIVAS = 3;

// Horário, escrito exatamente como no wrangler.toml → rotina do GitHub.
export const ROTINAS = {
  '30 9,15 * * MON-FRI': 'coleta.yml',
  '0 14,21 * * MON-FRI': 'coleta.yml',
  '0 10,18 * * SAT,SUN': 'coleta.yml',
  '40 10 * * *': 'diario.yml',
  '30 6 * * SUN': 'backup.yml',
};

const esperar = (ms) => new Promise((pronto) => setTimeout(pronto, ms));

export async function disparar(rotina, chave, pausa = 5000) {
  if (!chave) throw new Error('Falta o segredo GITHUB_TOKEN.');
  for (let vez = 1; ; vez++) {
    let erro;
    try {
      const resposta = await fetch(
        `https://api.github.com/repos/${REPOSITORIO}/actions/workflows/${rotina}/dispatches`,
        {
          method: 'POST',
          headers: {
            Authorization: `Bearer ${chave}`,
            Accept: 'application/vnd.github+json',
            'X-GitHub-Api-Version': '2022-11-28',
            'User-Agent': 'radar-civico-disparador',
          },
          body: JSON.stringify({ ref: 'main' }),
        },
      );
      if (resposta.ok) return;
      erro = new Error(`${rotina}: o GitHub respondeu ${resposta.status}.`);
      // Chave vencida ou sem permissão: insistir não adianta.
      if (resposta.status < 500 && resposta.status !== 429) vez = TENTATIVAS;
    } catch (falha) {
      erro = new Error(`${rotina}: sem resposta do GitHub (${falha.message}).`);
    }
    if (vez >= TENTATIVAS) throw erro; // aparece como falha no painel do Cloudflare
    await esperar(pausa);
  }
}

export default {
  async scheduled(evento, env) {
    const rotina = ROTINAS[evento.cron];
    if (!rotina) throw new Error(`Horário sem rotina: ${evento.cron}`);
    await disparar(rotina, env.GITHUB_TOKEN);
    console.log(`Disparado: ${rotina}`);
  },
};
