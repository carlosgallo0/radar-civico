// O mapa das casas (gaveta Casas), do lado da página: o balão, o painel da casa escolhida, a conta
// em cima do mapa e o realce entre o mapa, a lista e as regiões. As contas vêm de filtros.ts, que
// pinta o mapa (data-passa e data-hoje em cada casa; data-acesas e data-hoje no mapa); o clique de
// cada casa é o mesmo dos botões da lista, o "Só em…". As regiões se somam, e a cada escolha o mapa se
// enquadra nelas: o zoom, o arranjo das casas que encostam e o lugar dos nomes.
import {
  A_PE, LETRA, arranjar, calorDasRegioes, numeroCurto, colocarNomes, enquadrar, livre, prender, zoomEm, minutosAPe, nomeDoDia, semAcento, textoDaAgenda, utmDe,
  type Caixa, type Ponto, type Quadro,
} from '../lib/mapaCasas';
import { escala, pegar, todos } from './dom';
import {
  PERTO,
  aoFiltrar,
  casaDoMapa,
  escolherPerto,
  programasDaCasa,
  quandoEscolhido,
  regioesEscolhidas,
  tirarCasa,
  verOCentro,
  verODia,
} from './filtros';
import { abrirGavetaDe } from './gavetas';

const figura = document.querySelector<HTMLElement>('.mapa-casas');
const quadro = document.querySelector<HTMLElement>('.mapa-quadro');
const balao = document.querySelector<HTMLElement>('#mapa-balao');
const painel = document.querySelector<HTMLElement>('#casa-painel');
// O mapa é o SVG do quadro: há ícones em SVG em volta dele (o botão da localização, a legenda).
const svg = figura?.querySelector<SVGSVGElement>('.mapa-quadro > svg');

const toque = matchMedia('(pointer: coarse)');
/** Distância entre o balão e a casa, em px. */
const FOLGA = 8;
/** Quantos programas o painel lista; o resto, na agenda. */
const NO_PAINEL = 5;

const marcas = todos<HTMLElement>('.mapa-casas .casa');
const marcaPorNome = new Map(marcas.map((m) => [m.dataset.casa!, m]));
const marcaDe = (nome: string) => marcaPorNome.get(nome);
const regioesDoMapa = [...document.querySelectorAll<SVGPathElement>('.mapa-casas .regiao')];
/** Os botões da lista ao lado do mapa, pelo nome da casa. */
const naLista = new Map(
  todos<HTMLElement>('.onde .casas-lista [data-casa-botao]').map((b) => [b.dataset.casaBotao!, b]),
);

function acao(casa: HTMLElement) {
  const verbo = toque.matches ? 'Toque' : 'Clique';
  if (casa.dataset.n === '0') return `${verbo} para abrir o site ↗`;
  return casa.getAttribute('aria-pressed') === 'true'
    ? `${verbo} de novo para tirar`
    : `${verbo} para ver a agenda dela`;
}

// O balão ---------------------------------------------------------------------------------------

/** Escreve o balão e o põe em cima (ou embaixo) do que está na tela, onde quer que esteja o zoom. */
function balaoEm(alvo: Element, linhas: [string, string, string, string]) {
  if (!quadro || !balao) return;
  const [titulo, onde, agenda, rodape] = linhas;
  pegar('strong', balao).textContent = titulo;
  pegar('[data-balao="bairro"]', balao).textContent = onde;
  pegar('[data-balao="agenda"]', balao).textContent = agenda;
  pegar('small', balao).textContent = rodape;
  balao.hidden = false;
  // As caixas da tela vêm na escala da tela; o balão mora na da página (no computador, 80%).
  const z = escala();
  const q = quadro.getBoundingClientRect();
  const c = alvo.getBoundingClientRect();
  const largura = quadro.clientWidth;
  const x = (c.x + c.width / 2 - q.x) / z;
  const y = (c.y + c.height / 2 - q.y) / z;
  const r = Math.min(c.width, c.height) / 2 / z;
  const { offsetWidth: w, offsetHeight: h } = balao;
  // Em cima da casa; sem espaço no alto, embaixo. Nunca para fora do quadro dos lados.
  const acima = y - r - FOLGA - h;
  balao.style.top = `${acima >= 0 ? acima : y + r + FOLGA}px`;
  balao.style.left = `${Math.min(Math.max(x - w / 2, 0), largura - w)}px`;
}

function mostrar(casa: HTMLElement) {
  const d = casa.dataset;
  const n = Number(d.n);
  // Com um dia na tela (a régua da semana), o balão conta aquele dia; senão, o do anel.
  const noDia = diaNaTela >= 0 ? Number(d.semana?.split(',')[diaNaTela] ?? 0) : Number(d.hoje ?? 0);
  const dia = diaNaTela >= 0 ? nomes()[diaNaTela].semData : nomeDoAnel().semData;
  // Com um "perto de" escolhido, o balão diz quanto se anda até a casa.
  const aPe = origem && minutosDe.has(d.casa ?? '') ? `${minutosDe.get(d.casa ?? '')} min a pé` : '';
  balaoEm(casa.querySelector('.fundo') ?? casa, [
    d.casa ?? '',
    [d.bairro, aPe].filter(Boolean).join(' · '),
    textoDaAgenda(n, Number(d.passa ?? n), noDia, dia),
    [d.grupo, acao(casa)].filter(Boolean).join(' · '),
  ]);
}

const milhares = (n: number) => `${Math.round(n / 1000).toLocaleString('pt-BR')} mil moradores`;
function mostrarRegiao(regiao: SVGPathElement) {
  const nome = regiao.dataset.regiao!;
  const casas = Number(figura?.querySelector(`[data-regiao-conta="${nome}"]`)?.textContent ?? 0);
  const verbo = toque.matches ? 'Toque' : 'Clique';
  const calor = comCalor ? calorAgora[nome] : undefined;
  const programas = calor
    ? calor.programas
      ? `${calor.programas} ${calor.programas === 1 ? 'programa' : 'programas'}: ${numeroCurto(calor.porCemMil)} por 100 mil moradores · ${Math.round(calor.parteGratis * 100)}% grátis`
      : 'Nenhum programa nestes filtros'
    : '';
  balaoEm(regiao, [
    nome,
    regiao.dataset.moradores ? milhares(Number(regiao.dataset.moradores)) : '',
    programas ||
      (casas ? `${casas} ${casas === 1 ? 'casa' : 'casas'} nestes filtros` : 'Nenhuma casa nestes filtros'),
    regiao.getAttribute('aria-pressed') === 'true' ? `${verbo} para tirar do mapa` : `${verbo} para somar ao mapa`,
  ]);
}

function esconder() {
  if (balao) balao.hidden = true;
}

/** A casa em destaque no mapa e na lista, ao mesmo tempo. */
function realcar(nome: string, sim: boolean) {
  marcaDe(nome)?.classList.toggle('realce', sim);
  naLista.get(nome)?.classList.toggle('realce', sim);
}

for (const casa of marcas) {
  const nome = casa.dataset.casa!;
  const entrar = () => {
    mostrar(casa);
    realcar(nome, true);
  };
  const sair = () => {
    esconder();
    realcar(nome, false);
  };
  casa.addEventListener('pointerenter', entrar);
  casa.addEventListener('pointerleave', sair);
  casa.addEventListener('focus', entrar);
  casa.addEventListener('blur', sair);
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

// Passar pela lista acende a casa no mapa, com o balão.
for (const [nome, botao] of naLista) {
  if (!marcaDe(nome)) continue;
  botao.addEventListener('pointerenter', () => {
    realcar(nome, true);
    const casa = marcaDe(nome)!;
    // A casa de dentro da avenida, de longe, está escondida na bolha do Centro.
    if (casa.getBoundingClientRect().width > 0) mostrar(casa);
  });
  botao.addEventListener('pointerleave', () => {
    realcar(nome, false);
    esconder();
  });
}

// Passar por uma região (o botão ou ela no mapa) apaga as outras um instante.
for (const botao of todos<HTMLElement>('.mapa-casas [data-regiao-botao]:not([data-regiao-botao=""])')) {
  const regiao = botao.dataset.regiaoBotao!;
  botao.addEventListener('pointerenter', () => {
    svg?.classList.add('realce-regiao');
    for (const m of marcas) m.classList.toggle('na-regiao', m.dataset.regional === regiao);
    for (const r of regioesDoMapa) r.classList.toggle('na-regiao', r.dataset.regiao === regiao);
    if (botao instanceof SVGPathElement) mostrarRegiao(botao);
  });
  botao.addEventListener('pointerleave', () => {
    svg?.classList.remove('realce-regiao');
    if (botao instanceof SVGPathElement) esconder();
  });
}

// O enquadramento --------------------------------------------------------------------------------

const LARGURA = Number(svg?.viewBox.baseVal.width ?? 560);
const ALTURA = Number(svg?.viewBox.baseVal.height ?? 460);
/** A partir de quanto zoom as casas de dentro da avenida aparecem, no lugar da bolha do Centro. */
const ZOOM_PERTO = 2;
/** E a partir de quanto os nomes dos bairros entram, onde houver lugar. */
const ZOOM_BAIRROS = 4;
/** O mapa de calor está ligado? (O botão "Por morador"; a conta, mais embaixo.) */
let comCalor = false;
let calorAgora: ReturnType<typeof calorDasRegioes> = {};
const nomesDosBairros = todos<HTMLElement>('[data-bairro-nome]', figura ?? document);
const semMovimento = matchMedia('(prefers-reduced-motion: reduce)');
const inteira: Quadro = [0, 0, LARGURA, ALTURA];
const anel: Ponto[] = JSON.parse(figura?.dataset.avenida ?? '[]');
const centro: Ponto = JSON.parse(figura?.dataset.centro ?? '[0,0]');

/** Cada casa no lugar real, e onde ela está no desenho agora. */
const casasNoMapa = marcas.map((el) => ({
  el,
  nome: el.dataset.casa!,
  x0: Number(el.dataset.cx),
  y0: Number(el.dataset.cy),
  r: Number(el.dataset.r),
  dentro: el.classList.contains('de-dentro'),
  guia: figura!.querySelector<SVGLineElement>(`[data-guia-de="${CSS.escape(el.dataset.casa!)}"]`),
  em: [Number(el.dataset.cx), Number(el.dataset.cy)] as Ponto,
}));
type Lugares = Map<string, Ponto>;

/** Onde cada casa fica num zoom, para nenhuma encostar em outra: de perto, quase todas no lugar real.
 * De longe, as de dentro da avenida não contam: quem aparece é a bolha do Centro. */
const arranjos = new Map<number, Lugares>();
function arranjoPara(zoom: number): Lugares {
  const chave = Math.round(zoom * 10) / 10;
  let lugares = arranjos.get(chave);
  if (!lugares) {
    const naTela = casasNoMapa
      .filter((c) => chave >= ZOOM_PERTO || !c.dentro)
      .map(({ nome, x0, y0, r, dentro }) => ({ nome, x0, y0, dentro, r: r / Math.sqrt(chave) }));
    lugares = new Map(arranjar(naTela, anel, centro, LARGURA, ALTURA, 150, 2 / chave).map((c) => [c.nome, [c.x, c.y]]));
    arranjos.set(chave, lugares);
  }
  return lugares;
}

let quadroAgora: Quadro = inteira;
/** Num mapa estreito, como no celular, os nomes crescem para continuar legíveis (e cabem menos). */
let letra = 1;
let animacao = 0;

function pintarQuadro([x, y, w, h]: Quadro) {
  if (!svg) return;
  svg.setAttribute('viewBox', `${x.toFixed(2)} ${y.toFixed(2)} ${w.toFixed(2)} ${h.toFixed(2)}`);
  const zoom = LARGURA / w;
  // As casas crescem devagar com o zoom: de perto, maiores; nunca do tamanho da regional.
  svg.style.setProperty('--k', String(1 / Math.sqrt(zoom)));
  // Os nomes ficam do mesmo tamanho em qualquer zoom.
  svg.style.setProperty('--iz', String(letra / zoom));
  svg.classList.toggle('perto', zoom >= ZOOM_PERTO);
  svg.classList.toggle('com-zoom', zoom > 1.01);
  quadroAgora = [x, y, w, h];
  pintarBotoesDeZoom(zoom);
}
function porCasa(c: (typeof casasNoMapa)[number], [x, y]: Ponto) {
  c.em = [x, y];
  c.el.style.setProperty('--x', `${x.toFixed(2)}px`);
  c.el.style.setProperty('--y', `${y.toFixed(2)}px`);
}

function irPara(alvo: Quadro) {
  cancelAnimationFrame(animacao);
  esconder();
  // O mapa anda debaixo do mouse: o realce de quem estava embaixo dele não vale mais.
  svg?.classList.remove('realce-regiao');
  svg?.classList.add('andando');
  const lugares = arranjoPara(LARGURA / alvo[2]);
  const de = quadroAgora;
  const partida = casasNoMapa.map((c) => c.em);
  const pintar = (e: number) => {
    pintarQuadro(de.map((v, i) => v + (alvo[i] - v) * e) as Quadro);
    casasNoMapa.forEach((c, i) => {
      const [x, y] = lugares.get(c.nome) ?? [c.x0, c.y0];
      porCasa(c, [partida[i][0] + (x - partida[i][0]) * e, partida[i][1] + (y - partida[i][1]) * e]);
    });
    if (e === 1) chegar();
  };
  // Com a gaveta fechada ninguém vê o caminho.
  if (semMovimento.matches || !figura?.offsetParent) return pintar(1);
  const inicio = performance.now();
  const passo = (agora: number) => {
    // O primeiro quadro pode vir com a hora de antes do início (aba em segundo plano): de 0 a 1.
    const t = Math.min(1, Math.max(0, (agora - inicio) / 450));
    pintar(t < 0.5 ? 2 * t * t : 1 - (-2 * t + 2) ** 2 / 2);
    if (t < 1) animacao = requestAnimationFrame(passo);
  };
  animacao = requestAnimationFrame(passo);
}

/** Parado no quadro novo: as linhas de quem saiu do lugar e os nomes, onde houver lugar. */
function chegar() {
  if (!svg) return;
  letra = Math.min(1.7, Math.max(1, (0.9 * LARGURA) / (svg.clientWidth || LARGURA)));
  pintarQuadro(quadroAgora);
  const [qx, qy, w] = quadroAgora;
  const zoom = LARGURA / w;
  const perto = zoom >= ZOOM_PERTO;
  // As contas dos nomes são na medida deles: com a letra maior, o quadro é que fica menor.
  const escalaDosNomes = zoom / letra;
  const [largura, altura] = [LARGURA / letra, ALTURA / letra];
  const naTela = (x: number, y: number): Ponto => [(x - qx) * escalaDosNomes, (y - qy) * escalaDosNomes];
  const visiveis = casasNoMapa.filter((c) => perto || !c.dentro);
  for (const c of casasNoMapa) {
    const saiu = visiveis.includes(c) && Math.hypot(c.em[0] - c.x0, c.em[1] - c.y0) * zoom > 9;
    c.guia?.toggleAttribute('data-oculto', !saiu);
    c.guia?.setAttribute('x2', String(c.em[0]));
    c.guia?.setAttribute('y2', String(c.em[1]));
  }
  const circulos = visiveis.map((c) => {
    const [x, y] = naTela(...c.em);
    return { x, y, r: (c.r * Math.sqrt(zoom)) / letra };
  });
  if (!perto) {
    const [x, y] = naTela(...centro);
    circulos.push({ x, y: y + 6 / letra, r: 24 / letra });
  }
  const ocupadas: Caixa[] = [];
  if (origem) {
    // O nome de onde se parte fica em cima do ponto: os outros desviam dele.
    const [x, y] = naTela(origem.x, origem.y);
    const meia = (origem.nome.length * LETRA) / 2 + 4;
    ocupadas.push({ x0: x - meia, y0: y - 16, x1: x + meia, y1: y + 4 });
  }
  const livreAqui = (c: Caixa) => livre(c, circulos, ocupadas, largura, altura);

  // Primeiro as praças e os lugares, depois as avenidas, o metrô e, com o que sobrar, as regionais.
  const refs = todos<HTMLElement>('[data-ref]', figura!).map((el) => {
    const [x, y] = naTela(Number(el.dataset.cx), Number(el.dataset.cy));
    return { el, nome: el.dataset.ref!, x, y };
  });
  const cabe = (r: { x: number; y: number }) => perto && r.x > 0 && r.x < largura && r.y > 0 && r.y < altura;
  const escrever = (quais: typeof refs) => {
    const dentroDoQuadro = quais.filter(cabe);
    const lugares = colocarNomes(dentroDoQuadro, circulos, ocupadas, largura, altura);
    for (const r of quais) {
      const lugar = lugares[dentroDoQuadro.indexOf(r)];
      const texto = r.el.querySelector('text')!;
      const fio = r.el.querySelector('.fio')!;
      texto.toggleAttribute('data-oculto', !lugar);
      fio.toggleAttribute('data-oculto', !lugar?.fio);
      if (!lugar) continue;
      texto.setAttribute('x', String(lugar.dx));
      texto.setAttribute('y', String(lugar.dy));
      texto.setAttribute('text-anchor', lugar.ancora);
      if (lugar.fio) {
        fio.setAttribute('x2', String(lugar.fio[0]));
        fio.setAttribute('y2', String(lugar.fio[1]));
      }
    }
  };
  const ehMetro = (r: (typeof refs)[number]) => r.el.classList.contains('metro');
  escrever(refs.filter((r) => !ehMetro(r)));
  for (const texto of figura!.querySelectorAll<SVGTextElement>('[data-avenida-nome]')) {
    const lugar = perto ? aoLongoDe(texto.dataset.avenidaNome!, escalaDosNomes, naTela, livreAqui, ocupadas) : null;
    texto.toggleAttribute('data-oculto', !lugar);
    if (lugar) texto.setAttribute('transform', `translate(${lugar.x} ${lugar.y}) rotate(${lugar.giro}) scale(${1 / escalaDosNomes})`);
  }
  escrever(refs.filter(ehMetro));
  for (const el of todos<HTMLElement>('[data-regiao-nome]', figura!)) {
    const [x, y] = naTela(Number(el.dataset.cx), Number(el.dataset.cy));
    const meia = (el.dataset.regiaoNome!.length * 7.6 + 6) / 2;
    const achado = passos.find(([dx, dy]) => {
      // Com o calor, embaixo do nome vai o número, e as casas, que recuam, podem ficar por baixo.
      const caixa = { x0: x + dx - meia, y0: y + dy - 10, x1: x + dx + meia, y1: y + dy + (comCalor ? 14 : 3) };
      const cabe = comCalor ? livre(caixa, [], ocupadas, largura, altura) : livreAqui(caixa);
      return cabe && ocupadas.push(caixa);
    });
    el.toggleAttribute('data-oculto', !achado);
    if (!achado) continue;
    el.style.setProperty('--x', `${Number(el.dataset.cx) + achado[0] / escalaDosNomes}px`);
    el.style.setProperty('--y', `${Number(el.dataset.cy) + achado[1] / escalaDosNomes}px`);
  }
  // Bem de perto, os bairros: no meio de cada um, só onde não passam por cima de nada.
  const comBairros = zoom >= ZOOM_BAIRROS;
  for (const el of nomesDosBairros) {
    if (!comBairros) {
      el.setAttribute('data-oculto', '');
      continue;
    }
    const [x, y] = naTela(Number(el.dataset.cx), Number(el.dataset.cy));
    const meia = (el.dataset.bairroNome!.length * LETRA * 0.9) / 2 + 2;
    const caixa = { x0: x - meia, y0: y - 8, x1: x + meia, y1: y + 2 };
    const cabeAqui = x > 0 && x < largura && y > 0 && y < altura && livreAqui(caixa);
    if (cabeAqui) ocupadas.push(caixa);
    el.toggleAttribute('data-oculto', !cabeAqui);
  }
  svg.classList.remove('andando');
}
/** Os desvios que o nome de uma regional pode dar até achar lugar, do menor para o maior. */
const passos = [0, 9, -9, 18, -18, 28, -28]
  .flatMap((dx) => [0, 9, -9, 18, -18, 28, -28].map((dy) => [dx, dy]))
  .sort((a, b) => Math.hypot(...a) - Math.hypot(...b));

/** Um trecho reto e livre da avenida para o nome dela, deitado ao longo dela. */
function aoLongoDe(
  nome: string,
  zoom: number,
  naTela: (x: number, y: number) => Ponto,
  livreAqui: (c: Caixa) => boolean,
  ocupadas: Caixa[],
) {
  const linha = figura!.querySelector<SVGPathElement>(`.referencias path[data-nome="${nome}"]`);
  if (!linha) return null;
  const meia = (nome.length * LETRA) / 2 / zoom;
  const total = linha.getTotalLength();
  // Do meio da avenida para as pontas.
  const tentativas = Array.from({ length: 60 }, (_, i) => total / 2 + (i % 2 ? 1 : -1) * Math.ceil(i / 2) * (total / 60));
  for (const s of tentativas) {
    if (s - meia < 0 || s + meia > total) continue;
    const [a, m, b] = [s - meia, s, s + meia].map((d) => linha.getPointAtLength(d));
    // Numa curva, o nome sairia de cima da avenida.
    if (Math.hypot((a.x + b.x) / 2 - m.x, (a.y + b.y) / 2 - m.y) * zoom > 3) continue;
    if (Math.hypot(b.x - a.x, b.y - a.y) < meia * 1.9) continue;
    const caixas = Array.from({ length: 12 }, (_, i) => {
      const [x, y] = naTela(a.x + ((b.x - a.x) * i) / 11, a.y + ((b.y - a.y) * i) / 11);
      return { x0: x - 4, y0: y - 5, x1: x + 4, y1: y + 5 };
    });
    if (!caixas.every(livreAqui)) continue;
    ocupadas.push(...caixas);
    const giro = (Math.atan2(b.y - a.y, b.x - a.x) * 180) / Math.PI;
    return { x: m.x, y: m.y, giro: giro > 90 ? giro - 180 : giro < -90 ? giro + 180 : giro };
  }
  return null;
}

/** O maior zoom em que cabem as casas das regiões escolhidas. Muitas, ou nenhuma: a BH toda. */
function quadroDe(regioes: string[]): Quadro {
  if (origem && (semCasaPerto || regioes[0]?.startsWith(PERTO))) {
    const { x, y } = origem;
    return enquadrar([[x - raio, y - raio], [x + raio, y + raio]], LARGURA, ALTURA);
  }
  if (regioes.length === 0) return inteira;
  return enquadrar(
    casasNoMapa.filter((c) => regioes.includes(c.el.dataset.regional ?? '')).map((c) => [c.x0, c.y0]),
    LARGURA,
    ALTURA,
  );
}

// Os nomes dependem do tamanho do mapa na tela, que com a gaveta fechada é zero.
if (svg) new ResizeObserver(() => svg.clientWidth && !svg.classList.contains('andando') && chegar()).observe(svg);

// A bolha do Centro leva a ele de perto.
const bolha = figura?.querySelector<SVGGElement>('.bolha-centro');
bolha?.addEventListener('click', verOCentro);
bolha?.addEventListener('keydown', (e) => {
  if (e.key !== 'Enter' && e.key !== ' ') return;
  e.preventDefault();
  verOCentro();
});

let regioesNaTela: string[] | null = null;
/** As regiões escolhidas (no mapa, nos botões ou no chip) ganham o zoom. */
function seguirRegioes() {
  const regioes = regioesEscolhidas();
  if (regioes === regioesNaTela) return;
  regioesNaTela = regioes;
  irPara(quadroDe(regioes));
}

document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') esconder();
});
// Com a tela de outro tamanho, a posição do balão já não vale.
addEventListener('resize', esconder);

// Zoom e arrasto ----------------------------------------------------------------------------------
// Os botões + e −, o Ctrl (ou ⌘) com a roda, a pinça do trackpad e a dos dedos. Com zoom, o mapa se
// arrasta com o mouse ou com dois dedos: um dedo só rola a página, como em qualquer lugar dela.
// Enquanto anda, só o quadro muda; parado, as casas se arranjam e os nomes voltam (irPara).

const PASSO_DO_ZOOM = 1.6;
const dica = figura?.querySelector<HTMLElement>('[data-zoom-dica]');
const prendido = (q: Quadro) => prender(q, LARGURA, ALTURA);

function pintarBotoesDeZoom(zoom: number) {
  const botao = (qual: string) => figura?.querySelector<HTMLButtonElement>(`[data-zoom="${qual}"]`);
  const [mais, menos, toda] = [botao('mais'), botao('menos'), botao('inteira')];
  if (mais) mais.disabled = zoom >= 7.99;
  if (menos) menos.disabled = zoom <= 1.01;
  if (toda) toda.hidden = zoom <= 1.01;
}

/** Um ponto da tela, no desenho, no quadro de agora. */
function noDesenho(cx: number, cy: number, [x, y, w, h] = quadroAgora): Ponto {
  const r = svg!.getBoundingClientRect();
  return [x + ((cx - r.left) / r.width) * w, y + ((cy - r.top) / r.height) * h];
}

let assentar = 0;
/** Um passo do gesto: o quadro na hora; o resto, quando o gesto parar. */
function mexer(q: Quadro, esperar = 0) {
  cancelAnimationFrame(animacao);
  clearTimeout(assentar);
  esconder();
  svg?.classList.add('andando');
  pintarQuadro(prendido(q));
  if (esperar) assentar = window.setTimeout(() => irPara(quadroAgora), esperar);
}

for (const botao of todos<HTMLButtonElement>('[data-zoom]', figura ?? document)) {
  botao.addEventListener('click', () => {
    const [x, y, w, h] = quadroAgora;
    const meio: Ponto = [x + w / 2, y + h / 2];
    const qual = botao.dataset.zoom;
    if (qual === 'inteira') return irPara(inteira);
    irPara(zoomEm(quadroAgora, qual === 'mais' ? PASSO_DO_ZOOM : 1 / PASSO_DO_ZOOM, meio, LARGURA, ALTURA));
  });
}

let dicaSome = 0;
function darDica(texto: string) {
  if (!dica) return;
  dica.textContent = texto;
  dica.hidden = false;
  clearTimeout(dicaSome);
  dicaSome = window.setTimeout(() => (dica.hidden = true), 1400);
}
svg?.addEventListener(
  'wheel',
  (e) => {
    // A roda sozinha rola a página; com o Ctrl (ou ⌘, ou a pinça do trackpad, que vem com o Ctrl), zoom.
    if (!e.ctrlKey && !e.metaKey) {
      return darDica(`${/Mac|iPhone|iPad/.test(navigator.platform) ? '⌘' : 'Ctrl'} + roda para aproximar`);
    }
    e.preventDefault();
    const passo = e.deltaMode === 1 ? e.deltaY * 33 : e.deltaY;
    const fator = Math.min(2, Math.max(0.5, Math.exp(-passo * 0.0025)));
    mexer(zoomEm(quadroAgora, fator, noDesenho(e.clientX, e.clientY), LARGURA, ALTURA), 220);
  },
  { passive: false },
);

// O arrasto e a pinça: cada passo compara os dedos de agora com os de antes.
const dedos = new Map<number, Ponto>();
let andou = 0;
let arrastou = false;
const meioDe = (pontos: Ponto[]): Ponto => [
  pontos.reduce((s, p) => s + p[0], 0) / pontos.length,
  pontos.reduce((s, p) => s + p[1], 0) / pontos.length,
];
const abertura = (pontos: Ponto[]) => (pontos.length < 2 ? 0 : Math.hypot(pontos[0][0] - pontos[1][0], pontos[0][1] - pontos[1][1]));

svg?.addEventListener('pointerdown', (e) => {
  if (e.pointerType === 'mouse' && e.button !== 0) return;
  dedos.set(e.pointerId, [e.clientX, e.clientY]);
  if (dedos.size === 1) {
    andou = 0;
    arrastou = false;
  }
});
svg?.addEventListener('pointermove', (e) => {
  const antes = dedos.get(e.pointerId);
  if (!antes) return;
  const pontosAntes = [...dedos.values()];
  dedos.set(e.pointerId, [e.clientX, e.clientY]);
  const pontos = [...dedos.values()];
  const pinca = pontos.length >= 2;
  // Sem zoom e com um ponteiro só, não há o que arrastar.
  if (!pinca && LARGURA / quadroAgora[2] <= 1.01) return;
  andou += Math.hypot(e.clientX - antes[0], e.clientY - antes[1]);
  // Um dedo só é da página; de lado (o que a página não rola), a dica dos dois dedos.
  if (!pinca && e.pointerType === 'touch') {
    if (andou > 24 && !arrastou) darDica('Use dois dedos para mover o mapa');
    return;
  }
  if (!arrastou) {
    if (andou < 5 && !pinca) return;
    // Daqui em diante é arrasto, não clique: o mapa segura o ponteiro até soltar.
    arrastou = true;
    for (const id of dedos.keys()) {
      try {
        svg.setPointerCapture(id);
      } catch {
        // O ponteiro já saiu (ou nunca foi da tela): segue sem segurar.
      }
    }
    svg.classList.add('arrastando');
  }
  const [a, b] = [meioDe(pontosAntes), meioDe(pontos)];
  const r = svg.getBoundingClientRect();
  const [x, y, w, h] = quadroAgora;
  let q: Quadro = [x - ((b[0] - a[0]) / r.width) * w, y - ((b[1] - a[1]) / r.height) * h, w, h];
  if (pinca && abertura(pontosAntes) > 0) {
    q = zoomEm(q, abertura(pontos) / abertura(pontosAntes), noDesenho(b[0], b[1], q), LARGURA, ALTURA);
  }
  mexer(q);
});
function soltar(e: PointerEvent) {
  if (!dedos.delete(e.pointerId) || dedos.size > 0) return;
  svg?.classList.remove('arrastando');
  if (arrastou) irPara(quadroAgora);
}
svg?.addEventListener('pointerup', soltar);
svg?.addEventListener('pointercancel', soltar);
// Depois de um arrasto, o soltar não é clique: nem na casa, nem na regional.
svg?.addEventListener(
  'click',
  (e) => {
    if (!arrastou) return;
    arrastou = false;
    e.preventDefault();
    e.stopPropagation();
  },
  true,
);

// Perto de mim ------------------------------------------------------------------------------------
// A pessoa escolhe um bairro, uma estação ou um ponto (ou pede a localização do aparelho, que fica só
// neste navegador), e o mapa mostra as casas a 15 minutos a pé: o círculo, o zoom e o
// filtro da agenda, que é uma região feita dessas casas (filtros.ts).

const formPerto = figura?.querySelector<HTMLFormElement>('.mapa-perto');
const campoPerto = formPerto?.querySelector<HTMLInputElement>('input');
const aqui = formPerto?.querySelector<HTMLButtonElement>('[data-perto-aqui]');
const avisoPerto = formPerto?.querySelector<HTMLElement>('[data-perto-aviso]');
const desenhoDoRaio = figura?.querySelector<SVGGElement>('[data-perto-raio]');
const metros = Number(formPerto?.dataset.metros ?? 71);
const raio = (A_PE.minutos * A_PE.metrosPorMinuto) / A_PE.desvio / metros;
const lugaresAPe = new Map(
  todos<HTMLOptionElement>('#perto-lugares option').map((o) => [
    semAcento(o.value),
    { nome: o.value, x: Number(o.dataset.x), y: Number(o.dataset.y) },
  ]),
);
type Lugar = { nome: string; x: number; y: number };
let origem: Lugar | null = null;
/** De longe demais, nada a 15 minutos: o ponto fica no mapa, sem filtrar a agenda. */
let semCasaPerto = false;
/** As regiões de quando o ponto entrou sem filtrar: outra escolha o tira. */
let regioesSemCasa: string[] | null = null;
let minutosDe = new Map<string, number>();

function avisar(texto: string) {
  if (!avisoPerto) return;
  avisoPerto.hidden = !texto;
  avisoPerto.textContent = texto;
}

function desenharOrigem() {
  if (!desenhoDoRaio) return;
  desenhoDoRaio.classList.toggle('ativo', !!origem);
  if (!origem) return;
  desenhoDoRaio.style.setProperty('--x', `${origem.x}px`);
  desenhoDoRaio.style.setProperty('--y', `${origem.y}px`);
  pegar('[data-perto-nome]', desenhoDoRaio).textContent = origem.nome;
}

function irDe(lugar: Lugar, rotulo = lugar.nome) {
  origem = { ...lugar, nome: rotulo };
  minutosDe = new Map(
    casasNoMapa.map((c): [string, number] => [c.nome, minutosAPe(Math.hypot(c.x0 - lugar.x, c.y0 - lugar.y) * metros)]),
  );
  const aPe = [...minutosDe].filter(([, m]) => m <= A_PE.minutos).map(([nome]) => nome);
  semCasaPerto = aPe.length === 0;
  desenharOrigem();
  avisar('');
  if (semCasaPerto) {
    const [nome, m] = [...minutosDe].sort((a, b) => a[1] - b[1])[0] ?? ['', 0];
    avisar(`Nenhuma casa do mapa a ${A_PE.minutos} minutos a pé. A mais perto: ${nome}, a uns ${m} minutos.`);
  }
  regioesSemCasa = null;
  escolherPerto(rotulo, aPe);
  regioesSemCasa = regioesEscolhidas();
}

function tirarPerto() {
  origem = null;
  semCasaPerto = false;
  minutosDe = new Map();
  desenharOrigem();
  avisar('');
  if (campoPerto) campoPerto.value = '';
}

function procurar() {
  const texto = campoPerto?.value ?? '';
  if (!texto.trim()) {
    avisar('');
    if (origem) {
      tirarPerto();
      escolherPerto('', []);
    }
    return;
  }
  const chave = semAcento(texto);
  const lugar = lugaresAPe.get(chave) ?? lugaresAPe.get(`metro ${chave}`);
  if (!lugar) return avisar(`Não achei "${texto}". Escolha um bairro, uma estação ou um ponto da lista.`);
  irDe(lugar);
}

formPerto?.addEventListener('submit', (e) => {
  e.preventDefault();
  procurar();
});
campoPerto?.addEventListener('change', procurar);
// O x do campo de busca limpa sem disparar o change.
campoPerto?.addEventListener('input', () => campoPerto.value === '' && procurar());

aqui?.addEventListener('click', () => {
  if (!('geolocation' in navigator)) return avisar('Este navegador não dá a localização.');
  aqui.disabled = true;
  avisar('Procurando onde você está…');
  navigator.geolocation.getCurrentPosition(
    ({ coords }) => {
      aqui.disabled = false;
      const [leste, norte] = utmDe(coords.latitude, coords.longitude);
      const [mx, my] = (formPerto!.dataset.meio ?? '0 0').split(' ').map(Number);
      const escalaDoMapa = Number(formPerto!.dataset.escala);
      const x = Number(formPerto!.dataset.largura) / 2 + (leste - mx) * escalaDoMapa;
      const y = Number(formPerto!.dataset.altura) / 2 - (norte - my) * escalaDoMapa;
      if (x < 0 || y < 0 || x > LARGURA || y > ALTURA) {
        return avisar('Você parece estar fora de BH. Escolha um bairro ou uma estação.');
      }
      if (campoPerto) campoPerto.value = '';
      irDe({ nome: 'você', x, y }, 'onde você está');
    },
    (erro) => {
      aqui.disabled = false;
      avisar(
        erro.code === erro.PERMISSION_DENIED
          ? 'Sem a localização. Escolha um bairro ou uma estação.'
          : 'Não deu para achar onde você está agora. Escolha um bairro ou uma estação.',
      );
    },
    { enableHighAccuracy: false, timeout: 10000, maximumAge: 60000 },
  );
});

/** Depois de cada filtro: outra região, ou o x do chip, tiram o "perto de". */
function seguirPerto() {
  const regioes = regioesEscolhidas();
  if (!origem || regioes[0]?.startsWith(PERTO)) return;
  if (semCasaPerto && (!regioesSemCasa || regioes === regioesSemCasa)) return;
  tirarPerto();
}

// A semana no mapa --------------------------------------------------------------------------------
// Uma régua de sete dias embaixo do mapa, com quantas casas têm programa em cada um (os filtros de
// agora, fora o do dia). Passar por um dia acende só as casas dele, e o clique escolhe o dia na
// agenda, como o "Hoje" e o calendário.

const regua = figura?.querySelector<HTMLElement>('.mapa-semana');
const botoesDoDia = regua ? todos<HTMLButtonElement>('[data-semana-dia]', regua) : [];
/** O dia que a régua mostra no mapa agora, de 0 (hoje) a 6; -1 é nenhum. */
let diaNaTela = -1;

const diasDaRegua = () => (figura?.dataset.dias ?? '').split(',').filter(Boolean);
function nomes() {
  const dias = diasDaRegua();
  return dias.map((dia) => nomeDoDia(dia, dias[0], dias[1]));
}
function nomeDoAnel() {
  const dias = diasDaRegua();
  return nomeDoDia(figura?.dataset.anel ?? dias[0] ?? '', dias[0], dias[1]);
}

function verDia(k: number) {
  diaNaTela = k;
  svg?.classList.toggle('na-semana', k >= 0);
  for (const m of marcas) {
    m.classList.toggle('no-dia', k >= 0 && Number(m.dataset.semana?.split(',')[k] ?? 0) > 0);
  }
  for (const b of botoesDoDia) b.classList.toggle('na-tela', Number(b.dataset.semanaDia) === k);
  contar();
}

for (const botao of botoesDoDia) {
  const k = Number(botao.dataset.semanaDia);
  const entrar = () => verDia(k);
  botao.addEventListener('pointerenter', entrar);
  botao.addEventListener('focus', entrar);
  botao.addEventListener('pointerleave', () => verDia(-1));
  botao.addEventListener('blur', () => verDia(-1));
  // O clique escolhe o dia na agenda; de novo, tira. Hoje é o "Hoje" dos filtros.
  botao.addEventListener('click', () => {
    const quando = k === 0 ? 'hoje' : diasDaRegua()[k];
    verODia(botao.getAttribute('aria-pressed') === 'true' ? '' : quando);
  });
}

/** As barras, os números e os nomes da régua, com os filtros de agora. */
function pintarRegua() {
  if (!figura || !regua) return;
  const contas = (figura.dataset.semana ?? '').split(',').map(Number);
  const maior = Math.max(1, ...contas);
  const dias = diasDaRegua();
  const quando = quandoEscolhido();
  nomes().forEach((nome, k) => {
    const botao = botoesDoDia[k];
    if (!botao) return;
    const n = contas[k] ?? 0;
    botao.style.setProperty('--altura', String(n / maior));
    pegar('[data-semana-conta]', botao).textContent = String(n);
    // "Amanhã" não cabe na régua do celular: lá, o dia da semana, como os outros.
    const nomeNaRegua = pegar('[data-semana-nome]', botao);
    if (k === 1) {
      nomeNaRegua.innerHTML = `<span class="por-extenso">${nome.curto}</span><span class="abreviado">${nomeDoDia(dias[1], '', '').curto}</span>`;
    } else nomeNaRegua.textContent = nome.curto;
    botao.classList.toggle('sem-nada', n === 0);
    botao.classList.toggle('fds', [0, 6].includes(new Date(`${dias[k]}T12:00:00Z`).getUTCDay()));
    botao.setAttribute('aria-label', `${nome.comData}: ${n} ${n === 1 ? 'casa' : 'casas'} com programa`);
    const escolhido = k === 0 ? quando === 'hoje' || quando === dias[0] : quando === dias[k];
    botao.setAttribute('aria-pressed', String(escolhido));
  });
  const legenda = figura.querySelector('[data-dia-do-anel]');
  if (legenda) legenda.textContent = nomeDoAnel().semData;
  // Com o filtro mudando no meio, o dia na tela se repinta com as contas novas.
  if (diaNaTela >= 0) verDia(diaNaTela);
}

// O calor por regional ---------------------------------------------------------------------------
// "Por morador" pinta cada regional pelos programas por 100 mil moradores, com os filtros de agora e a
// cidade toda (fora o filtro de região): onde a agenda está, para quem mora perto. O número vai
// embaixo do nome; o balão diz quanto disso é grátis.

const botaoCalor = figura?.querySelector<HTMLButtonElement>('[data-calor-botao]');
const legendaCalor = figura?.querySelector<HTMLElement>('[data-calor-legenda]');
const moradores = Object.fromEntries(regioesDoMapa.map((r) => [r.dataset.regiao!, Number(r.dataset.moradores ?? 0)]));

function pintarCalor() {
  if (!svg || !figura) return;
  svg.classList.toggle('calor', comCalor);
  botaoCalor?.setAttribute('aria-pressed', String(comCalor));
  if (legendaCalor) legendaCalor.hidden = !comCalor;
  if (!comCalor) return;
  calorAgora = calorDasRegioes(JSON.parse(figura.dataset.calor ?? '{}'), moradores);
  for (const regiao of regioesDoMapa) {
    const c = calorAgora[regiao.dataset.regiao!];
    regiao.style.setProperty('--calor', (c?.calor ?? 0).toFixed(3));
  }
  for (const texto of todos<HTMLElement>('[data-regiao-calor]', figura)) {
    texto.textContent = numeroCurto(calorAgora[texto.dataset.regiaoCalor!]?.porCemMil ?? 0);
  }
  const valores = Object.values(calorAgora);
  const comPrograma = valores.map((c) => c.porCemMil).filter((v) => v > 0);
  const total = valores.reduce((s, c) => s + c.programas, 0);
  const gratis = valores.reduce((s, c) => s + c.gratis, 0);
  pegar('[data-calor-menor]', legendaCalor!).textContent = comPrograma.length ? numeroCurto(Math.min(...comPrograma)) : '0';
  pegar('[data-calor-maior]', legendaCalor!).textContent = comPrograma.length ? numeroCurto(Math.max(...comPrograma)) : '0';
  pegar('[data-calor-gratis]', legendaCalor!).textContent = total
    ? `${total} ${total === 1 ? 'programa' : 'programas'} na cidade, ${Math.round((gratis / total) * 100)}% grátis.`
    : 'Nenhum programa nestes filtros.';
}

botaoCalor?.addEventListener('click', () => {
  comCalor = !comCalor;
  pintarCalor();
  esconder();
  // Os nomes das regionais ganham o número embaixo: outro lugar para cada um.
  if (svg?.clientWidth) chegar();
});

// A conta em cima do mapa -------------------------------------------------------------------------

function contar() {
  const conta = figura?.querySelector('[data-mapa-conta]');
  if (!figura || !conta) return;
  const { acesas = '0', total = '0', hoje = '0', filtrado } = figura.dataset;
  const casas = `${total} ${total === '1' ? 'casa' : 'casas'}`;
  // A bolha do Centro conta as casas de dentro da avenida que acendem com os filtros (ou no dia
  // que a régua mostra).
  const deDentro = todos('.casa.de-dentro', figura);
  const naBolha = (diaNaTela >= 0
    ? deDentro.filter((c) => c.classList.contains('no-dia'))
    : deDentro.filter((c) => !c.classList.contains('apagada'))
  ).length;
  const contaDaBolha = figura.querySelector('[data-bolha-conta]');
  if (contaDaBolha) contaDaBolha.textContent = String(naBolha);
  bolha?.classList.toggle('apagada', naBolha === 0);
  if (diaNaTela >= 0) {
    const n = Number((figura.dataset.semana ?? '').split(',')[diaNaTela] ?? 0);
    const quem = n === 1 ? 'casa tem' : 'casas têm';
    conta.innerHTML = `<b>${n}</b> ${quem} programa ${nomes()[diaNaTela].comData}`;
    return;
  }
  const comHoje = Number(hoje) > 0 ? ` · <b>${hoje}</b> com programa ${nomeDoAnel().semData}` : '';
  if (origem && !semCasaPerto) {
    const acesasAqui = todos<HTMLElement>('.casa:not(.apagada)', figura)
      .map((c) => [c.dataset.casa!, minutosDe.get(c.dataset.casa!) ?? 99] as const)
      .sort((a, b) => a[1] - b[1]);
    const n = acesasAqui.length;
    const maisPerto = acesasAqui[0] ? ` · a mais perto: ${acesasAqui[0][0]}, ${acesasAqui[0][1]} min` : '';
    conta.innerHTML = `<b>${n}</b> ${n === 1 ? 'casa' : 'casas'} a até ${A_PE.minutos} min a pé de ${origem.nome}${maisPerto}`;
    return;
  }
  // Sem "com programa" na conta das acesas: o mapa também acende as casas que só têm a programação
  // do mês no portal.
  const regioes = regioesEscolhidas();
  if (regioes.length > 0) {
    const nomeDelas = regioes.length > 3 ? `${regioes.length} regiões` : regioes.join(' + ');
    conta.innerHTML = `<b>${acesas} ${acesas === '1' ? 'casa' : 'casas'}</b> em ${nomeDelas}${comHoje}`;
    return;
  }
  conta.innerHTML =
    filtrado === 'true'
      ? `<b>${acesas}</b> de ${casas} nestes filtros${comHoje}`
      : `<b>${casas}</b> no mapa${comHoje}`;
}

// O painel da casa escolhida ----------------------------------------------------------------------

const SEMANA = ['dom', 'seg', 'ter', 'qua', 'qui', 'sex', 'sáb'];
const hojeISO = () => {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
};
const ddmm = (iso: string) => `${iso.slice(8, 10)}/${iso.slice(5, 7)}`;
const semana = (iso: string) => SEMANA[new Date(`${iso}T12:00:00`).getDay()];
const hora = (h: string | undefined) =>
  h ? ` · ${h.replace(/^0/, '').replace(':', 'h').replace(/h00$/, 'h')}` : '';

/** Quando é o programa, curto: "hoje · 19h", "sex 02/01 · 21h", "até 15/02". */
function quando(d: DOMStringMap, hoje: string) {
  if (d.inicio && d.inicio === hoje) return `hoje${hora(d.hora)}`;
  if (d.inicio && d.inicio > hoje) return `${semana(d.inicio)} ${ddmm(d.inicio)}${hora(d.hora)}`;
  if (d.fim && d.fim !== hoje) return `até ${ddmm(d.fim)}`;
  return d.fim ? 'último dia' : 'em cartaz';
}
/** Primeiro o que tem dia, na ordem dos dias e das horas; o que está em cartaz, no fim do dia. */
const ordem = (d: DOMStringMap, hoje: string) =>
  `${d.inicio && d.inicio > hoje ? d.inicio : hoje} ${d.inicio ? '0' : '1'} ${d.hora ?? '99'}`;

function abrirPainel(nome: string) {
  if (!painel) return;
  const casa = marcaDe(nome);
  const botao = naLista.get(nome);
  const d = casa?.dataset ?? {};
  const hoje = hojeISO();
  const programas = [...programasDaCasa(nome)].sort((a, b) =>
    ordem(a.dataset, hoje).localeCompare(ordem(b.dataset, hoje)),
  );
  const campo = (qual: string) => pegar(`[data-painel="${qual}"]`, painel);
  campo('grupo').textContent = d.grupo ?? botao?.closest('li')?.querySelector('small')?.firstChild?.textContent ?? '';
  campo('nome').textContent = nome;
  campo('bairro').textContent = d.bairro ?? '';
  const endereco = campo('endereco') as HTMLAnchorElement;
  endereco.hidden = !d.endereco;
  if (d.endereco) {
    endereco.textContent = `${d.endereco} ↗`;
    endereco.href = `https://www.openstreetmap.org/search?query=${encodeURIComponent(`${d.endereco}, Belo Horizonte`)}`;
  }
  const n = Number(d.n ?? programas.length);
  campo('conta').textContent = programas.length
    ? textoDaAgenda(Math.max(n, programas.length), programas.length, Number(d.hoje ?? 0))
    : 'Nada com os filtros de agora. Tire algum filtro para ver o resto.';
  campo('programas').replaceChildren(
    ...programas.slice(0, NO_PAINEL).map((el) => {
      const li = document.createElement('li');
      const data = document.createElement('span');
      data.className = 'quando';
      data.textContent = quando(el.dataset, hoje);
      data.classList.toggle('hoje', el.dataset.inicio === hoje);
      const titulo = el.querySelector<HTMLAnchorElement>(':scope > div:not(.bilhete) > a');
      const link = document.createElement('a');
      link.href = titulo?.href ?? '#';
      link.target = '_blank';
      link.rel = 'noopener';
      link.textContent = titulo?.textContent?.trim() ?? '';
      li.append(data, link);
      if (el.dataset.gratis) {
        const gratis = document.createElement('span');
        gratis.className = 'gratis';
        gratis.textContent = 'Grátis';
        li.append(gratis);
      }
      return li;
    }),
  );
  const agenda = pegar<HTMLButtonElement>('[data-painel-agenda]', painel);
  agenda.hidden = programas.length === 0;
  agenda.textContent = programas.length > NO_PAINEL ? `Ver os ${programas.length} na agenda ↑` : 'Ver na agenda ↑';
  const url = campo('url') as HTMLAnchorElement;
  const site = d.url ?? botao?.closest('li')?.querySelector<HTMLAnchorElement>('small a')?.href;
  url.hidden = !site;
  if (site) url.href = site;
  painel.hidden = false;
}

// Um clique em Casas filtra a agenda, que fica acima e muda de altura: a gaveta não pode sair do
// lugar debaixo do dedo. Guarda-se onde ela estava antes do clique e volta-se para lá depois.
const onde = figura?.closest<HTMLElement>('.onde');
let antes: number | null = null;
onde?.addEventListener(
  'click',
  () => {
    antes = onde.getBoundingClientRect().top;
    // O clique que não filtra (abrir um link, descer até a agenda) não deixa a conta para depois.
    setTimeout(() => (antes = null));
  },
  { capture: true },
);

let aberto = '';
function atualizar() {
  if (onde && antes !== null) {
    scrollBy({ top: onde.getBoundingClientRect().top - antes, behavior: 'instant' });
    antes = null;
  }
  seguirPerto();
  pintarCalor();
  pintarRegua();
  contar();
  seguirRegioes();
  const nome = casaDoMapa();
  if (painel && !nome) painel.hidden = true;
  if (nome) abrirPainel(nome);
  // No celular o painel fica embaixo do mapa: quem acabou de tocar numa casa desce até ele.
  if (nome && nome !== aberto && painel && toque.matches && document.activeElement?.closest('.mapa-casas')) {
    painel.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }
  aberto = nome;
}
aoFiltrar.push(atualizar);
atualizar();

painel?.querySelector('[data-painel-fechar]')?.addEventListener('click', () => {
  const nome = casaDoMapa();
  tirarCasa();
  (marcaDe(nome) ?? naLista.get(nome))?.focus({ preventScroll: true });
});
painel?.querySelector('[data-painel-agenda]')?.addEventListener('click', () => {
  abrirGavetaDe('cultura-agenda');
});
