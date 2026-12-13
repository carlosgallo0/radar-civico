// As gavetas da Política: lembram quais a pessoa deixou abertas, e as notícias se ajeitam aos filtros.
// Sem filtro, os assuntos da semana; com filtro, a lista inteira, que é a que os filtros mexem.
import { pegar, todos } from './dom';
import { aoFiltrar, assuntoEscolhido, escolherAssunto } from './filtros';

const raiz = document.querySelector<HTMLElement>('[data-gavetas]');

if (raiz) {
  const CHAVE = 'gavetas';
  const gavetas = todos<HTMLDetailsElement>('[data-gaveta]', raiz);
  const noticias = gavetas.find((g) => g.dataset.gaveta === 'noticias')!;
  const todas = pegar<HTMLDetailsElement>('[data-todas]', raiz);
  const busca = pegar<HTMLInputElement>('#busca');
  const fonte = pegar<HTMLSelectElement>('#fonte');
  const periodo = pegar<HTMLSelectElement>('#periodo');
  const soPortugues = pegar<HTMLInputElement>('#so-portugues');

  // O que a pessoa abriu ou fechou da última vez vale mais que o padrão.
  const lembradas: Record<string, boolean> = JSON.parse(localStorage.getItem(CHAVE) ?? '{}');
  for (const g of gavetas) {
    const id = g.dataset.gaveta!;
    if (id in lembradas) g.open = lembradas[id];
    g.addEventListener('toggle', () => {
      lembradas[id] = g.open;
      localStorage.setItem(CHAVE, JSON.stringify(lembradas));
    });
  }

  /** A lista inteira foi aberta por um filtro, e não pela pessoa: fecha quando o filtro sai. */
  let abertaPeloFiltro = false;
  /** O evento "toggle" chega depois: assim ele sabe que a mudança veio daqui. */
  let daqui = false;
  const abrirTodas = (abrir: boolean) => {
    daqui = true;
    todas.open = abrir;
    abertaPeloFiltro = abrir;
  };

  function ajustar() {
    const assuntos = raiz!.querySelector<HTMLElement>('.assuntos:not([hidden])');
    const semAssuntos = !assuntos || assuntos.dataset.assuntos === '0';
    const filtrando =
      !!busca.value ||
      !!fonte.value ||
      soPortugues.checked ||
      periodo.value !== '168' ||
      !!assuntoEscolhido();
    noticias.toggleAttribute('data-filtrando', filtrando);
    if ((filtrando || semAssuntos) && !todas.open) abrirTodas(true);
    else if (!filtrando && !semAssuntos && abertaPeloFiltro) abrirTodas(false);
  }
  todas.addEventListener('toggle', () => {
    // Quem abre ou fecha com a mão decide dali em diante.
    if (!daqui) abertaPeloFiltro = false;
    daqui = false;
  });
  aoFiltrar.push(ajustar);

  // "Ver as 11 notícias": o mesmo filtro do Em alta, e a lista inteira logo abaixo.
  for (const botao of todos('[data-ver-assunto]', raiz)) {
    botao.addEventListener('click', () => {
      escolherAssunto({
        termo: botao.dataset.verAssunto!,
        onde: botao.closest<HTMLElement>('[data-onde]')!.dataset.onde!,
        noticias: new Set(botao.dataset.noticias!.split(' ')),
      });
      noticias.open = true;
      todas.scrollIntoView({ behavior: 'smooth' });
    });
  }
}
