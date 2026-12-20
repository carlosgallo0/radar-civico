// As abas do painel dos épicos. Seguem o épico escolhido no chapéu; o cartão de um épico na
// gaveta fechada abre a gaveta já nele; e a última aba vista volta na próxima visita.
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

for (const aba of abas) aba.addEventListener('click', () => mostrar(aba.dataset.painelAba!));

// Setas, Home e End andam entre as abas, como pede o padrão de abas.
abas[0]?.parentElement?.addEventListener('keydown', (e) => {
  const agora = abas.findIndex((a) => a.getAttribute('aria-selected') === 'true');
  const ir = { ArrowRight: agora + 1, ArrowLeft: agora - 1, Home: 0, End: abas.length - 1 }[e.key];
  if (ir === undefined) return;
  e.preventDefault();
  mostrar(abas[(ir + abas.length) % abas.length].dataset.painelAba!, true);
});

// Fechada, a gaveta mostra o principal de cada épico; clicar num deles abre a gaveta nele.
for (const cartao of todos<HTMLElement>('[data-painel-ir]')) {
  cartao.addEventListener('click', () => mostrar(cartao.dataset.painelIr!));
}

document.addEventListener('epico', (e) => {
  const epico = (e as CustomEvent<string>).detail;
  if (epico) mostrar(epico);
});

mostrar(epicoEscolhido() || localStorage.getItem(CHAVE) || abas[0]?.dataset.painelAba || '');
