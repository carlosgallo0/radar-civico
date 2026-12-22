// As legendas das fotos do "Para sair", com a gaveta fechada: o título inteiro, se couber numa
// linha; se não, o tipo com o "grátis"; se nem isso, só o tipo; e, numa tela estreita em que nem o
// tipo cabe, nada. Nunca um texto cortado. A conta é feita na tela, com a fonte de verdade, e
// refeita quando a largura muda.
import { todos } from './dom';

const ORDEM = ['titulo', 'tipo', 'categoria'];

function escolher(legenda: HTMLElement) {
  const largura = legenda.clientWidth;
  if (!largura) return; // escondida (gaveta aberta): mede quando voltar
  const cabe = ORDEM.map((nome) => legenda.querySelector<HTMLElement>(`[data-mostra="${nome}"]`)).find(
    (o) => o && o.scrollWidth <= largura + 1,
  );
  legenda.dataset.escolha = cabe?.dataset.mostra ?? 'nada';
}

const legendas = todos<HTMLElement>('[data-legenda-sair]');
const medir = () => legendas.forEach(escolher);

if (legendas.length) {
  medir();
  document.fonts?.ready.then(medir);
  const observador = new ResizeObserver(medir);
  legendas.forEach((l) => observador.observe(l));
}
