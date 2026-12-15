// As gavetas das faixas: lembram quais a pessoa deixou abertas, e as notícias se ajeitam aos filtros.
// Sem filtro, os cartões do meio (assuntos ou épicos); com filtro, a lista inteira, que é a que
// os filtros mexem.
import { pegar, todos } from './dom';
import { aoFiltrar, assuntoEscolhido, escolherAssunto } from './filtros';

const CHAVE = 'gavetas';
const gavetas = todos<HTMLDetailsElement>('[data-gaveta]');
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

const epicoDoChapeu = () =>
  document.querySelector<HTMLElement>('[data-chapeu] button[aria-pressed="true"]')?.dataset.epicoBotao ?? '';

const filtrando = () =>
  !!busca.value ||
  !!fonte.value ||
  soPortugues.checked ||
  periodo.value !== '168' ||
  !!assuntoEscolhido() ||
  !!epicoDoChapeu();

/** Uma gaveta de notícias: os cartões do meio e a lista inteira, que abre sozinha com filtro. */
for (const todas of todos<HTMLDetailsElement>('[data-todas]')) {
  const gaveta = todas.closest<HTMLDetailsElement>('[data-gaveta]')!;
  /** A lista foi aberta por um filtro, e não pela pessoa: fecha quando o filtro sai. */
  let abertaPeloFiltro = false;
  /** O evento "toggle" chega depois: assim ele sabe que a mudança veio daqui. */
  let daqui = false;
  const abrir = (sim: boolean) => {
    daqui = true;
    todas.open = sim;
    abertaPeloFiltro = sim;
  };
  todas.addEventListener('toggle', () => {
    // Quem abre ou fecha com a mão decide dali em diante.
    if (!daqui) abertaPeloFiltro = false;
    daqui = false;
  });

  aoFiltrar.push(() => {
    const cartoes = gaveta.querySelector<HTMLElement>('.assuntos:not([hidden])');
    const semCartoes = !cartoes || cartoes.dataset.assuntos === '0';
    const comFiltro = filtrando();
    gaveta.toggleAttribute('data-filtrando', comFiltro);
    if ((comFiltro || semCartoes) && !todas.open) abrir(true);
    else if (!comFiltro && !semCartoes && abertaPeloFiltro) abrir(false);
  });

  /** Mostra a lista inteira, já filtrada, logo abaixo. */
  const irParaALista = () => {
    gaveta.open = true;
    todas.scrollIntoView({ behavior: 'smooth' });
  };

  // "Ver as 11 na lista", num assunto: o mesmo filtro do Em alta.
  for (const botao of todos('[data-ver-assunto]', gaveta)) {
    botao.addEventListener('click', () => {
      escolherAssunto({
        termos: [botao.dataset.verAssunto!],
        onde: botao.closest<HTMLElement>('[data-onde]')!.dataset.onde!,
        noticias: new Set(botao.dataset.noticias!.split(' ')),
      });
      irParaALista();
    });
  }
  // Num épico: o botão dele no chapéu, que filtra as três faixas.
  for (const botao of todos('[data-ver-epico]', gaveta)) {
    botao.addEventListener('click', () => {
      document
        .querySelector<HTMLElement>(`[data-chapeu] [data-epico-botao="${botao.dataset.verEpico}"]`)
        ?.click();
      irParaALista();
    });
  }
}

// A agenda fechada não esconde o calendário: ele sai da gaveta e fica à vista, ao lado de um atalho
// para o mapa das casas. Escolher um dia (ou "Hoje", ou um turno) abre a gaveta, já filtrada.
const agenda = gavetas.find((g) => g.dataset.gaveta === 'cultura-agenda');
const calendario = agenda?.querySelector<HTMLElement>('.calendario');
if (agenda && calendario) {
  const casa = calendario.parentElement!;
  const depois = calendario.nextSibling;
  const vitrine = document.createElement('div');
  vitrine.className = 'agenda-fechada';
  const mapa = document.createElement('button');
  mapa.type = 'button';
  mapa.className = 'mapa-atalho';
  mapa.dataset.abrirGaveta = 'cultura-onde';
  mapa.innerHTML = '<span aria-hidden="true">📍</span><b>Mapa das casas</b><small>Onde há programa: abrir</small>';
  vitrine.append(mapa);
  agenda.after(vitrine);

  const arrumar = () => {
    vitrine.hidden = agenda.open || agenda.hidden;
    if (agenda.open) casa.insertBefore(calendario, depois);
    else vitrine.prepend(calendario);
  };
  agenda.addEventListener('toggle', arrumar);
  new MutationObserver(arrumar).observe(agenda, { attributes: true, attributeFilter: ['hidden'] });
  arrumar();

  // Na captura: o calendário redesenha os dias ao escolher, e o botão clicado sai da página.
  vitrine.addEventListener(
    'click',
    (e) => {
      const botao = (e.target as HTMLElement).closest('button');
      if (!botao || agenda.open || !calendario.contains(botao) || botao.closest('.calendario-mes')) return;
      requestAnimationFrame(() => {
        agenda.open = true;
        agenda.scrollIntoView({ behavior: 'smooth' });
      });
    },
    true,
  );
}

// "Ver a agenda completa": abre outra gaveta e leva até ela.
for (const botao of todos('[data-abrir-gaveta]')) {
  botao.addEventListener('click', () => {
    const alvo = gavetas.find((g) => g.dataset.gaveta === botao.dataset.abrirGaveta);
    if (!alvo) return;
    alvo.open = true;
    alvo.scrollIntoView({ behavior: 'smooth' });
  });
}
