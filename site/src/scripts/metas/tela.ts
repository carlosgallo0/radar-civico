// "Prometido × entregue": troca entre área e motivo, e o clique no quadradinho que abre a meta.
// Sem script, a página já responde: as áreas são <details>.
import { pegar, todos } from '../dom';

const tela = pegar('[data-pe]');
const botoes = todos<HTMLButtonElement>('[data-pe-ver]', tela);
const visoes = todos('[data-pe-visao]', tela);
const linhas = new Map(todos('[data-meta]', tela).map((l) => [l.dataset.meta!, l]));
/** Onde cada meta mora na visão por área, para voltar. */
const casa = new Map([...linhas.values()].map((l) => [l, { lista: l.parentElement!, antes: l.nextElementSibling }]));

function ver(qual: string) {
  for (const b of botoes) b.setAttribute('aria-pressed', String(b.dataset.peVer === qual));
  for (const v of visoes) v.hidden = v.dataset.peVisao !== qual;
  if (qual === 'motivo') {
    for (const ul of todos('[data-metas]', tela)) {
      ul.append(...ul.dataset.metas!.split(' ').map((n) => linhas.get(n)!));
    }
  } else {
    // De trás para a frente, a linha seguinte já está no lugar quando a anterior volta.
    for (const [linha, { lista, antes }] of [...casa].reverse()) lista.insertBefore(linha, antes);
  }
}

function guardar(ancora = location.hash) {
  const motivo = !pegar('[data-pe-visao="motivo"]', tela).hidden;
  history.replaceState(null, '', `${location.pathname}${motivo ? '?ver=motivo' : ''}${ancora}`);
}

for (const b of botoes) {
  b.addEventListener('click', () => {
    ver(b.dataset.peVer!);
    guardar('');
  });
}
for (const grupo of todos<HTMLDetailsElement>('.pe-grupo', tela)) {
  grupo.addEventListener('toggle', () => {
    if (grupo.open) guardar(`#${grupo.id}`);
    else if (location.hash === `#${grupo.id}`) guardar('');
  });
  // Um quadradinho leva direto à meta dele.
  pegar('summary', grupo).addEventListener('click', (e) => {
    const n = (e.target as HTMLElement).closest<HTMLElement>('[data-ir]')?.dataset.ir;
    if (!n) return;
    e.preventDefault();
    grupo.open = true;
    const linha = linhas.get(n)!;
    linha.closest<HTMLDetailsElement>('.pe-cumpridas')?.setAttribute('open', '');
    pegar<HTMLDetailsElement>('details', linha).open = true;
    linha.scrollIntoView({ block: 'center' });
    pegar('summary', linha).focus({ preventScroll: true });
  });
}

if (new URLSearchParams(location.search).get('ver') === 'motivo') ver('motivo');
const pedido = location.hash && document.getElementById(location.hash.slice(1));
if (pedido instanceof HTMLDetailsElement) {
  pedido.open = true;
  pedido.scrollIntoView();
}

// As obras no mapa.
const mapa = pegar('[data-pe-obras]');
const nome = pegar('[data-pe-obra-nome]', mapa);
const pontos = Array.from(mapa.querySelectorAll<SVGGElement>('.pe-obra'));
for (const p of pontos) {
  const mostrar = () => {
    for (const q of pontos) q.classList.toggle('pe-escolhida', q === p);
    nome.textContent = `${p.dataset.nome} (${p.dataset.s === 'em_obra' ? 'em obra' : 'parada'})`;
  };
  p.addEventListener('pointerenter', mostrar);
  p.addEventListener('click', mostrar);
}
