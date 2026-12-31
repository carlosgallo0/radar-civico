// O mapa de votos (components/graficos/MapaDeVotos.astro).
//
// - "Mostrar" troca a cidade (o partido à frente) por um candidato ou partido, que a pessoa
//   busca pelo nome. Os votos de todos vêm de /eleicoes/<id>/candidatos.json, buscado só aí; a
//   escolha fica na URL (?candidato=25911, ou ?candidato=PT).
//   No modo Região, clicar numa área (ou buscar um bairro ou uma escola) junta a área à escolha,
//   e o painel mostra quem foi votado ali, comparado com a cidade (?regiao=12.40.81).
// - "Ver como" troca o mapa pelos círculos.
// - Quando o mapa aparece na tela, busca /eleicoes/<id>/cartoes.json e monta um <template> por
//   área, que scripts/cartao.ts mostra ao passar o mouse, tocar ou fixar (?area=81).
// - O contorno da área sob o mouse vem por cima das vizinhas.
// - A escala de força ganha a cor do partido fixado na legenda.
import { fixar, renovar } from './cartao';
import { fixarDestaque } from './destaque';
import { combobox, type Opcao } from './combobox';
import { marcar, todos } from './dom';
import {
  acimaDaMedia, buscar as procurar, comeca, concentracao, cortes, degrau, fatias, maisFortes, naRegiao,
  porCelula, rotulos, somar, vezes, type NaRegiao, type Votavel,
} from '../lib/votosDoCandidato';

interface Cartao {
  locais: string[];
  bairro: string;
  eleitores: number;
  validos: number;
  brancos: number;
  nulos: number;
  lideres: string[];
  fatia: number;
  mais: { nome: string; partido: string; eleito: boolean; genero?: string; votos: number }[];
}

interface Candidatos {
  validos: number[];
  lista: Votavel[];
  eleitos: { n: number; concentracao: number };
  cores: Record<string, string>;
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
    quem.append(el('small', undefined, ` ${m.partido}${m.eleito ? `, ${flexao('eleito', m.genero)}` : ''}`));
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
  // A linha do candidato escolhido no modo Candidato: escrita depois, quando ele muda.
  const candidato = el('p', 'cartao-celula-candidato');
  candidato.hidden = true;
  destaque.append(candidato);
  artigo.append(topo, destaque, el('p', 'cartao-dado-rodape', 'Os 5 mais votados'), lista, rodape);
  t.content.append(artigo);
  return t;
}

/** Quantos valores de uma lista do maior para o menor ficam acima de q. */
function acima(lista: Float64Array, q: number) {
  let [a, b] = [0, lista.length];
  while (a < b) {
    const m = (a + b) >> 1;
    if (lista[m] > q) a = m + 1;
    else b = m;
  }
  return a;
}

/** O artigo do partido: "a Rede", "o PL". */
const artigoDo = (sigla: string) => (sigla === 'Rede' ? 'a' : 'o');

/** "eleito" e "não eleito" no feminino, quando o TSE diz que é uma candidata. */
const flexao = (situacao: string, genero?: string) =>
  genero === 'f' ? situacao.replace(/eleito$/, 'eleita') : situacao;

function ligar(fig: HTMLElement) {
  const id = fig.dataset.mapaVotos!;
  const svg = fig.querySelector<SVGSVGElement>('.mapa-votos-svg')!;
  const ativa = fig.querySelector<SVGPathElement>('.mapa-votos-ativa')!;
  const caminhos = [...fig.querySelectorAll<SVGPathElement>('.mapa-votos-celulas path')];
  const bolas = [...fig.querySelectorAll<SVGCircleElement>('.mapa-votos-circulos circle')];
  const [uma, varias] = [fig.dataset.unidade ?? 'área', `${fig.dataset.unidade ?? 'área'}s`];
  let cartoes: Cartao[] | null = null;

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
  // A lista "Onde teve mais votos" também contorna a área no mapa.
  const fortes = fig.querySelector<HTMLOListElement>('.mapa-votos-fortes')!;
  fortes.addEventListener('pointerover', (e) => {
    const b = (e.target as Element).closest<HTMLElement>('[data-cartao-valor]');
    if (b && fig.dataset.forma === 'mapa') contornar(caminhos[Number(b.dataset.cartaoValor)]);
  });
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
  const base = `${import.meta.env.BASE_URL.replace(/\/$/, '')}/eleicoes/${id}`;
  let pedidoCartoes: Promise<void> | null = null;
  const buscar = () =>
    (pedidoCartoes ??= (async () => {
      const r = await fetch(`${base}/cartoes.json`);
      if (!r.ok) return;
      const { cores, celulas } = (await r.json()) as { cores: Record<string, string>; celulas: Cartao[] };
      const modelos = fig.querySelector('.mapa-votos-modelos')!;
      celulas.forEach((c, i) => modelos.append(modelo(`${id}-${i}`, c, caminhos[i].getAttribute('d')!, cores)));
      cartoes = celulas;
      if (escolhido !== null) {
        escreverFortes();
        escreverNosCartoes();
      }
      abrirPeloLink();
    })());

  const abrirPeloLink = () => {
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

  // O modo Candidato ---------------------------------------------------------------------------
  // densos: os votos de cada nome em cada área. ordem: em cada área, os votos de todos os
  // candidatos (e, à parte, de todos os partidos) do maior para o menor, para achar a posição.
  let dados: (Candidatos & { densos: Float64Array[]; ordem: Record<string, Float64Array[]> }) | null = null;
  let escolhido: number | null = null;
  let pedidoCandidatos: Promise<void> | null = null;
  const carregando = fig.querySelector<HTMLElement>('[data-carregando]')!;
  const buscarCandidatos = () =>
    (pedidoCandidatos ??= (async () => {
      carregando.hidden = false;
      const r = await fetch(`${base}/candidatos.json`);
      carregando.hidden = true;
      if (!r.ok) return;
      const d = (await r.json()) as Candidatos;
      const densos = d.lista.map((x) => porCelula(x.v, caminhos.length));
      const ordem: Record<string, Float64Array[]> = {};
      for (const tipo of ['candidato', 'partido']) {
        const deles = densos.filter((_, k) => d.lista[k].tipo === tipo);
        ordem[tipo] = caminhos.map((_, c) => Float64Array.from(deles, (v) => v[c]).sort().reverse());
      }
      dados = { ...d, densos, ordem };
    })());

  // Os três modos ------------------------------------------------------------------------------
  const modos = todos<HTMLButtonElement>('button[data-modo]', fig);
  const partes = todos('[data-so-modo]', fig);
  const selecao = new Set<number>();

  function trocarModo(modo: string) {
    if (modo !== 'cidade') {
      // O destaque de um partido da legenda não vale nos outros modos.
      fixarDestaque(fig, 'partido', null);
      buscar();
      buscarCandidatos();
    }
    fig.dataset.modo = modo;
    marcar(modos, (b) => b.dataset.modo === modo);
    for (const p of partes) p.hidden = p.dataset.soModo !== modo;
    guardarModo();
    escreverNosCartoes();
    if (modo === 'regiao') escreverRegiao();
  }

  /** O que o modo escolheu vai para a URL: ?candidato=50099 ou ?regiao=12.40.81. */
  function guardarModo() {
    const url = new URL(location.href);
    url.searchParams.delete('candidato');
    url.searchParams.delete('regiao');
    if (fig.dataset.modo === 'candidato' && escolhido !== null && dados)
      url.searchParams.set('candidato', dados.lista[escolhido].id);
    if (fig.dataset.modo === 'regiao' && selecao.size)
      url.searchParams.set('regiao', [...selecao].sort((x, y) => x - y).join('.'));
    history.replaceState(history.state, '', url);
  }

  function ligarCandidato() {
    const caixa = fig.querySelector<HTMLElement>('[data-busca="candidato"]')!;
    const entrada = caixa.querySelector('input')!;
    for (const b of modos)
      b.addEventListener('click', () => {
        trocarModo(b.dataset.modo!);
        if (b.dataset.modo === 'candidato' && escolhido === null) entrada.focus();
      });

    combobox(
      entrada,
      caixa.querySelector<HTMLUListElement>('[role="listbox"]')!,
      async (termo) => {
        await buscarCandidatos();
        if (!dados) return [];
        const indice = new Map(dados.lista.map((x, i) => [x, i]));
        return procurar(dados.lista, termo, 8).map((x) => ({
          nome: x.nome,
          detalhe: x.tipo === 'partido' ? `${x.partido}, o partido todo` : `${x.partido} · ${x.id}`,
          numero: mil(x.total),
          cor: dados!.cores[x.partido] ?? 'var(--linha)',
          escolher: () => escolher(indice.get(x)!),
        }));
      },
      'Nenhum nome encontrado.',
    );

    // Quem chegou pelo link com ?candidato= já vê o mapa dele.
    const pedido = new URLSearchParams(location.search).get('candidato');
    if (pedido) {
      for (let d = fig.closest('details'); d; d = d.parentElement?.closest('details') ?? null) d.open = true;
      fig.dispatchEvent(new CustomEvent('cartao:revelar', { bubbles: true }));
      trocarModo('candidato');
      buscarCandidatos().then(() => {
        const i = dados?.lista.findIndex((x) => x.id === pedido) ?? -1;
        if (i >= 0) escolher(i);
        if (!new URLSearchParams(location.search).has('area')) fig.scrollIntoView({ block: 'start' });
      });
    }
  }

  function escolher(i: number) {
    if (!dados) return;
    escolhido = i;
    const x = dados.lista[i];
    const votos = dados.densos[i];
    const fs = fatias(votos, dados.validos);
    const cs = cortes(fs);
    const cor = dados.cores[x.partido] ?? 'var(--tinta)';
    fig.style.setProperty('--candidato', cor);
    // Com menos cortes (pouco voto), os degraus que sobram são os mais fortes, como na legenda.
    for (const [c, f] of fs.entries()) {
      const d = degrau(f, cs);
      const g = String(d < 0 ? d : d + 4 - cs.length);
      caminhos[c].dataset.grau = g;
      bolas[c].dataset.grau = g;
    }
    fig.querySelector<HTMLInputElement>('[data-busca="candidato"] input')!.value = x.nome;
    guardarModo();

    // A frase de cima.
    const validos = dados.validos.reduce((t, q) => t + q, 0);
    const comVoto = fs.filter((f) => f > 0).length;
    const topo = maisFortes(fs, dados.validos.map(() => 1), 1)[0];
    const frase = fig.querySelector<HTMLElement>('.mapa-votos-frase[data-so-modo="candidato"]')!;
    const quem = el('b', undefined, x.nome);
    const situacao = x.situacao ? `, ${flexao(x.situacao, x.genero)}` : '';
    const sigla = x.nome === x.partido ? '' : ` (${x.partido})`;
    frase.replaceChildren(
      x.tipo === 'partido' ? `${artigoDo(x.partido).toUpperCase()} ` : '',
      quem,
      x.tipo === 'partido'
        ? `${sigla} teve ${mil(x.total)} votos, somando candidatos e legenda: ${pct(x.total / validos)} dos válidos da cidade.`
        : ` (${x.partido}${situacao}) teve ${mil(x.total)} votos, ${pct(x.total / validos)} dos válidos da cidade.`,
      ` Teve voto em ${comVoto} das ${caminhos.length} ${varias}`,
      topo !== undefined ? `; na mais forte, ficou com ${pct(fs[topo])} dos votos válidos.` : '.',
    );

    // A escala, com os cortes deste nome.
    const escala = fig.querySelector<HTMLElement>('[data-escala-candidato]')!;
    escala.replaceChildren(
      ...rotulos(cs).map((r, k) => {
        const li = el('li');
        li.append(el('i', `g${k + 4 - cs.length}`), r);
        return li;
      }),
      (() => {
        const li = el('li');
        li.append(el('i', 'gz'), 'nenhum voto');
        return li;
      })(),
    );

    // A concentração, comparada com a dos eleitos.
    const conc = concentracao(votos);
    const texto =
      `As ${conc.celulas} ${varias} em que teve mais votos (10% das ` +
      `${caminhos.length}) deram ${pct(conc.fatia)} da votação.`;
    const ref = dados.eleitos;
    const comparacao =
      x.tipo === 'candidato' && ref.n
        ? ` Entre os ${ref.n} eleitos, a mediana é ${pct(ref.concentracao)}: ` +
          (conc.fatia > ref.concentracao * 1.15
            ? 'esta votação é mais concentrada em poucos lugares.'
            : conc.fatia < ref.concentracao * 0.85
              ? 'esta votação é mais espalhada pela cidade.'
              : 'esta votação se concentra como a da maioria dos eleitos.')
        : '';
    fig.querySelector<HTMLElement>('.mapa-votos-concentracao')!.textContent = texto + comparacao;

    escreverFortes();
    escreverNosCartoes();
    fig.querySelector<HTMLElement>('.mapa-votos-escolhido')!.hidden = false;
  }

  function escreverFortes() {
    if (!dados || escolhido === null) return;
    const votos = dados.densos[escolhido];
    const lista = maisFortes(votos, dados.validos, 10).map((c) => {
      const li = el('li');
      const b = el('button');
      b.type = 'button';
      b.dataset.cartao = `${id}-${c}`;
      b.dataset.cartaoValor = String(c);
      const onde = cartoes?.[c];
      const nome = onde ? (onde.locais.length > 1 ? `${onde.locais[0]} e mais ${onde.locais.length - 1}` : onde.locais[0]) : `${uma} ${c}`;
      const span = el('span', undefined, nome);
      if (onde) span.append(el('small', undefined, ` ${onde.bairro}`));
      b.append(span, el('b', undefined, `${mil(votos[c])} · ${pct(votos[c] / dados!.validos[c])}`));
      li.append(b);
      return li;
    });
    fortes.replaceChildren(...lista);
  }

  /** A linha do escolhido em cada cartão: votos, fatia e posição naquela área. */
  function escreverNosCartoes() {
    const modelos = fig.querySelectorAll<HTMLTemplateElement>('.mapa-votos-modelos template');
    if (!modelos.length) return;
    const ligado = fig.dataset.modo === 'candidato' && dados && escolhido !== null;
    const x = ligado ? dados!.lista[escolhido!] : null;
    for (const [c, t] of modelos.entries()) {
      const p = t.content.querySelector<HTMLElement>('.cartao-celula-candidato')!;
      p.hidden = !x;
      if (!x) continue;
      const q = dados!.densos[escolhido!][c];
      if (!q) {
        p.textContent = `${x.tipo === 'partido' ? x.partido : x.nome}: nenhum voto neste local de votação.`;
        continue;
      }
      const posicao = 1 + acima(dados!.ordem[x.tipo][c], q);
      const qual =
        x.tipo === 'partido'
          ? `${posicao}º partido mais votado`
          : x.genero === 'f'
            ? `${posicao}ª mais votada`
            : `${posicao}º mais votado`;
      p.replaceChildren(
        el('b', undefined, x.tipo === 'partido' ? x.partido : x.nome),
        `: ${mil(q)} votos aqui, ${pct(q / dados!.validos[c])} dos válidos, ${qual} neste local.`,
      );
    }
    renovar();
  }

  // O modo Região ------------------------------------------------------------------------------
  function ligarRegiao() {
    const caixa = fig.querySelector<HTMLElement>('[data-busca="regiao"]')!;
    const entrada = caixa.querySelector('input')!;
    combobox(
      entrada,
      caixa.querySelector<HTMLUListElement>('[role="listbox"]')!,
      async (termo) => {
        await buscar();
        if (!cartoes) return [];
        const porBairro = new Map<string, number[]>();
        cartoes.forEach((c, i) => porBairro.set(c.bairro, [...(porBairro.get(c.bairro) ?? []), i]));
        const juntar = (cs: number[]) => () => {
          for (const c of cs) selecao.add(c);
          aplicarSelecao();
          entrada.value = '';
        };
        const bairros: Opcao[] = [...porBairro]
          .filter(([b]) => comeca(b, termo))
          .sort((x, y) => y[1].length - x[1].length || x[0].localeCompare(y[0], 'pt-BR'))
          .slice(0, termo.trim() ? 6 : 8)
          .map(([b, cs]) => ({
            nome: b,
            detalhe: `bairro, ${cs.length} ${cs.length > 1 ? varias : uma}`,
            numero: mil(cs.reduce((t, c) => t + cartoes![c].eleitores, 0)),
            escolher: juntar(cs),
          }));
        const escolas: Opcao[] = termo.trim()
          ? cartoes
              .map((c, i) => ({ c, i, l: c.locais.find((l) => comeca(l, termo)) }))
              .filter((x) => x.l)
              .slice(0, 4)
              .map(({ c, i, l }) => ({ nome: l!, detalhe: c.bairro, numero: mil(c.eleitores), escolher: juntar([i]) }))
          : [];
        return [...bairros, ...escolas];
      },
      'Nenhum bairro ou escola encontrado.',
    );

    // No modo Região, o clique escolhe a área em vez de fixar o cartão (que segue no mouse).
    svg.addEventListener(
      'click',
      (e) => {
        if (fig.dataset.modo !== 'regiao') return;
        const alvo = (e.target as Element).closest<SVGElement>('[data-cartao-valor]');
        if (!alvo) return;
        e.stopPropagation();
        const c = Number(alvo.dataset.cartaoValor);
        if (selecao.has(c)) selecao.delete(c);
        else selecao.add(c);
        aplicarSelecao();
      },
      { capture: true },
    );
    fig.querySelector('.mapa-votos-limpar')!.addEventListener('click', () => {
      selecao.clear();
      aplicarSelecao();
    });

    const pedida = new URLSearchParams(location.search).get('regiao');
    if (pedida && !new URLSearchParams(location.search).has('candidato')) {
      for (const c of pedida.split('.').map(Number))
        if (Number.isInteger(c) && c >= 0 && c < caminhos.length) selecao.add(c);
      for (let d = fig.closest('details'); d; d = d.parentElement?.closest('details') ?? null) d.open = true;
      fig.dispatchEvent(new CustomEvent('cartao:revelar', { bubbles: true }));
      trocarModo('regiao');
      aplicarSelecao();
      if (!new URLSearchParams(location.search).has('area')) fig.scrollIntoView({ block: 'start' });
    }
  }

  function aplicarSelecao() {
    fig.toggleAttribute('data-com-selecao', selecao.size > 0);
    for (const [c, p] of caminhos.entries()) {
      p.toggleAttribute('data-sel', selecao.has(c));
      bolas[c].toggleAttribute('data-sel', selecao.has(c));
    }
    fig
      .querySelector('.mapa-votos-selecao')!
      .setAttribute('d', [...selecao].map((c) => caminhos[c].getAttribute('d')).join(' '));
    guardarModo();
    escreverRegiao();
  }

  const vezesEmPalavras = (r: number) =>
    r >= 1.05
      ? `${r.toLocaleString('pt-BR', { minimumFractionDigits: 1, maximumFractionDigits: 1 })} vezes a média da cidade`
      : r <= 0.95
        ? 'abaixo da média da cidade'
        : 'perto da média da cidade';

  async function escreverRegiao() {
    await Promise.all([buscar(), buscarCandidatos()]);
    if (!dados || !cartoes || fig.dataset.modo !== 'regiao') return;
    const cs = [...selecao].sort((x, y) => x - y);
    const frase = fig.querySelector<HTMLElement>('.mapa-votos-frase[data-so-modo="regiao"]')!;
    fig.querySelector<HTMLElement>('[data-regiao-vazia]')!.hidden = cs.length > 0;
    fig.querySelector<HTMLElement>('[data-regiao-resumo]')!.hidden = !cs.length;
    if (!cs.length) {
      frase.textContent = `Clique em uma ou mais ${varias} do mapa, ou busque um bairro ou uma escola, para ver em quem a região votou.`;
      return;
    }
    const validos = somar(dados.validos, cs);
    const candidatos = naRegiao(dados.lista, dados.densos, dados.validos, cs, 'candidato');
    const partidos = naRegiao(dados.lista, dados.densos, dados.validos, cs, 'partido');
    const soma = (f: (c: Cartao) => number, quais: Cartao[]) => quais.reduce((t, c) => t + f(c), 0);
    const daqui = cs.map((c) => cartoes![c]);
    const eleitores = soma((c) => c.eleitores, daqui);
    const votaram = (q: Cartao[]) => soma((c) => c.validos + c.brancos + c.nulos, q);
    const brancosNulos = (q: Cartao[]) => soma((c) => c.brancos + c.nulos, q);

    // Onde: uma escola, ou as áreas e seus bairros.
    const bairros = [...new Set(daqui.map((c) => c.bairro))];
    const onde =
      cs.length === 1
        ? `Na ${uma} de ${daqui[0].locais[0]}${daqui[0].locais.length > 1 ? ` e mais ${daqui[0].locais.length - 1}` : ''} (${daqui[0].bairro})`
        : `Nas ${cs.length} ${varias} escolhidas (${
            bairros.length <= 3 ? bairros.join(', ') : `${bairros.slice(0, 3).join(', ')} e mais ${bairros.length - 3} bairros`
          })`;
    const primeiro = candidatos[0];
    const x = dados.lista[primeiro.i];
    const p = partidos[0];
    frase.replaceChildren(
      `${onde}, ${mil(eleitores)} eleitores. ${x.genero === 'f' ? 'A mais votada foi ' : 'O mais votado foi '}`,
      el('b', undefined, x.nome),
      ` (${x.partido}), com ${pct(primeiro.fatia)} dos válidos, ${vezesEmPalavras(primeiro.razao)}. Entre os partidos, ${artigoDo(dados.lista[p.i].partido)} `,
      el('b', undefined, dados.lista[p.i].partido),
      `, com ${pct(p.fatia)}.`,
    );

    const cidade = cartoes;
    fig.querySelector<HTMLElement>('[data-regiao-numeros]')!.textContent =
      `${cs.length} ${cs.length > 1 ? varias : uma}, ${mil(validos)} votos válidos. ` +
      `Votaram ${pct(votaram(daqui) / eleitores)} dos eleitores (cidade: ${pct(votaram(cidade) / soma((c) => c.eleitores, cidade))}). ` +
      `Brancos e nulos: ${pct(brancosNulos(daqui) / votaram(daqui))} (cidade: ${pct(brancosNulos(cidade) / votaram(cidade))}).`;

    const linha = (l: NaRegiao) => {
      const y = dados!.lista[l.i];
      const li = el('li');
      const b = el('button');
      b.type = 'button';
      b.title = y.tipo === 'partido' ? `Ver o ${y.partido} no mapa` : `Ver ${y.nome} no mapa`;
      const q = el('i');
      q.style.background = dados!.cores[y.partido] ?? 'var(--linha)';
      const nome = el('span', undefined, y.tipo === 'partido' ? y.partido : y.nome);
      if (y.tipo === 'candidato') nome.append(el('small', undefined, ` ${y.partido}`));
      const numeros = el('b', undefined, `${mil(l.votos)} · ${pct(l.fatia)}`);
      numeros.append(el('small', undefined, `${vezes(l.razao)} a cidade`));
      b.append(q, nome, numeros);
      // Clicar leva ao modo Candidato, com o nome escolhido.
      b.addEventListener('click', () => {
        trocarModo('candidato');
        escolher(l.i);
      });
      li.append(b);
      return li;
    };
    fig.querySelector('[data-ranking="candidato"]')!.replaceChildren(...candidatos.slice(0, 10).map(linha));
    fig.querySelector('[data-ranking="partido"]')!.replaceChildren(...partidos.slice(0, 8).map(linha));
    // Os de cima já aparecem no ranking: aqui entram os outros.
    const dez = new Set(candidatos.slice(0, 10).map((l) => l.i));
    const acima = acimaDaMedia(candidatos.filter((l) => !dez.has(l.i)), validos, 5);
    fig.querySelector<HTMLElement>('[data-acima]')!.hidden = !acima.length;
    fig.querySelector('[data-ranking="acima"]')!.replaceChildren(...acima.map(linha));
  }

  ligarCandidato();
  ligarRegiao();
}

for (const fig of todos('[data-mapa-votos]')) ligar(fig);
