// O balão do mapa das casas (gaveta Onde): nome, bairro, o que a casa tem com os filtros de agora e o
// que o clique faz. As contas vêm de filtros.ts, que pinta o mapa (data-passa e data-hoje); o clique
// da casa é o mesmo dos botões da lista, o "Só em…".

import { textoDaAgenda } from '../lib/mapaCasas';

const quadro = document.querySelector<HTMLElement>('.mapa-quadro');
const balao = document.querySelector<HTMLElement>('#mapa-balao');

const toque = matchMedia('(pointer: coarse)');
/** Distância entre o balão e a casa, em px. */
const FOLGA = 8;


function acao(casa: SVGElement) {
  const verbo = toque.matches ? 'Toque' : 'Clique';
  if (casa.dataset.n === '0') return `${verbo} para abrir o site ↗`;
  return casa.getAttribute('aria-pressed') === 'true' ? `${verbo} de novo para tirar` : `${verbo} para ver só ela`;
}

function mostrar(casa: SVGElement) {
  if (!quadro || !balao) return;
  const d = casa.dataset;
  balao.querySelector('strong')!.textContent = d.casa ?? '';
  balao.querySelector('[data-balao="bairro"]')!.textContent = d.bairro ?? '';
  const n = Number(d.n);
  balao.querySelector('[data-balao="agenda"]')!.textContent = textoDaAgenda(
    n,
    Number(d.passa ?? n),
    Number(d.hoje ?? 0),
  );
  balao.querySelector('small')!.textContent = [d.grupo, acao(casa)].filter(Boolean).join(' · ');
  balao.hidden = false;
  // Tudo na escala da página (offset* e client*), que no computador vai a 80%.
  const largura = quadro.clientWidth;
  const altura = quadro.clientHeight;
  const x = (parseFloat(d.x!) / 100) * largura;
  const y = (parseFloat(d.y!) / 100) * altura;
  const r = (parseFloat(d.r!) / 100) * altura;
  const { offsetWidth: w, offsetHeight: h } = balao;
  // Em cima da casa; sem espaço no alto, embaixo. Nunca para fora do quadro dos lados.
  const acima = y - r - FOLGA - h;
  balao.style.top = `${acima >= 0 ? acima : y + r + FOLGA}px`;
  balao.style.left = `${Math.min(Math.max(x - w / 2, 0), largura - w)}px`;
}

function esconder() {
  if (balao) balao.hidden = true;
}

for (const casa of document.querySelectorAll<SVGElement>('.mapa-casas .casa')) {
  casa.addEventListener('pointerenter', () => mostrar(casa));
  casa.addEventListener('pointerleave', esconder);
  casa.addEventListener('focus', () => mostrar(casa));
  casa.addEventListener('blur', esconder);
  // O clique muda o "Só em…": o balão diz o que o próximo clique faz.
  casa.addEventListener('click', () => {
    if (!balao?.hidden) requestAnimationFrame(() => mostrar(casa));
  });
  // Um <g> com role="button" não ganha o Enter e o espaço sozinho, como um <button>.
  if (casa.dataset.casaBotao !== undefined) {
    casa.addEventListener('keydown', (e) => {
      if (e.key !== 'Enter' && e.key !== ' ') return;
      e.preventDefault();
      casa.dispatchEvent(new MouseEvent('click', { bubbles: true }));
    });
  }
}
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') esconder();
});
// Com a tela de outro tamanho, a posição do balão já não vale.
addEventListener('resize', esconder);
