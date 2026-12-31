// O mapa de votos (components/graficos/MapaDeVotos.astro).
//
// - "Ver como" troca o mapa pelos círculos.
// - Quando o mapa aparece na tela, busca /eleicoes/<id>/cartoes.json e monta um <template> por
//   área, que scripts/cartao.ts mostra ao passar o mouse, tocar ou fixar (?area=81).
// - O contorno da área sob o mouse vem por cima das vizinhas.
// - A escala de força ganha a cor do partido fixado na legenda.
import { fixar } from './cartao';
import { marcar, todos } from './dom';

interface Cartao {
  locais: string[];
  bairro: string;
  eleitores: number;
  validos: number;
  brancos: number;
  nulos: number;
  lideres: string[];
  fatia: number;
  mais: { nome: string; partido: string; eleito: boolean; votos: number }[];
}

const mil = (v: number) => v.toLocaleString('pt-BR');
const pct = (v: number) =>
  `${(Math.round(v * 1000) / 10).toLocaleString('pt-BR', { minimumFractionDigits: v < 0.1 ? 1 : 0 })}%`;

function el<K extends keyof HTMLElementTagNameMap>(tag: K, classe?: string, texto?: string) {
  const e = document.createElement(tag);
  if (classe) e.className = classe;
  if (texto !== undefined) e.textContent = texto;
  return e;
}

/** A caixa de um `d` com só M, L e Z, como os que o build escreve. */
function caixaDo(d: string) {
  const n = d.match(/-?[\d.]+/g)!.map(Number);
  let [x0, y0, x1, y1] = [Infinity, Infinity, -Infinity, -Infinity];
  for (let i = 0; i < n.length; i += 2) {
    x0 = Math.min(x0, n[i]);
    x1 = Math.max(x1, n[i]);
    y0 = Math.min(y0, n[i + 1]);
    y1 = Math.max(y1, n[i + 1]);
  }
  const lado = Math.max(x1 - x0, y1 - y0) * 1.1;
  return `${(x0 + x1 - lado) / 2} ${(y0 + y1 - lado) / 2} ${lado} ${lado}`;
}

const NS = 'http://www.w3.org/2000/svg';

function miniatura(d: string, cor: string) {
  const svg = document.createElementNS(NS, 'svg');
  svg.setAttribute('viewBox', caixaDo(d));
  svg.setAttribute('width', '56');
  svg.setAttribute('height', '56');
  svg.setAttribute('class', 'cartao-celula-mini');
  svg.setAttribute('aria-hidden', 'true');
  const p = document.createElementNS(NS, 'path');
  p.setAttribute('d', d);
  p.style.setProperty('--cor', cor);
  svg.append(p);
  return svg;
}

function modelo(id: string, c: Cartao, d: string, cores: Record<string, string>) {
  const t = document.createElement('template');
  t.id = id;
  const artigo = el('article', 'cartao-dado');
  const topo = el('header', 'cartao-dado-topo');
  const titulo = el('div');
  const nome =
    c.locais.length <= 2 ? c.locais.join(' e ') : `${c.locais[0]} e mais ${c.locais.length - 1} locais`;
  titulo.append(
    el('h3', 'cartao-dado-titulo', nome),
    el('p', 'cartao-dado-linha', `${c.bairro} · ${mil(c.eleitores)} eleitores`),
  );
  const cor = c.lideres.length === 1 ? cores[c.lideres[0]] : 'var(--fraca)';
  const mini = el('div', 'cartao-dado-miniatura');
  mini.append(miniatura(d, cor));
  topo.append(titulo, mini);

  const destaque = el('div', 'cartao-dado-destaque');
  const frase = el('p');
  const sigla = el('b', undefined, c.lideres.join(' e '));
  frase.append(
    sigla,
    c.lideres.length > 1
      ? ` empatados, com ${pct(c.fatia)} dos votos válidos cada`
      : ` à frente neste local de votação, com ${pct(c.fatia)} dos votos válidos`,
  );
  destaque.append(frase);

  const lista = el('ul', 'cartao-dado-lista');
  const maior = c.mais[0]?.votos ?? 1;
  for (const m of c.mais) {
    const li = el('li');
    const quadrado = el('i');
    quadrado.style.background = cores[m.partido] ?? 'var(--linha)';
    const quem = el('span', undefined, m.nome);
    quem.append(el('small', undefined, ` ${m.partido}${m.eleito ? ', eleito' : ''}`));
    const barra = el('span', 'cartao-celula-barra');
    barra.style.setProperty('--cor', cores[m.partido] ?? 'var(--linha)');
    barra.style.width = `${(100 * m.votos) / maior}%`;
    quem.append(barra);
    li.append(quadrado, quem, el('b', undefined, `${mil(m.votos)} · ${pct(m.votos / c.validos)}`));
    lista.append(li);
  }

  const total = c.validos + c.brancos + c.nulos;
  const rodape = el(
    'p',
    'cartao-dado-rodape',
    `Votaram ${mil(total)} dos ${mil(c.eleitores)} eleitores (${pct(total / c.eleitores)}). ` +
      `Brancos: ${mil(c.brancos)}. Nulos: ${mil(c.nulos)}.`,
  );
  artigo.append(topo, destaque, el('p', 'cartao-dado-rodape', 'Os 5 mais votados'), lista, rodape);
  t.content.append(artigo);
  return t;
}

function ligar(fig: HTMLElement) {
  const id = fig.dataset.mapaVotos!;
  const svg = fig.querySelector<SVGSVGElement>('.mapa-votos-svg')!;
  const ativa = fig.querySelector<SVGPathElement>('.mapa-votos-ativa')!;

  // Mapa ou círculos.
  const botoes = todos<HTMLButtonElement>('[data-forma]', fig).filter((b) => b.tagName === 'BUTTON');
  for (const b of botoes)
    b.addEventListener('click', () => {
      fig.dataset.forma = b.dataset.forma!;
      marcar(botoes, (o) => o === b);
      for (const dica of todos('[data-dica-forma]', fig)) dica.hidden = dica.dataset.dicaForma !== b.dataset.forma;
      ativa.setAttribute('d', '');
    });

  // O contorno por cima: segue o mouse, o foco e o cartão fixo.
  const contornar = (alvo: EventTarget | null) => {
    if (alvo instanceof SVGPathElement && alvo.closest('.mapa-votos-celulas'))
      ativa.setAttribute('d', alvo.getAttribute('d')!);
  };
  svg.addEventListener('pointerover', (e) => contornar(e.target));
  svg.addEventListener('pointerleave', () => {
    const fixa = svg.querySelector<SVGPathElement>('.mapa-votos-celulas [data-ativo]');
    ativa.setAttribute('d', fixa?.getAttribute('d') ?? '');
  });
  fig.addEventListener('cartao:fixado', (e) => {
    const { id: fixo } = (e as CustomEvent<{ id: string | null }>).detail;
    const p = fixo === null ? null : svg.querySelector(`.mapa-votos-celulas [data-cartao-valor="${fixo}"]`);
    ativa.setAttribute('d', p?.getAttribute('d') ?? '');
  });

  // A escala de força na cor do partido escolhido.
  fig.addEventListener('destaque:mudou', (e) => {
    const { chave, valor } = (e as CustomEvent<{ chave: string; valor: string | null }>).detail;
    if (chave !== 'partido') return;
    const caixa = valor ? fig.querySelector<HTMLElement>(`[data-legenda] [data-valor="${CSS.escape(valor)}"]`) : null;
    const cor = valor && valor !== 'empate' ? caixa?.style.getPropertyValue('--cor') : '';
    const escala = fig.querySelector<HTMLElement>('.mapa-votos-escala')!;
    if (cor) escala.style.setProperty('--escala', cor);
    else escala.style.removeProperty('--escala');
  });

  // Os cartões, uma vez, quando o mapa chega perto da tela.
  let pedido = false;
  const buscar = async () => {
    if (pedido) return;
    pedido = true;
    const r = await fetch(`${import.meta.env.BASE_URL.replace(/\/$/, '')}/eleicoes/${id}/cartoes.json`);
    if (!r.ok) return;
    const { cores, celulas } = (await r.json()) as { cores: Record<string, string>; celulas: Cartao[] };
    const caminhos = fig.querySelectorAll<SVGPathElement>('.mapa-votos-celulas path');
    const modelos = fig.querySelector('.mapa-votos-modelos')!;
    celulas.forEach((c, i) => modelos.append(modelo(`${id}-${i}`, c, caminhos[i].getAttribute('d')!, cores)));
    // Quem chegou pelo link com ?area= já pode ver o cartão.
    const pedida = new URLSearchParams(location.search).get('area');
    const alvo = pedida && fig.querySelector<SVGPathElement>(`.mapa-votos-celulas [data-cartao-valor="${CSS.escape(pedida)}"]`);
    if (alvo) {
      for (let d = alvo.closest('details'); d; d = d.parentElement?.closest('details') ?? null) d.open = true;
      alvo.dispatchEvent(new CustomEvent('cartao:revelar', { bubbles: true }));
      requestAnimationFrame(() => {
        alvo.scrollIntoView({ block: 'center' });
        requestAnimationFrame(() => fixar(alvo));
      });
    }
  };
  if (new URLSearchParams(location.search).has('area')) buscar();
  new IntersectionObserver((vistos, o) => {
    if (vistos.some((v) => v.isIntersecting)) {
      o.disconnect();
      buscar();
    }
  }, { rootMargin: '400px' }).observe(svg);
  svg.addEventListener('pointerenter', buscar, { once: true });
}

for (const fig of todos('[data-mapa-votos]')) ligar(fig);
