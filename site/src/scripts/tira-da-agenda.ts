// A tira da Cultura: os filtros da Agenda numa linha só, presa embaixo da barra fixa, enquanto se rola
// a Agenda e as Casas. Aparece quando os filtros de verdade saem da tela e some no fim das Casas.
import { pegar, todos } from './dom';
import { aoFiltrar } from './filtros';
import { abrirGavetaDe } from './gavetas';

const tira = document.querySelector<HTMLElement>('#tira-da-agenda');
const trecho = tira?.parentElement;
const originais = document.querySelector<HTMLElement>('#agenda .tipos');
const casas = document.querySelector<HTMLElement>('[data-gaveta="cultura-onde"]');
const listas = document.querySelector<HTMLElement>('#agenda .agenda-grade');

if (tira && trecho && originais && casas && listas) {
  const linha = pegar('.tira-filtros', tira);
  const deIr = todos('[data-tira-ir]', tira);
  let naTela = false;
  let nasCasas = false;

  /** Numa tela estreita a linha rola de lado: ao aparecer, mostra o que está escolhido. */
  const mostrarOEscolhido = () => {
    const escolhido = todos('.casa-escolhida:not([hidden]), [aria-pressed="true"]', linha)
      .filter((b) => b.dataset.quando !== '' && b.dataset.categoriaBotao !== '')
      .at(-1);
    linha.scrollLeft = escolhido ? escolhido.offsetLeft - linha.offsetLeft - 60 : 0;
  };

  const ver = () => {
    // A tira tem altura zero e fica no começo do trecho: só depois de presa os filtros sobem até ela,
    // que entra quando já os cobre.
    const { top } = tira.getBoundingClientRect();
    const altura = tira.firstElementChild!.getBoundingClientRect().height;
    const agora =
      originais.offsetParent !== null &&
      originais.getBoundingClientRect().bottom <= top + altura &&
      trecho.getBoundingClientRect().bottom > top + altura * 1.5;
    if (agora !== naTela) {
      naTela = agora;
      tira.inert = !agora;
      tira.classList.toggle('na-tela', agora);
      if (agora) mostrarOEscolhido();
    }
    const casasAgora = casas.getBoundingClientRect().top <= top + altura * 3;
    if (casasAgora === nasCasas) return;
    nasCasas = casasAgora;
    for (const b of deIr) {
      if ((b.dataset.tiraIr === 'cultura-onde') === nasCasas) b.setAttribute('aria-current', 'true');
      else b.removeAttribute('aria-current');
    }
  };
  let marcado = 0;
  const verNoQuadro = () => {
    marcado ||= requestAnimationFrame(() => {
      marcado = 0;
      ver();
    });
  };
  addEventListener('scroll', verNoQuadro, { passive: true });
  addEventListener('resize', verNoQuadro);
  ver();

  for (const b of deIr) b.addEventListener('click', () => abrirGavetaDe(b.dataset.tiraIr!));

  // Filtrar pela tira muda a altura da Agenda. Nas Casas, a gaveta não sai do lugar; na Agenda, as
  // listas voltam ao começo, logo abaixo da tira.
  let filtrou: { nasCasas: boolean; top: number } | null = null;
  linha.addEventListener(
    'click',
    (e) => {
      if (!(e.target as HTMLElement).closest('button, input')) return;
      filtrou = { nasCasas, top: casas.getBoundingClientRect().top };
      // O clique que não muda nada (o botão já escolhido) não fica para a próxima vez.
      setTimeout(() => (filtrou = null), 400);
    },
    { capture: true },
  );
  aoFiltrar.push(() => {
    if (filtrou) {
      const { nasCasas: eraNasCasas, top } = filtrou;
      filtrou = null;
      if (eraNasCasas) scrollBy({ top: casas.getBoundingClientRect().top - top, behavior: 'instant' });
      else if (listas.getBoundingClientRect().top < tira.getBoundingClientRect().top) {
        listas.scrollIntoView({ behavior: 'instant' });
      }
    }
    verNoQuadro();
  });
}
