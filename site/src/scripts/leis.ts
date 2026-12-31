// Visão por épico das leis: no lugar das colunas de projetos e leis, um cartão por épico, lado a
// lado, com os dois juntos. Os filtros escondem e contam os itens dos cartões como os das colunas;
// aqui só se troca a vista, se põem os cartões do mais cheio ao mais vazio e se conta o que ficou
// sem épico.
import { pegar, todos } from './dom';

const caixa = document.querySelector<HTMLElement>('#leis');
const chave = document.querySelector<HTMLInputElement>('#visao-epico');

export function agruparLeis() {
  if (!caixa || !chave) return;
  caixa.classList.toggle('por-epico', chave.checked);
  const nota = pegar('.sem-epico', caixa);
  nota.hidden = true;
  if (!chave.checked) return;
  for (const cartao of todos('[data-cartao-epico]', caixa)) {
    const n = todos('[data-item]:not([hidden])', cartao).length;
    cartao.hidden = n === 0;
    cartao.style.order = String(-n);
  }
  const sem = todos('.duas [data-item]:not([hidden])', caixa).filter((li) => !li.dataset.epicos).length;
  nota.hidden = sem === 0;
  nota.textContent =
    sem === 1
      ? 'Um texto não tem épico: desligue a visão por épico para vê-lo.'
      : `${sem} textos não têm épico: desligue a visão por épico para vê-los.`;
}

chave?.addEventListener('change', () => {
  agruparLeis();
  for (const ul of todos('[data-cartao-epico] ul')) ul.scrollTop = 0;
});
