// O mapa das casas (gaveta Casas), do lado da página: o balão, o painel da casa escolhida, a conta
// em cima do mapa e o realce entre o mapa, a lista e as regiões. As contas vêm de filtros.ts, que
// pinta o mapa (data-passa e data-hoje em cada casa; data-acesas e data-hoje no mapa); o clique de
// cada casa é o mesmo dos botões da lista, o "Só em…". Duas vistas no mesmo SVG: o Contorno, fora de
// escala, e a BH inteira, em escala, com zoom na regional escolhida.
import { A_PE, minutosAPe, nomeDoDia, semAcento, textoDaAgenda, utmDe } from '../lib/mapaCasas';
import { escala, pegar, todos } from './dom';
import {
  PERTO,
  aoFiltrar,
  casaDoMapa,
  escolherPerto,
  programasDaCasa,
  quandoEscolhido,
  regiaoEscolhida,
  tirarCasa,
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
  balaoEm(regiao, [
    nome,
    regiao.dataset.moradores ? milhares(Number(regiao.dataset.moradores)) : '',
    casas ? `${casas} ${casas === 1 ? 'casa' : 'casas'} nestes filtros` : 'Nenhuma casa nestes filtros',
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
const ZOOM_PERTO = 2;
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
  svg.classList.toggle('perto', zoom >= ZOOM_PERTO);
  caixa = [x, y, w, h];
}

/** A caixa da regional, com folga, na proporção do quadro; o zoom para em 8 vezes. */
function caixaDaRegiao(nome: string): Caixa {
  // O "perto de": os 15 minutos a pé em volta do ponto, com folga.
  if (nome.startsWith(PERTO) && origem) {
    const r = raio * 1.5;
    return emCaixa(origem.x - r, origem.y - r, origem.x + r, origem.y + r);
  }
  const regiao = regioesDaCidade.find((r) => r.dataset.regiao === nome);
  if (!regiao) return inteira;
  const [x0, y0, x1, y1] = regiao.dataset.caixa!.split(' ').map(Number);
  return emCaixa(x0, y0, x1, y1);
}

function emCaixa(x0: number, y0: number, x1: number, y1: number): Caixa {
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
    if (regiaoEscolhida() || origem) irPara(caixaDaRegiao(regiaoEscolhida() || PERTO));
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
  if (vista === 'cidade') irPara(regiao || origem ? caixaDaRegiao(regiao || PERTO) : inteira);
}

document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') esconder();
});
// Com a tela de outro tamanho, a posição do balão já não vale.
addEventListener('resize', esconder);

// Perto de mim ------------------------------------------------------------------------------------
// A pessoa escolhe um bairro, uma estação ou um ponto (ou pede a localização do aparelho, que fica só
// neste navegador), e o mapa mostra as casas a 15 minutos a pé: o círculo na BH inteira, o zoom e o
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
const casasNaCidade = todos<HTMLElement>('.vista-cidade .casa').map((m) => ({
  nome: m.dataset.casa!,
  x: Number(m.dataset.cx),
  y: Number(m.dataset.cy),
}));
type Lugar = { nome: string; x: number; y: number };
let origem: Lugar | null = null;
/** De longe demais, nada a 15 minutos: o ponto fica no mapa, sem filtrar a agenda. */
let semCasaPerto = false;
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
    casasNaCidade.map((c): [string, number] => [c.nome, minutosAPe(Math.hypot(c.x - lugar.x, c.y - lugar.y) * metros)]),
  );
  const aPe = [...minutosDe].filter(([, m]) => m <= A_PE.minutos).map(([nome]) => nome);
  semCasaPerto = aPe.length === 0;
  desenharOrigem();
  if (vista !== 'cidade') mudarVista('cidade');
  if (semCasaPerto) {
    const [nome, m] = [...minutosDe].sort((a, b) => a[1] - b[1])[0] ?? ['', 0];
    avisar(`Nenhuma casa do mapa a ${A_PE.minutos} minutos a pé. A mais perto: ${nome}, a uns ${m} minutos.`);
    escolherPerto('', []);
    irPara(caixaDaRegiao(PERTO));
    return;
  }
  avisar('');
  escolherPerto(rotulo, aPe);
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
    if (origem) {
      const tinha = !semCasaPerto;
      tirarPerto();
      if (tinha) escolherPerto('', []);
      else irPara(inteira);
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
  const regiao = regiaoEscolhida();
  if (!origem || regiao.startsWith(PERTO)) return;
  if (regiao === '' && semCasaPerto) return;
  tirarPerto();
}

// A semana no mapa --------------------------------------------------------------------------------
// Uma régua de sete dias embaixo do mapa, com quantas casas têm programa em cada um (os filtros de
// agora, fora o do dia). Passar por um dia acende só as casas dele; o botão de tocar passa a semana
// inteira, um dia por vez, e o clique escolhe o dia na agenda, como o "Hoje" e o calendário.

const regua = figura?.querySelector<HTMLElement>('.mapa-semana');
const botoesDoDia = regua ? todos<HTMLButtonElement>('[data-semana-dia]', regua) : [];
const passar = regua?.querySelector<HTMLButtonElement>('[data-semana-passar]');
/** O dia que a régua mostra no mapa agora, de 0 (hoje) a 6; -1 é nenhum. */
let diaNaTela = -1;
let passando = 0;
const PASSO = 900;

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

function parar() {
  clearTimeout(passando);
  passando = 0;
  passar?.setAttribute('aria-pressed', 'false');
}

function passarASemana(k = 0) {
  passar?.setAttribute('aria-pressed', 'true');
  verDia(k);
  // No último dia, espera um pouco mais e volta para o mapa de agora.
  passando = window.setTimeout(() => {
    if (k < 6) return passarASemana(k + 1);
    parar();
    verDia(-1);
  }, k < 6 ? PASSO : PASSO * 2);
}

passar?.addEventListener('click', () => {
  if (passando) {
    parar();
    verDia(-1);
  } else {
    esconder();
    passarASemana();
  }
});

for (const botao of botoesDoDia) {
  const k = Number(botao.dataset.semanaDia);
  const entrar = () => {
    parar();
    verDia(k);
  };
  botao.addEventListener('pointerenter', entrar);
  botao.addEventListener('focus', entrar);
  botao.addEventListener('pointerleave', () => !passando && verDia(-1));
  botao.addEventListener('blur', () => !passando && verDia(-1));
  // O clique escolhe o dia na agenda; de novo, tira. Hoje é o "Hoje" dos filtros.
  botao.addEventListener('click', () => {
    parar();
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

// A conta em cima do mapa -------------------------------------------------------------------------

function contar() {
  const conta = figura?.querySelector('[data-mapa-conta]');
  if (!figura || !conta) return;
  const { acesas = '0', total = '0', hoje = '0', filtrado } = figura.dataset;
  const casas = `${total} ${total === '1' ? 'casa' : 'casas'}`;
  // A bolha do Centro conta as casas de dentro da avenida que acendem com os filtros (ou no dia
  // que a régua mostra).
  const deDentro = todos('.vista-cidade .casa.de-dentro', figura);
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
    const acesasAqui = todos<HTMLElement>('.vista-cidade .casa:not(.apagada)', figura)
      .map((c) => [c.dataset.casa!, minutosDe.get(c.dataset.casa!) ?? 99] as const)
      .sort((a, b) => a[1] - b[1]);
    const n = acesasAqui.length;
    const maisPerto = acesasAqui[0] ? ` · a mais perto: ${acesasAqui[0][0]}, ${acesasAqui[0][1]} min` : '';
    conta.innerHTML = `<b>${n}</b> ${n === 1 ? 'casa' : 'casas'} a até ${A_PE.minutos} min a pé de ${origem.nome}${maisPerto}`;
    return;
  }
  // Sem "com programa" na conta das acesas: o mapa também acende as casas que só têm a programação
  // do mês no portal.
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
  pintarRegua();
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
  abrirGavetaDe('cultura-agenda');
});
