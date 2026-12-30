// Visão por épico das leis: cada coluna se junta em blocos, um por épico, na ordem da taxonomia.
// Cada texto entra no primeiro épico dele, o principal; as pílulas mostram os outros.
// Os itens não saem do lugar no HTML: só ganham `order`, e os filtros continuam valendo.
import { pegar, todos } from './dom';

const chave = document.querySelector<HTMLInputElement>('#visao-epico');
const listas = todos('#leis [data-lista] ul');

const principal = (li: HTMLElement) => (li.dataset.epicos ?? '').split('|')[0];

/** Põe cada texto no bloco do seu épico e conta, em cada cabeça de bloco, os que estão à vista. */
export function agruparLeis() {
  if (!chave) return;
  const ligado = chave.checked;
  for (const ul of listas) {
    ul.classList.toggle('por-epico', ligado);
    const cabecas = todos('[data-grupo-epico]', ul);
    const ordem = cabecas.map((c) => c.dataset.grupoEpico!);
    const itens = todos('[data-item]', ul);
    itens.forEach((li, i) => {
      li.style.order = ligado ? String(ordem.indexOf(principal(li)) * 1000 + i) : '';
    });
    cabecas.forEach((cabeca, g) => {
      const n = itens.filter((li) => !li.hidden && principal(li) === cabeca.dataset.grupoEpico).length;
      cabeca.style.order = String(g * 1000 - 1);
      cabeca.hidden = !ligado || n === 0;
      pegar('b', cabeca).textContent = String(n);
    });
  }
}

chave?.addEventListener('change', () => {
  agruparLeis();
  // Volta para o alto: a ordem mudou toda.
  for (const ul of listas) ul.scrollTop = 0;
});
