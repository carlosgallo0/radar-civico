// Do que BH mais reclama (components/quadros/Reclamacoes.astro): a regional escolhida muda as
// barras e a frase, e acende o risco com a média das regionais.
import { mediaDasRegionais, NOMES, parte, resumoDaRegional } from '../../lib/contaDeReclamacoes';
import { pegar, todos } from '../dom';

interface Dados {
  total: number;
  temas: Record<string, number>;
  regionais: Record<string, { total: number; temas: Record<string, number | null> }>;
}
const br = (v: number, casas = 0) =>
  v.toLocaleString('pt-BR', { minimumFractionDigits: casas, maximumFractionDigits: casas });
const nome = (t: string) => (NOMES[t] ?? t).replace(/^(?!UPA)./, (l) => l.toLowerCase());

for (const area of todos('[data-reclama]')) {
  const d = JSON.parse(area.dataset.reclama!) as Dados;
  const lista = pegar<HTMLSelectElement>('[data-reclama-regional]', area);
  const resposta = pegar('[data-reclama-resposta]', area);
  const legenda = pegar('[data-reclama-legenda]', area);
  const daCidade = [...resposta.childNodes];
  const media = mediaDasRegionais(d.regionais);

  lista.addEventListener('change', () => {
    const r = lista.value;
    const { total, temas } = r ? d.regionais[r] : d;
    legenda.hidden = !r;
    for (const linha of area.querySelectorAll<HTMLElement>('[data-tema]')) {
      const t = linha.dataset.tema!;
      // Tema que não aparece na regional é zero; `null` é pouco demais para publicar.
      const v = parte(t in temas ? temas[t] : 0, total);
      pegar('.reclama-barra', linha).style.setProperty('--v', String(v ?? 0));
      pegar('.reclama-valor', linha).textContent = v == null ? 'poucas' : `${br(v, v < 10 ? 1 : 0)}%`;
      const risco = pegar('.reclama-media', linha);
      risco.hidden = !r;
      risco.style.setProperty('--v', String(media[t] ?? 0));
    }
    if (!r) {
      resposta.replaceChildren(...daCidade);
      return;
    }
    const resumo = resumoDaRegional(d.regionais, r);
    const numero = document.createElement('b');
    numero.textContent = br(total);
    const partes = [` reclamações dizem ser da regional ${r}. De cada 100, ${resumo.parte} são sobre ${nome(resumo.tema)}, o assunto mais comum.`];
    if (resumo.acima.length) {
      partes.push(` Pesa mais ali do que nas outras: ${resumo.acima.map(nome).join(', e também ')}.`);
    }
    resposta.replaceChildren(numero, partes.join(''));
  });
}
