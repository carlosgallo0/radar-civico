// O céu da capa: um arco discreto, do nascer ao pôr do sol, no céu livre entre o texto e a serra.
// De dia, o sol anda por ele da esquerda (leste) para a direita; de noite, a lua, com o mesmo desenho
// do botão de claro e escuro, faz o mesmo caminho, do pôr do sol ao nascer seguinte. Ao passar o mouse (ou tocar),
// um balão conta mais. Vale para todas as instâncias: é sempre o céu de BH.
import { type Arco, crista, desenhoDoArco, encaixar, pontoDoArco, pontosDoRelevo } from '../lib/arco';
import { alturaDoSol, lua, meiaNoite, nascerEPor } from '../lib/ceu';
import { escala, naPagina } from './dom';

const capa = document.querySelector<HTMLElement>('.capa')!;
const astro = document.querySelector<HTMLButtonElement>('#astro')!;
const balao = document.querySelector<HTMLElement>('#balao-do-ceu')!;
const arcoDoCeu = document.querySelector<SVGSVGElement>('#arco-do-ceu')!;
const trilho = arcoDoCeu.querySelector('.trilho')!;
const andado = arcoDoCeu.querySelector('.andado')!;
const fundoDoVao = arcoDoCeu.querySelector('.fundo')!;
const vao = arcoDoCeu.querySelector('.vao')!;

const DIAS = ['domingo', 'segunda', 'terça', 'quarta', 'quinta', 'sexta', 'sábado'];
const HORA = 3600e3;

/** Em Brasília: os campos de data e hora. */
function emBrasilia(d: Date) {
  const l = new Date(d.getTime() - 3 * HORA);
  return { dia: l.getUTCDate(), mes: l.getUTCMonth() + 1, semana: l.getUTCDay(), h: l.getUTCHours(), m: l.getUTCMinutes() };
}

/** "2h43" */
function hora(d: Date) {
  const { h, m } = emBrasilia(d);
  return `${h}h${String(m).padStart(2, '0')}`;
}

/** "hoje", "amanhã" ou "quinta, 17/12". */
function dia(d: Date, agora: Date) {
  const dias = Math.round((meiaNoite(d).getTime() - meiaNoite(agora).getTime()) / (24 * HORA));
  if (dias === 0) return 'hoje';
  if (dias === 1) return 'amanhã';
  const { dia: dd, mes, semana } = emBrasilia(d);
  return `${DIAS[semana]}, ${dd}/${mes}`;
}

/** "13h19", ou "25 min" quando falta menos de uma hora. */
function duracao(ms: number) {
  const min = Math.round(ms / 60e3);
  if (min < 60) return `${min} min`;
  return `${Math.floor(min / 60)}h${String(min % 60).padStart(2, '0')}`;
}

let linhas: string[] = [];

// Para ver outra hora: ?ceu=2026-12-13T18:05 (hora de Brasília).
const outraHora = new URLSearchParams(location.search).get('ceu');
const fixa = outraHora ? new Date(`${outraHora}-03:00`) : undefined;

// O arco ----------------------------------------------------------------------

/** O arco não passa desta altura em relação à meia largura (menor, mais achatado). */
const ACHATAMENTO = 0.6;
/** Quanto do céu livre o arco usa: 0 rente à crista, 1 até perto do texto. */
const USO = 0.8;

let arco: Arco | undefined;
/** Onde o astro está no caminho: 0 numa ponta, 1 na outra. */
let fracao = 0.5;
/** Na abertura: até onde o fio já foi desenhado e onde o astro está agora (1 e `fracao`, parado). */
let desenhado = 1;
let andou: number | undefined;

/** O que o arco não pode cruzar: cada linha de texto da capa e a previsão do tempo inteira. */
function obstaculos(c: DOMRect) {
  const caixas: DOMRect[] = [];
  const z = escala();
  for (const el of capa.querySelectorAll('.capa-texto > :not(.previsao)')) {
    const trecho = document.createRange();
    trecho.selectNodeContents(el);
    caixas.push(...[...trecho.getClientRects()].map((r) => naPagina(r, z)));
  }
  const previsao = capa.querySelector('.previsao');
  if (previsao) caixas.push(naPagina(previsao.getBoundingClientRect(), z));
  return caixas
    .filter((b) => b.width > 0 && b.height > 0)
    .map((b) => ({ x0: b.left - c.left, y0: b.top - c.top, x1: b.right - c.left, y1: b.bottom - c.top }));
}

/** Acha o lugar do arco no céu de agora: muda com a largura da tela, a frase do dia e o relevo à vista. */
function encaixarArco() {
  const c = naPagina(capa.getBoundingClientRect());
  const serra = capa.querySelector<HTMLElement>('.serra.de-pe') ?? capa.querySelector<HTMLElement>('.serra')!;
  const s = naPagina(serra.getBoundingClientRect());
  const camadas = [...serra.querySelectorAll('path')].map((p) => pontosDoRelevo(p.getAttribute('d')!));
  const caixa = { x0: s.left - c.left, y0: s.top - c.top, x1: s.right - c.left, y1: s.bottom - c.top };
  const raio = astro.offsetWidth / 2 || 16;
  const cristaEm = crista(camadas, caixa, c.width, 4);
  const evitar = obstaculos(c);
  // Com folga: o astro passa inteiro entre o texto e a crista.
  arco = encaixar(c.width, cristaEm, evitar, {
    folga: raio + 8,
    folgaDaCrista: raio + 4,
    afundar: raio,
    achatamento: ACHATAMENTO,
    uso: USO,
    minimo: 2 * raio + 12,
    largura: 0.55,
  });
  // No céu estreito (celular, notebook baixo), aperta: o fio ainda passa abaixo do texto e acima
  // da crista, mas o astro, no pico, pode encostar no topo do morro, e o arco pode ficar só
  // no céu livre ao lado do texto.
  arco ??= encaixar(c.width, cristaEm, evitar, {
    folga: raio + 3,
    folgaDaCrista: 5,
    afundar: raio,
    achatamento: ACHATAMENTO,
    uso: USO,
    minimo: 20,
    largura: 0.4,
  });
  arcoDoCeu.setAttribute('viewBox', `0 0 ${c.width} ${c.height}`);
  fundoDoVao.setAttribute('width', String(c.width));
  fundoDoVao.setAttribute('height', String(c.height));
  // O desenho do astro vai até uns 40% da caixa; o vão deixa uns 4px de céu em volta.
  vao.setAttribute('r', String(Math.round(raio + 2)));
  desenharArco();
  if (arco && !abriu && !trocando) {
    abriu = true;
    abrir(depoisDaPintura());
  }
}

function desenharArco() {
  // Enquanto o relevo troca, o arco velho só esmaece: o novo aparece depois, desenhado do zero.
  if (trocando) return;
  arcoDoCeu.classList.toggle('visivel', !!arco);
  astro.classList.toggle('no-arco', !!arco);
  if (!arco) return;
  const onde = andou ?? fracao;
  trilho.setAttribute('d', desenhado > 0 ? desenhoDoArco(arco, desenhado) : '');
  andado.setAttribute('d', onde > 0 ? desenhoDoArco(arco, onde) : '');
  const [x, y] = pontoDoArco(arco, onde);
  vao.setAttribute('cx', x.toFixed(1));
  vao.setAttribute('cy', y.toFixed(1));
  astro.style.setProperty('--ax', `${x.toFixed(1)}px`);
  astro.style.setProperty('--ay', `${y.toFixed(1)}px`);
}

// A abertura: a serra sobe; perto do fim da subida, o fio se desenha de leste a oeste e o astro
// sai de trás da serra e corre por ele até a hora de agora, chegando com um balanço leve.
// Ao abrir a página e a cada troca de relevo (de instância, ou o duplo clique no nome do lugar),
// e nunca para quem pede menos movimento.

let abriu = false;
/** O relevo trocou e o arco está esmaecendo: nada se desenha até o novo começar a subir. */
let trocando = false;
/** Cada abertura ganha um número; a que foi passada para trás por outra para no meio. */
let vez = 0;
let relogio: ReturnType<typeof setTimeout> | undefined;
const ESPERA = 950; // ms depois da primeira pintura: a serra quase toda de pé
const SAIDA = 280; // ms: o relevo que sai cai, e o arco esmaece junto
const SUBIDA = 900; // ms depois da troca: o relevo que entra quase todo de pé
const FIO = 1400; // ms: o fio de ponta a ponta

const poucoMovimento = () => matchMedia('(prefers-reduced-motion: reduce)').matches;

/** Quanto falta para a serra da primeira pintura estar quase de pé: o script pode chegar depois dela. */
function depoisDaPintura() {
  const pintura = performance.getEntriesByType('paint')[0]?.startTime ?? performance.now();
  return Math.max(250, pintura + ESPERA - performance.now());
}

const suave = (t: number) => (t < 0.5 ? 4 * t ** 3 : 1 - (-2 * t + 2) ** 3 / 2);
/** Desacelera e passa um tiquinho do ponto, antes de assentar. */
const balanco = (t: number) => 1 + 2.2 * (t - 1) ** 3 + 1.2 * (t - 1) ** 2;

function abrir(atraso: number) {
  const esta = ++vez;
  clearTimeout(relogio);
  if (poucoMovimento()) return;
  desenhado = 0;
  andou = 0;
  astro.classList.add('chegando');
  desenharArco();
  let inicio = 0;
  const passo = (agora: number) => {
    if (esta !== vez) return;
    inicio ||= agora;
    const t = agora - inicio;
    // O astro leva mais tempo quanto mais longe vai, sem ficar lento: de 0,6 s a 1,3 s.
    const viagem = 600 + 700 * Math.min(Math.max(fracao, 0), 1);
    andou = fracao * balanco(Math.min(t / viagem, 1));
    // O fio nunca fica atrás do astro.
    desenhado = Math.max(suave(Math.min(t / FIO, 1)), andou);
    if (t >= Math.max(FIO, viagem)) {
      desenhado = 1;
      andou = undefined;
    }
    desenharArco();
    if (andou !== undefined) requestAnimationFrame(passo);
  };
  relogio = setTimeout(() => {
    astro.classList.remove('chegando');
    requestAnimationFrame(passo);
  }, atraso);
}

/** O relevo trocou: o arco e o astro esmaecem enquanto ele cai e voltam com a abertura quando o novo sobe. */
function trocarRelevo() {
  if (poucoMovimento()) return;
  vez++; // a abertura que estiver correndo para onde está
  clearTimeout(relogio);
  trocando = true;
  arcoDoCeu.classList.add('saindo');
  astro.classList.add('saindo');
  relogio = setTimeout(() => {
    trocando = false;
    desenhado = 1;
    andou = undefined;
    arcoDoCeu.classList.remove('saindo');
    astro.classList.remove('saindo', 'chegando');
    desenharArco();
    if (!arco) return; // o novo relevo não deixa lugar para o arco: o astro volta ao jeito antigo
    abriu = true;
    abrir(SUBIDA - SAIDA);
  }, SAIDA);
}

// O céu ---------------------------------------------------------------------

function olhar() {
  const agora = fixa && !Number.isNaN(fixa.getTime()) ? fixa : new Date();
  const altura = alturaDoSol(agora);
  astro.hidden = false;

  if (altura > -2) {
    // Dia: a posição sai da hora (esquerda ao nascer, direita ao pôr) e da altura do sol.
    const { nascer, por } = nascerEPor(agora);
    const meioDia = new Date((nascer.getTime() + por.getTime()) / 2);
    const pico = Math.sin(Math.max(alturaDoSol(meioDia), 1) * (Math.PI / 180));
    const x = (agora.getTime() - nascer.getTime()) / (por.getTime() - nascer.getTime());
    // A raiz abre as alturas baixas: perto do nascer e do pôr, o sol ainda aparece, raspando a crista.
    const proporcao = Math.sin(altura * (Math.PI / 180)) / pico;
    const y = Math.sign(proporcao) * Math.sqrt(Math.abs(proporcao));
    astro.dataset.astro = 'sol';
    astro.style.setProperty('--x', String(Math.min(Math.max(x, -0.02), 1.02)));
    astro.style.setProperty('--y', String(y));
    astro.classList.toggle('baixo', y < 0.4);
    fracao = x;
    // Na última hora antes do pôr do sol, o arco inteiro fica no amarelo do entardecer.
    const falta = por.getTime() - agora.getTime();
    arcoDoCeu.classList.toggle('poente', falta > 0 && falta <= HORA);
    arcoDoCeu.classList.remove('noite');

    const ontem = nascerEPor(new Date(agora.getTime() - 24 * HORA));
    const hoje = por.getTime() - nascer.getTime();
    const diferenca = Math.round((hoje - (ontem.por.getTime() - ontem.nascer.getTime())) / 60e3);
    const { dia: dd, mes } = emBrasilia(agora);
    linhas = [
      `Sol nasceu às ${hora(nascer)} e se põe às ${hora(por)}`,
      falta > 0 && falta < 3 * HORA ? `Faltam ${duracao(falta)} para o pôr do sol` : '',
      `${duracao(hoje)} de luz hoje, ${diferenca === 0 ? 'o mesmo que ontem' : `${Math.abs(diferenca)} min a ${diferenca > 0 ? 'mais' : 'menos'} que ontem`}`,
      mes === 12 && dd < 21 ? 'O dia mais longo do ano em BH é 21/12' : '',
      mes === 12 && dd === 21 ? 'Hoje é o dia mais longo do ano em BH' : '',
      mes === 6 && dd === 21 ? 'Hoje é o dia mais curto do ano em BH' : '',
      falta > 0 && falta < 2 * HORA
        ? `Dá tempo de ver o pôr do sol ${dd % 2 ? 'da Praça do Papa' : 'na orla da Pampulha'}`
        : '',
    ];
  } else {
    // Noite: a lua, com o desenho do botão de claro e escuro; a fase de hoje vai no balão.
    const l = lua(agora);
    const luz = Math.round(l.luz * 100);
    const crescendo = l.giro < 0.5;
    // A noite vai do pôr do sol ao nascer seguinte: a lua anda no arco nesse tempo.
    const deHoje = nascerEPor(agora);
    const [de, ate] =
      agora < deHoje.nascer
        ? [nascerEPor(new Date(agora.getTime() - 24 * HORA)).por, deHoje.nascer]
        : [deHoje.por, nascerEPor(new Date(agora.getTime() + 24 * HORA)).nascer];
    fracao = (agora.getTime() - de.getTime()) / (ate.getTime() - de.getTime());
    arcoDoCeu.classList.remove('poente');
    arcoDoCeu.classList.add('noite');
    astro.dataset.astro = 'lua';
    astro.classList.remove('baixo');
    linhas = [
      `${l.nome} até ${dia(l.ate, agora)}, às ${hora(l.ate)}`,
      `No céu, ${luz}% iluminada, ${crescendo ? 'crescendo' : 'minguando'}`,
      l.fase === 2 ? 'Noite clara: boa para ocupar a praça' : `Próxima lua cheia: ${dia(l.proximaCheia, agora)}, às ${hora(l.proximaCheia)}`,
      l.luz >= 0.03 && l.luz < 0.5 ? 'Aqui no sul, a lua não mente: C de crescente, D de decrescente' : '',
    ];
  }
  linhas = linhas.filter(Boolean);
  desenharArco();
  astro.setAttribute('aria-label', linhas[0]);
  if (!balao.hidden) mostrar();
}

function mostrar() {
  balao.replaceChildren(
    ...linhas.map((texto, i) => {
      const p = document.createElement(i === 0 ? 'strong' : 'span');
      p.textContent = texto;
      return p;
    }),
  );
  balao.hidden = false;
  // Em cima do astro, sem sair da capa; se não couber em cima, embaixo.
  const c = naPagina(capa.getBoundingClientRect());
  const a = naPagina(astro.getBoundingClientRect());
  const largura = balao.offsetWidth;
  const meio = a.left + a.width / 2 - c.left;
  balao.style.left = `${Math.min(Math.max(meio - largura / 2, 8), c.width - largura - 8)}px`;
  const emCima = a.top - c.top - balao.offsetHeight - 10;
  balao.style.top = `${emCima > 8 ? emCima : a.bottom - c.top + 10}px`;
}

function esconder() {
  balao.hidden = true;
}

astro.addEventListener('pointerenter', (e) => e.pointerType === 'mouse' && mostrar());
astro.addEventListener('pointerleave', (e) => e.pointerType === 'mouse' && esconder());
astro.addEventListener('blur', esconder);
// No celular não há mouse: o toque abre e fecha. Com o mouse, o clique não fecha o que o mouse abriu.
astro.addEventListener('click', (e) => {
  if ((e as PointerEvent).pointerType === 'mouse') return;
  if (balao.hidden) mostrar();
  else esconder();
});
astro.addEventListener('keydown', (e) => e.key === 'Escape' && esconder());

olhar();
setInterval(olhar, 60 * 1000);

// O arco se reencaixa quando a tela, o texto (a frase troca de hora em hora), a previsão ou o relevo mudam.
let pedidoDeEncaixe = 0;
function reencaixar() {
  cancelAnimationFrame(pedidoDeEncaixe);
  pedidoDeEncaixe = requestAnimationFrame(encaixarArco);
}
const observador = new ResizeObserver(reencaixar);
observador.observe(capa);
for (const el of capa.querySelectorAll('.capa-texto > *')) observador.observe(el);
const mudanca = new MutationObserver(reencaixar);
mudanca.observe(capa.querySelector('.capa-texto')!, { subtree: true, childList: true, characterData: true });
const relevoDePe = () => capa.querySelector<HTMLElement>('.serra.de-pe')?.dataset.relevo;
let relevo = relevoDePe();
const troca = new MutationObserver(() => {
  if (relevoDePe() === relevo) return;
  relevo = relevoDePe();
  trocarRelevo();
  reencaixar();
});
for (const serra of capa.querySelectorAll('.serra')) troca.observe(serra, { attributeFilter: ['class'] });
document.fonts.ready.then(reencaixar);
encaixarArco();
