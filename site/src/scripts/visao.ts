// A visão por épicos: o mapa (matriz épico × eixo) e o rio dos três fluxos. Desenha com o que o
// filtro da página já contou (porEpico), a cada mudança de filtro.
import { pegar, todos } from './dom';
import { aoFiltrar, epicoEscolhido, escolherEpico, porEpico, recomecar, subtemaEscolhido } from './filtros';
import { verEixo, verEpico } from './navegacao';

const visao = pegar('#visao-epicos');
const mapa = pegar('[data-mapa]', visao);
const rio = pegar('[data-rio]', visao);
const PASSO = 8;
const limites: Record<string, number> = { problemas: PASSO, politica: PASSO };

const nomeDoEixo: Record<string, string> = { politica: 'Política', economia: 'Economia', cultura: 'Cultura' };

const tem = (lista: string | undefined, id: string) => (lista ?? '').split('|').includes(id);

function desenharMapa() {
  const contas = Object.values(porEpico).flatMap((e) => Object.values(e.porEixo));
  const maior = Math.max(1, ...contas);
  for (const [epico, { porEixo }] of Object.entries(porEpico)) {
    let total = 0;
    for (const [eixo, n] of Object.entries(porEixo)) {
      total += n;
      const numero = pegar(`[data-matriz="${epico}|${eixo}"]`, mapa);
      numero.textContent = String(n);
      // A área da bolha cresce com o número: o raio, com a raiz.
      const bolha = numero.previousElementSibling as HTMLElement;
      bolha.style.setProperty('--tamanho', String(n === 0 ? 0 : 0.18 + 0.82 * Math.sqrt(n / maior)));
      numero.closest('button')!.disabled = n === 0;
    }
    pegar(`[data-matriz-total="${epico}"]`, mapa).textContent = String(total);
  }
}

/** Uma linha curta para o rio: título, de onde vem e quando, como na faixa de origem. */
function itemDoRio(origem: HTMLElement) {
  const li = document.createElement('li');
  li.dataset.eixo = origem.dataset.eixo ?? 'politica';
  const link = origem.querySelector<HTMLAnchorElement>('a[href]')!;
  const a = document.createElement('a');
  a.href = link.href;
  a.target = '_blank';
  a.rel = 'noopener';
  a.textContent = link.textContent;
  const sobre = document.createElement('small');
  const lei = origem.dataset.item === 'lei';
  // Nos problemas, que vêm das três faixas, a faixa de origem vem na frente.
  const fonte = lei ? origem.querySelector('.selo')?.textContent : origem.querySelector('small b')?.textContent;
  const quando = origem.querySelector('time')?.textContent;
  sobre.textContent = [lei ? '' : nomeDoEixo[li.dataset.eixo], fonte, quando].filter(Boolean).join(' · ');
  li.append(a, sobre);
  return li;
}

function desenharLista(fluxo: string, itens: HTMLElement[]) {
  const lista = pegar(`[data-rio-lista="${fluxo}"]`, rio);
  const mostrados = itens.slice(0, limites[fluxo]);
  lista.replaceChildren(...mostrados.map(itemDoRio));
  pegar(`[data-rio-mais="${fluxo}"]`, rio).hidden = itens.length <= mostrados.length;
  pegar(`[data-rio-vazio="${fluxo}"]`, rio).hidden = itens.length > 0;
  pegar(`[data-rio-conta="${fluxo}"]`, rio).textContent = String(itens.length);
}

function desenharRio(epico: string) {
  const subtema = subtemaEscolhido();
  const doSubtema = (el: HTMLElement) => !subtema || tem(el.dataset.subtemas, subtema);
  const maisNovo = (a: HTMLElement, b: HTMLElement) => Number(b.dataset.ms ?? 0) - Number(a.dataset.ms ?? 0);
  const problemas = porEpico[epico].noticias.filter(doSubtema).sort(maisNovo);
  const politica = porEpico[epico].leis.filter(doSubtema);
  desenharLista('problemas', problemas);
  desenharLista('politica', politica);

  const casos = todos('[data-rio-caso]', rio);
  const doEpico = casos.filter((c) => c.dataset.epico === epico);
  const doSub = doEpico.filter((c) => !subtema || c.dataset.subtema === subtema);
  const solucoes = doSub.length > 0 ? doSub : doEpico;
  for (const c of casos) c.hidden = !solucoes.includes(c);
  pegar('[data-rio-conta="solucoes"]', rio).textContent = String(solucoes.length);
  pegar('[data-rio-vazio="solucoes"]', rio).hidden = solucoes.length > 0;

  for (const topo of todos('[data-rio-de]', rio)) topo.hidden = topo.dataset.rioDe !== epico;
  pegar('[data-rio-nome]', rio).textContent = pegar(`[data-rio-de="${epico}"]`, rio).dataset.nome!;

  // A grossura de cada corrente acompanha o quanto ela leva.
  const quanto = { problemas: problemas.length, solucoes: solucoes.length, politica: politica.length };
  const nomes = { problemas: 'notícias', solucoes: 'casos', politica: 'leis e projetos' };
  const maior = Math.max(1, ...Object.values(quanto));
  for (const [fluxo, n] of Object.entries(quanto) as [keyof typeof quanto, number][]) {
    const corrente = pegar(`[data-rio-traco="${fluxo}"]`, rio).parentElement!;
    corrente.style.setProperty('--largura', `${4 + 22 * Math.sqrt(n / maior)}px`);
    const rotulo = pegar(`[data-rio-rotulo="${fluxo}"]`, rio);
    rotulo.textContent = `${rotulo.textContent!.split(' · ')[0]} · ${n} ${nomes[fluxo]}`;
  }
}

function desenhar() {
  if (visao.hidden || Object.keys(porEpico).length === 0) return;
  const epico = epicoEscolhido();
  mapa.hidden = !!epico;
  rio.hidden = !epico;
  if (epico) desenharRio(epico);
  else desenharMapa();
}

aoFiltrar.push(desenhar);
// A navegação já filtrou a página antes deste módulo chegar: desenha agora (#epicos-bh-ia_trabalho).
desenhar();
document.addEventListener('visao', desenhar);
document.addEventListener('epico', () => {
  limites.problemas = limites.politica = PASSO;
});

for (const botao of todos('[data-ver-epico]', mapa)) {
  botao.addEventListener('click', () => verEpico(botao.dataset.verEpico!));
}
for (const botao of todos('[data-celula]', mapa)) {
  botao.addEventListener('click', () => {
    const [epico, eixo] = botao.dataset.celula!.split('|');
    escolherEpico(epico);
    verEixo(eixo);
  });
}
for (const botao of todos('[data-rio-mais]', rio)) {
  botao.addEventListener('click', () => {
    limites[botao.dataset.rioMais!] += PASSO;
    desenhar();
  });
}
pegar('[data-voltar-mapa]', rio).addEventListener('click', () => {
  escolherEpico('');
  recomecar({ animar: false });
});
