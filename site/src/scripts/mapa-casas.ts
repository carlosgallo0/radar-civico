// O mapa das casas (gaveta Onde), do lado da página: o balão, o painel da casa escolhida, a conta
// em cima do mapa e o realce entre o mapa, a lista e as regiões. As contas vêm de filtros.ts, que
// pinta o mapa (data-passa e data-hoje em cada casa; data-acesas e data-hoje no mapa); o clique de
// cada casa é o mesmo dos botões da lista, o "Só em…". Duas vistas no mesmo SVG: o Contorno, fora de
// escala, e a BH inteira, em escala, com zoom na regional escolhida.
import { textoDaAgenda } from '../lib/mapaCasas';
import { escala, pegar, todos } from './dom';
import { aoFiltrar, casaDoMapa, programasDaCasa, regiaoEscolhida, tirarCasa } from './filtros';

const figura = document.querySelector<HTMLElement>('.mapa-casas');
const quadro = document.querySelector<HTMLElement>('.mapa-quadro');
const balao = document.querySelector<HTMLElement>('#mapa-balao');
const painel = document.querySelector<HTMLElement>('#casa-painel');
const svg = figura?.querySelector('svg');

const toque = matchMedia('(pointer: coarse)');
/** Distância entre o balão e a casa, em px. */
const FOLGA = 8;
/** Quantos programas o painel lista; o resto, na agenda. */
const NO_PAINEL = 5;

const marcas = todos<HTMLElement>('.mapa-casas .casa');
/** Cada casa tem uma marca em cada vista. */
const marcasDe = new Map<string, HTMLElement[]>();
for (const m of marcas) marcasDe.set(m.dataset.casa!, [...(marcasDe.get(m.dataset.casa!) ?? []), m]);
let vista: 'contorno' | 'cidade' = 'contorno';
/** A marca da casa na vista que está na tela. */
const marcaDe = (nome: string) =>
  marcasDe.get(nome)?.find((m) => m.closest(`.vista-${vista}`)) ?? marcasDe.get(nome)?.[0];
const regioesDaCidade = [...document.querySelectorAll<SVGPathElement>('.vista-cidade .regiao')];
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
  balaoEm(casa.querySelector('.fundo') ?? casa, [
    d.casa ?? '',
    d.bairro ?? '',
    textoDaAgenda(n, Number(d.passa ?? n), Number(d.hoje ?? 0)),
    [d.grupo, acao(casa)].filter(Boolean).join(' · '),
  ]);
}

const milhares = (n: number) => `${Math.round(n / 1000).toLocaleString('pt-BR')} mil moradores`;
function mostrarRegiao(regiao: SVGPathElement) {
  const nome = regiao.dataset.regiao!;
  const casas = Number(figura?.querySelector(`[data-regiao-conta="${nome}"]`)?.textContent ?? 0);
  const verbo = toque.matches ? 'Toque' : 'Clique';
  balaoEm(regiao, [
    nome,
    regiao.dataset.moradores ? milhares(Number(regiao.dataset.moradores)) : '',
    casas ? `${casas} ${casas === 1 ? 'casa' : 'casas'} com programa nestes filtros` : 'Nenhuma casa com programa nestes filtros',
    regiao.getAttribute('aria-pressed') === 'true' ? `${verbo} de novo para ver a BH inteira` : `${verbo} para ver de perto`,
  ]);
}

function esconder() {
  if (balao) balao.hidden = true;
}

/** A casa em destaque no mapa e na lista, ao mesmo tempo. */
function realcar(nome: string, sim: boolean) {
  for (const m of marcasDe.get(nome) ?? []) m.classList.toggle('realce', sim);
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
  if (!marcasDe.has(nome)) continue;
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

// Passar por uma região (o botão ou o nome no mapa) apaga as outras um instante.
for (const botao of todos<HTMLElement>('.mapa-casas [data-regiao-botao]')) {
  const regiao = botao.dataset.regiaoBotao!;
  botao.addEventListener('pointerenter', () => {
    svg?.classList.add('realce-regiao');
    for (const m of marcas) m.classList.toggle('na-regiao', m.dataset.regional === regiao);
    for (const r of regioesDaCidade) r.classList.toggle('na-regiao', r.dataset.regiao === regiao);
    if (botao instanceof SVGPathElement) mostrarRegiao(botao);
  });
  botao.addEventListener('pointerleave', () => {
    svg?.classList.remove('realce-regiao');
    if (botao instanceof SVGPathElement) esconder();
  });
}

// As vistas e o zoom ----------------------------------------------------------------------------

const LARGURA = Number(svg?.viewBox.baseVal.width ?? 560);
const ALTURA = Number(svg?.viewBox.baseVal.height ?? 460);
/** A partir de quanto zoom as casas de dentro da avenida aparecem, no lugar da bolha do Centro. */
const PERTO = 2;
const semMovimento = matchMedia('(prefers-reduced-motion: reduce)');
type Caixa = [number, number, number, number];
const inteira: Caixa = [0, 0, LARGURA, ALTURA];
let caixa: Caixa = inteira;
let animacao = 0;

function pintarCaixa([x, y, w, h]: Caixa) {
  if (!svg) return;
  svg.setAttribute('viewBox', `${x.toFixed(1)} ${y.toFixed(1)} ${w.toFixed(1)} ${h.toFixed(1)}`);
  const zoom = LARGURA / w;
  // As casas crescem devagar com o zoom: de perto, maiores; nunca do tamanho da regional.
  svg.style.setProperty('--k', String(1 / Math.sqrt(zoom)));
  // Os nomes das regionais ficam do mesmo tamanho em qualquer zoom.
  svg.style.setProperty('--iz', String(1 / zoom));
  svg.classList.toggle('perto', zoom >= PERTO);
  caixa = [x, y, w, h];
}

/** A caixa da regional, com folga, na proporção do quadro; o zoom para em 8 vezes. */
function caixaDaRegiao(nome: string): Caixa {
  const regiao = regioesDaCidade.find((r) => r.dataset.regiao === nome);
  if (!regiao) return inteira;
  const [x0, y0, x1, y1] = regiao.dataset.caixa!.split(' ').map(Number);
  const folga = 1.15;
  let w = Math.max((x1 - x0) * folga, LARGURA / 8);
  let h = Math.max((y1 - y0) * folga, ALTURA / 8);
  if (w / h > LARGURA / ALTURA) h = (w * ALTURA) / LARGURA;
  else w = (h * LARGURA) / ALTURA;
  return [(x0 + x1) / 2 - w / 2, (y0 + y1) / 2 - h / 2, w, h];
}

function irPara(alvo: Caixa) {
  cancelAnimationFrame(animacao);
  esconder();
  // O mapa anda debaixo do mouse: o realce de quem estava embaixo dele não vale mais.
  svg?.classList.remove('realce-regiao');
  if (semMovimento.matches) return pintarCaixa(alvo);
  const de = caixa;
  const inicio = performance.now();
  const passo = (agora: number) => {
    // O primeiro quadro pode vir com a hora de antes do início (aba em segundo plano): de 0 a 1.
    const t = Math.min(1, Math.max(0, (agora - inicio) / 450));
    const e = t < 0.5 ? 2 * t * t : 1 - (-2 * t + 2) ** 2 / 2;
    pintarCaixa(de.map((v, i) => v + (alvo[i] - v) * e) as Caixa);
    if (t < 1) animacao = requestAnimationFrame(passo);
  };
  animacao = requestAnimationFrame(passo);
}

function mudarVista(nova: typeof vista) {
  if (!svg) return;
  vista = nova;
  svg.dataset.vista = nova;
  for (const b of todos('[data-vista-botao]', figura!)) b.setAttribute('aria-pressed', String(b.dataset.vistaBotao === nova));
  esconder();
  // O Contorno é um desenho só; a BH inteira abre na regional escolhida, se houver.
  if (nova === 'contorno') {
    cancelAnimationFrame(animacao);
    pintarCaixa(inteira);
  } else {
    pintarCaixa(inteira);
    if (regiaoEscolhida()) irPara(caixaDaRegiao(regiaoEscolhida()));
  }
}
for (const b of todos('[data-vista-botao]', figura ?? document)) {
  b.addEventListener('click', () => mudarVista(b.dataset.vistaBotao as typeof vista));
}
// A bolha do Centro leva ao Contorno, que é o Centro de perto.
const bolha = figura?.querySelector<SVGGElement>('.bolha-centro');
bolha?.addEventListener('click', () => mudarVista('contorno'));
bolha?.addEventListener('keydown', (e) => {
  if (e.key !== 'Enter' && e.key !== ' ') return;
  e.preventDefault();
  mudarVista('contorno');
});

let regiaoNaTela = '';
/** Na BH inteira, a regional escolhida (aqui, nos botões ou no chip) ganha o zoom; sem ela, a cidade toda. */
function seguirRegiao() {
  const regiao = regiaoEscolhida();
  if (regiao === regiaoNaTela) return;
  regiaoNaTela = regiao;
  if (vista === 'cidade') irPara(regiao ? caixaDaRegiao(regiao) : inteira);
}

document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') esconder();
});
// Com a tela de outro tamanho, a posição do balão já não vale.
addEventListener('resize', esconder);

// A conta em cima do mapa -------------------------------------------------------------------------

function contar() {
  const conta = figura?.querySelector('[data-mapa-conta]');
  if (!figura || !conta) return;
  const { acesas = '0', total = '0', hoje = '0', filtrado } = figura.dataset;
  const casas = `${total} ${total === '1' ? 'casa' : 'casas'}`;
  // A bolha do Centro conta as casas de dentro da avenida que acendem com os filtros.
  const naBolha = todos('.vista-cidade .casa.de-dentro:not(.apagada)', figura).length;
  const contaDaBolha = figura.querySelector('[data-bolha-conta]');
  if (contaDaBolha) contaDaBolha.textContent = String(naBolha);
  bolha?.classList.toggle('apagada', naBolha === 0);
  const comHoje = Number(hoje) > 0 ? ` · <b>${hoje}</b> com programa hoje` : '';
  conta.innerHTML =
    filtrado === 'true' || acesas !== total
      ? `<b>${acesas}</b> de ${casas} com programa nestes filtros${comHoje}`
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
  agenda.textContent = programas.length > NO_PAINEL ? `Ver os ${programas.length} na agenda ↓` : 'Ver na agenda ↓';
  const url = campo('url') as HTMLAnchorElement;
  const site = d.url ?? botao?.closest('li')?.querySelector<HTMLAnchorElement>('small a')?.href;
  url.hidden = !site;
  if (site) url.href = site;
  painel.hidden = false;
}

// Um clique em Onde filtra a agenda, que fica acima e muda de altura: a gaveta não pode sair do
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
  contar();
  seguirRegiao();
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
  const agenda = pegar('#agenda');
  const gaveta = agenda.closest('details');
  if (gaveta) gaveta.open = true;
  (gaveta ?? agenda).scrollIntoView({ behavior: 'smooth' });
});
