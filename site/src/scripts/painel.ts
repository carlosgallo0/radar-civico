// As abas do painel dos épicos. Seguem o épico escolhido no chapéu, e a última aba vista volta
// na próxima visita.
import { todos } from './dom';
import { epicoEscolhido } from './filtros';

const CHAVE = 'painel-epico';
const abas = todos<HTMLButtonElement>('[data-painel-aba]');
const paineis = todos<HTMLElement>('[data-painel-epico]');

function mostrar(epico: string, foco = false) {
  const aba = abas.find((a) => a.dataset.painelAba === epico);
  if (!aba) return;
  for (const a of abas) {
    const esta = a === aba;
    a.setAttribute('aria-selected', String(esta));
    a.tabIndex = esta ? 0 : -1;
  }
  for (const p of paineis) p.hidden = p.dataset.painelEpico !== epico;
  // Na fita do celular, a aba escolhida fica à vista, sem mexer na rolagem da página.
  aba.parentElement!.scrollLeft = aba.offsetLeft - aba.parentElement!.offsetLeft - 16;
  if (foco) aba.focus();
  localStorage.setItem(CHAVE, epico);
}

/** Quem escolheu foi a pessoa: os casos de outras cidades acompanham (Casos.astro). */
function escolher(epico: string, foco = false) {
  mostrar(epico, foco);
  document.dispatchEvent(new CustomEvent('aba-do-painel', { detail: epico }));
}

for (const aba of abas) aba.addEventListener('click', () => escolher(aba.dataset.painelAba!));

// "BH em um minuto": o número clicado diz em que épico e em que cartão o painel abre. A gaveta
// abre sozinha, logo depois do clique; só então o cartão tem lugar na página.
for (const linha of todos('[data-minuto]')) {
  linha.addEventListener('click', () => {
    escolher(linha.dataset.minuto!);
    const cartao = document.querySelector<HTMLElement>(
      `#painel-${linha.dataset.minuto} [data-indicador="${linha.dataset.numero}"]`,
    );
    if (!cartao) return;
    setTimeout(() => {
      const outros = cartao.closest<HTMLDetailsElement>('.painel-todos');
      if (outros) outros.open = true;
      cartao.scrollIntoView({ block: 'center' });
      cartao.classList.add('chegou');
      setTimeout(() => cartao.classList.remove('chegou'), 2500);
    });
  });
}

// Setas, Home e End andam entre as abas, como pede o padrão de abas.
abas[0]?.parentElement?.addEventListener('keydown', (e) => {
  const agora = abas.findIndex((a) => a.getAttribute('aria-selected') === 'true');
  const ir = { ArrowRight: agora + 1, ArrowLeft: agora - 1, Home: 0, End: abas.length - 1 }[e.key];
  if (ir === undefined) return;
  e.preventDefault();
  escolher(abas[(ir + abas.length) % abas.length].dataset.painelAba!, true);
});

document.addEventListener('epico', (e) => {
  const epico = (e as CustomEvent<string>).detail;
  if (epico) mostrar(epico);
});

mostrar(epicoEscolhido() || localStorage.getItem(CHAVE) || abas[0]?.dataset.painelAba || '');
