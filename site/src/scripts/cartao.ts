// O cartão de dado (components/graficos/CartaoDado.astro): um só na página, preenchido com o
// <template> do elemento em que o mouse, o foco ou o dedo está.
//
// - Hover mostra, seguindo o cursor sem sair da tela; o foco do teclado também mostra.
// - Clique (ou Enter) fixa; clicar de novo, clicar fora ou Esc solta.
// - No celular (sem hover, ou tela estreita) vira um painel preso embaixo.
// - Quem está dentro de [data-cartao-param="nome"] guarda o fixo na URL (?nome=valor), para
//   mandar o link a alguém. O valor é data-cartao-valor (ou o id do cartão).
// - Ao fixar e soltar, o elemento dispara "cartao:fixado" (detail: { id } ou { id: null }).
// - Antes de abrir pelo link, dispara "cartao:revelar", para quem esconde partes da página.
// - Quem muda um <template> depois chama renovar(), para o cartão aberto mudar junto.
import { escala } from './dom';

const GATILHO = '[data-cartao]';
const painel = matchMedia('(hover: none), (max-width: 700px)');
let caixa: HTMLDivElement | undefined;
let conteudo: HTMLDivElement;
let mostrado: string | null = null;
let ativo: HTMLElement | SVGElement | null = null;
let fixado: HTMLElement | SVGElement | null = null;

function criar() {
  caixa = document.createElement('div');
  caixa.className = 'cartao-flutuante';
  caixa.hidden = true;
  caixa.setAttribute('role', 'region');
  caixa.setAttribute('aria-label', 'Detalhes');
  caixa.setAttribute('aria-live', 'polite');
  const fechar = document.createElement('button');
  fechar.type = 'button';
  fechar.className = 'cartao-fechar';
  fechar.setAttribute('aria-label', 'Fechar');
  fechar.textContent = '×';
  fechar.addEventListener('click', () => soltar());
  conteudo = document.createElement('div');
  caixa.append(fechar, conteudo);
  document.body.append(caixa);
  return caixa;
}

const gatilhoDe = (alvo: EventTarget | null) =>
  alvo instanceof Element ? alvo.closest<HTMLElement | SVGElement>(GATILHO) : null;

function marcarAtivo(el: HTMLElement | SVGElement | null) {
  if (ativo && ativo !== el) ativo.removeAttribute('data-ativo');
  ativo = el;
  el?.setAttribute('data-ativo', '');
}

function preencher(el: HTMLElement | SVGElement) {
  const id = el.dataset.cartao!;
  const modelo = document.getElementById(id);
  if (!(modelo instanceof HTMLTemplateElement)) return false;
  const c = caixa ?? criar();
  if (mostrado !== id) {
    conteudo.replaceChildren(modelo.content.cloneNode(true));
    mostrado = id;
  }
  c.hidden = false;
  c.classList.toggle('painel', painel.matches);
  return true;
}

/** Põe a caixa perto de (x, y), em pixels da tela, do lado que couber. */
function posicionar(x: number, y: number) {
  const c = caixa!;
  if (painel.matches) return;
  const z = escala();
  const { width, height } = c.getBoundingClientRect();
  const folga = 14;
  let esquerda = x + folga;
  if (esquerda + width > innerWidth - 8) esquerda = x - folga - width;
  let topo = y + folga;
  if (topo + height > innerHeight - 8) topo = y - folga - height;
  esquerda = Math.max(8, Math.min(esquerda, innerWidth - width - 8));
  topo = Math.max(8, Math.min(topo, innerHeight - height - 8));
  // Com o zoom da página (dom.ts), `left` e `top` valem na escala dela.
  c.style.left = `${esquerda / z}px`;
  c.style.top = `${topo / z}px`;
}

function posicionarNo(el: Element) {
  const r = el.getBoundingClientRect();
  posicionar(r.right, r.bottom);
}

function mostrar(el: HTMLElement | SVGElement, x?: number, y?: number) {
  if (!preencher(el)) return;
  marcarAtivo(el);
  if (x === undefined || y === undefined) posicionarNo(el);
  else posicionar(x, y);
}

function esconder() {
  if (fixado) return;
  marcarAtivo(null);
  if (caixa) caixa.hidden = true;
}

function guardarNaUrl(el: HTMLElement | SVGElement | null, anterior: HTMLElement | SVGElement | null) {
  const de = (el ?? anterior)?.closest<HTMLElement>('[data-cartao-param]');
  if (!de) return;
  const url = new URL(location.href);
  const nome = de.dataset.cartaoParam!;
  if (el) url.searchParams.set(nome, el.dataset.cartaoValor ?? el.dataset.cartao!);
  else url.searchParams.delete(nome);
  history.replaceState(history.state, '', url);
}

function avisar(el: HTMLElement | SVGElement, id: string | null) {
  el.dispatchEvent(new CustomEvent('cartao:fixado', { bubbles: true, detail: { id } }));
}

export function fixar(el: HTMLElement | SVGElement, x?: number, y?: number) {
  const anterior = fixado;
  fixado = null;
  mostrar(el, x, y);
  fixado = el;
  caixa?.classList.add('fixado');
  guardarNaUrl(el, anterior);
  avisar(el, el.dataset.cartaoValor ?? el.dataset.cartao!);
}

/** O conteúdo dos <template> mudou (o mapa de votos escreve neles): mostra de novo o que está aberto. */
export function renovar() {
  mostrado = null;
  if (caixa && !caixa.hidden && ativo) preencher(ativo);
}

export function soltar() {
  const anterior = fixado;
  fixado = null;
  caixa?.classList.remove('fixado');
  esconder();
  if (anterior) {
    guardarNaUrl(null, anterior);
    avisar(anterior, null);
  }
}

document.addEventListener('pointermove', (e) => {
  if (fixado || e.pointerType !== 'mouse') return;
  const el = gatilhoDe(e.target);
  if (el) mostrar(el, e.clientX, e.clientY);
  else if (ativo) esconder();
});

document.addEventListener('focusin', (e) => {
  const el = gatilhoDe(e.target);
  if (el && !fixado) mostrar(el);
});
document.addEventListener('focusout', (e) => {
  if (gatilhoDe(e.target) && !fixado) esconder();
});

document.addEventListener('click', (e) => {
  const el = gatilhoDe(e.target);
  if (el) {
    if (fixado === el) soltar();
    else fixar(el, e.detail === 0 ? undefined : e.clientX, e.detail === 0 ? undefined : e.clientY);
    return;
  }
  if (fixado && caixa && !caixa.contains(e.target as Node)) soltar();
  // "Ver a ficha" rola a página para outro lugar: o cartão sai junto.
  else if (fixado && (e.target as Element).closest?.('a[data-ir]')) soltar();
});

document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && (fixado || ativo)) {
    fixado ? soltar() : esconder();
    return;
  }
  // Um <circle> ou <rect> com tabindex não vira botão sozinho: Enter e espaço fazem o clique.
  const el = gatilhoDe(e.target);
  if (el && !(el instanceof HTMLButtonElement) && (e.key === 'Enter' || e.key === ' ')) {
    e.preventDefault();
    el.dispatchEvent(new MouseEvent('click', { bubbles: true }));
  }
});

addEventListener('resize', () => {
  if (fixado) mostrar(fixado);
});
addEventListener(
  'scroll',
  () => {
    if (fixado && !painel.matches) posicionarNo(fixado);
    else if (!fixado) esconder();
  },
  { passive: true },
);

// O link com ?nome=valor abre com o cartão fixo.
const pedidos = new URLSearchParams(location.search);
for (const de of document.querySelectorAll<HTMLElement>('[data-cartao-param]')) {
  const valor = pedidos.get(de.dataset.cartaoParam!);
  if (!valor) continue;
  const el = [...de.querySelectorAll<HTMLElement | SVGElement>(GATILHO)].find(
    (g) => (g.dataset.cartaoValor ?? g.dataset.cartao) === valor,
  );
  if (!el) continue;
  // O elemento pode estar numa gaveta fechada: abre, rola até ele e só então fixa o cartão.
  for (let d = el.closest('details'); d; d = d.parentElement?.closest('details') ?? null) d.open = true;
  requestAnimationFrame(() => {
    // Quem esconde partes da página (as faixas da capa) ouve isto e mostra a parte certa.
    el.dispatchEvent(new CustomEvent('cartao:revelar', { bubbles: true }));
    el.scrollIntoView({ block: 'center' });
    requestAnimationFrame(() => fixar(el));
  });
}
