// O painel de números dos épicos (docs/epicos/indicadores.md), primeira onda.
// Aqui ficam os números; o que eles querem dizer (título, sinal, o que vem primeiro) está em leitura.ts.
// Os números que o robô já coleta (desemprego, renda, inflação, aluguel, juros, dólar, crimes,
// reservatórios, calor, contas de BH) vêm do radar.json e se atualizam sozinhos. Os demais foram conferidos à mão na pesquisa e ficam aqui,
// sempre com data e link, até ganharem conector.
import * as agua from './bacias';
import * as rios from './qualidadeDaAgua';
import * as sinisa from './sinisa';
import { DIAS, riosNasNoticias } from './riosNasNoticias';
import { epicos, radar, type Numero, type PorAno, type SerieDaCidade, type SerieDeCrimes } from './dados';

/** Barras de comparação; a marcada é a de BH. */
export interface Barra {
  rotulo: string;
  valor: number;
  bh?: boolean;
}
/** Uma régua de 0 a `ate`, com o valor e marcas como meta ou limite da lei. */
export interface Regua {
  valor: number;
  ate: number;
  marcas: { rotulo: string; valor: number }[];
  /** Mais é melhor (esgoto tratado) ou pior (gasto com pessoal)? */
  bom: 'mais' | 'menos';
}
/** A história do número, ano a ano; com `preliminar`, o último ano ainda pode mudar. */
export interface Serie {
  titulo: string;
  anos: PorAno;
  preliminar: boolean;
  casas?: number;
  /** A fonte da série, quando não é a do número. */
  fonte?: { nome: string; url: string };
}
export interface Indicador {
  id: string;
  nome: string;
  /** O número, já escrito: "18,2%", "R$ 1.557". */
  valor: string;
  /** O que o número quer dizer, em uma frase curta. */
  diz: string;
  /** A comparação justa, numa frase. */
  compara?: string;
  quando: string;
  fonte: string;
  url: string;
  barras?: Barra[];
  /** O que separa uma barra da outra, quando os rótulos não dizem sozinhos. */
  legenda?: string;
  /** Como escrever o valor de cada barra. */
  unidade?: '%' | 'n' | 'R$' | 'x';
  regua?: Regua;
  serie?: Serie;
  /** Coletado pelo robô: muda sozinho. */
  vivo?: boolean;
  /** Uma ressalva que o leitor precisa ver. */
  cuidado?: string;
  /** Um dos mapas da água (MapaBacias.astro). */
  mapa?: 'bacias' | 'rios' | 'estacoes' | 'inundacao' | 'nascentes' | 'noticias';
  /** Os quadros da água: Capitais.astro, CaminhoDaAgua.astro e EsgotoNosRios.astro. */
  quadro?: 'capitais' | 'caminho' | 'qualidade';
}
export interface PainelDoEpico {
  epico: string;
  nome: string;
  pergunta: string;
  subtemas: { id: string; nome: string; indicadores: Indicador[] }[];
}

export const br = (v: number, casas = 0) =>
  v.toLocaleString('pt-BR', { minimumFractionDigits: casas, maximumFractionDigits: casas });
const reais = (v: number) => `R$ ${br(v)}`;
const SIDRA = (t: number) => `https://sidra.ibge.gov.br/tabela/${t}`;
const SICONFI = 'https://siconfi.tesouro.gov.br';
const SAUDE_BH =
  'https://prefeitura.pbh.gov.br/sites/default/files/estrutura-de-governo/saude/2026/11-3-26_smsa_3-rdqa-2025.pdf';
const SEJUSP = 'https://www.seguranca.mg.gov.br/index.php/transparencia/dados-abertos';
const DOC = 'https://github.com/carlosgallo0/radar-civico/blob/main/docs/epicos/indicadores.md';
export const comoEscolhemos = DOC;

// Os números ao vivo -------------------------------------------------------------------------

export const numero = (indicador: Numero['indicador'], lugar: Numero['lugar']) =>
  (radar.numeros ?? []).find((n) => n.indicador === indicador && n.lugar === lugar);
const quandoFoi = (n: Numero) =>
  /^\d{4}-\d\d-\d\d$/.test(n.referencia)
    ? new Date(`${n.referencia}T12:00`).toLocaleDateString('pt-BR', { day: 'numeric', month: 'long' })
    : n.referencia;
export const contasBH = radar.contas?.bh as
  | {
      divida?: { bruta: number; liquida: number; por_habitante: number; percentual: number; limite: number; ano: number; mes: string };
      folha?: { percentual: number; alerta: number; prudencial: number; maximo: number; ano: number; mes: string };
      orcamento?: { ano: number; mes: string; linhas: { nome: string; realizado: number; antes?: number }[] };
    }
  | undefined;

function desemprego(): Indicador | null {
  const bh = numero('desemprego', 'bh');
  if (!bh) return null;
  const mg = numero('desemprego', 'mg');
  return {
    id: 'desemprego',
    nome: 'Desemprego',
    valor: `${br(bh.valor, 1)}%`,
    diz: 'de quem procura trabalho em BH não acha',
    compara: bh.brasil !== null ? `No Brasil, ${br(bh.brasil, 1)}%. Abaixo de 5% é raro entre as capitais.` : undefined,
    quando: quandoFoi(bh),
    fonte: 'IBGE',
    url: bh.url,
    barras: [
      { rotulo: 'BH', valor: bh.valor, bh: true },
      ...(mg ? [{ rotulo: 'Minas', valor: mg.valor }] : []),
      ...(bh.brasil !== null ? [{ rotulo: 'Brasil', valor: bh.brasil }] : []),
    ],
    unidade: '%',
    vivo: true,
  };
}

function inflacao(): Indicador | null {
  const bh = numero('inflacao', 'bh');
  if (!bh) return null;
  return {
    id: 'inflacao',
    nome: 'Custo de vida',
    valor: `${br(bh.valor, 1)}%`,
    diz: 'foi quanto os preços subiram em 12 meses na Grande BH',
    compara: bh.brasil !== null ? `No Brasil, ${br(bh.brasil, 1)}%.` : undefined,
    quando: quandoFoi(bh),
    fonte: 'IBGE',
    url: bh.url,
    barras: [
      { rotulo: 'Grande BH', valor: bh.valor, bh: true },
      ...(bh.brasil !== null ? [{ rotulo: 'Brasil', valor: bh.brasil }] : []),
    ],
    unidade: '%',
    vivo: true,
  };
}

// Sem o número do robô, fica o conferido à mão na pesquisa.
function aluguel(): Indicador {
  const bh = numero('aluguel', 'bh');
  const custo = numero('inflacao', 'bh');
  if (!bh) return fixos.aluguel;
  return {
    id: 'aluguel',
    nome: 'Aluguel em 12 meses',
    valor: `${br(bh.valor, 1)}%`,
    diz: `foi a alta do aluguel na Grande BH${
      custo ? (bh.valor > custo.valor ? ', mais que a inflação' : ', menos que a inflação') : ''
    }`,
    quando: quandoFoi(bh),
    fonte: 'IBGE',
    url: bh.url,
    barras: [
      { rotulo: 'Aluguel, Grande BH', valor: bh.valor, bh: true },
      ...(custo ? [{ rotulo: 'Inflação, Grande BH', valor: custo.valor }] : []),
      ...(bh.brasil !== null ? [{ rotulo: 'Aluguel, Brasil', valor: bh.brasil }] : []),
    ],
    unidade: '%',
    vivo: true,
  };
}

function renda(): Indicador {
  const bh = numero('renda', 'bh');
  if (!bh) return fixos.renda;
  const homens = numero('renda_homens', 'bh');
  const mulheres = numero('renda_mulheres', 'bh');
  const parte = homens && mulheres ? Math.round((100 * mulheres.valor) / homens.valor) : null;
  return {
    id: 'renda',
    nome: 'Renda do trabalho',
    valor: reais(bh.valor),
    diz: 'é a renda média do trabalho em BH',
    compara: parte !== null ? `Mulheres recebem ${parte}% do que recebem os homens.` : undefined,
    quando: quandoFoi(bh),
    fonte: 'IBGE',
    url: bh.url,
    barras: [
      ...(homens ? [{ rotulo: 'Homens, BH', valor: homens.valor, bh: true }] : []),
      ...(mulheres ? [{ rotulo: 'Mulheres, BH', valor: mulheres.valor, bh: true }] : []),
      ...(bh.brasil !== null ? [{ rotulo: 'Brasil', valor: bh.brasil }] : []),
    ],
    unidade: 'R$',
    vivo: true,
  };
}

const MESES = [
  'janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho',
  'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro',
];

/** O ano corrente contra o mesmo período do ano anterior, numa frase. */
function noAnoCorrente(s: SerieDeCrimes): string | undefined {
  const p = s.parcial;
  if (!p || p.antes === 0) return undefined;
  const periodo = p.ate_mes === 1 ? `Em janeiro de ${p.ano}` : `De janeiro a ${MESES[p.ate_mes - 1]} de ${p.ano}`;
  const mudou = Math.round((100 * (p.total - p.antes)) / p.antes);
  const como =
    Math.abs(mudou) < 3 ? 'quase igual' : mudou < 0 ? `queda de ${-mudou}%` : `alta de ${mudou}%`;
  return `${periodo}, ${br(p.total)}; no mesmo período de ${p.ano - 1}, ${br(p.antes)}: ${como}.`;
}

/** A linha ano a ano; sem ela, o pior ano e o último, sem repetir quando são o mesmo. */
const desdeOPico = (s: SerieDeCrimes): Pick<Indicador, 'serie' | 'barras'> =>
  s.anos && s.anos.length > 2
    ? { serie: { titulo: 'Por ano', anos: s.anos, preliminar: false, casas: 0 }, barras: undefined }
    : {
        barras: [s.pico, { ano: s.ano, total: s.total }]
          .filter((b, i, todas) => todas.findIndex((o) => o.ano === b.ano) === i)
          .map((b) => ({ rotulo: String(b.ano), valor: b.total, bh: true })),
      };

function assassinatos(): Indicador {
  const s = radar.painel?.assassinatos;
  if (!s) return fixos.assassinatos;
  return {
    ...fixos.assassinatos,
    valor: br(s.total),
    diz: `pessoas foram assassinadas em BH em ${s.ano}: ${br(s.por_100_mil, 1)} por 100 mil moradores`,
    compara: noAnoCorrente(s),
    quando: String(s.ano),
    url: s.url,
    ...desdeOPico(s),
    unidade: 'n',
    vivo: true,
  };
}

function roubos(): Indicador {
  const s = radar.painel?.roubos;
  if (!s) return fixos.roubos;
  return {
    ...fixos.roubos,
    valor: br(s.total),
    diz: `roubos registrados em BH em ${s.ano}`,
    compara: noAnoCorrente(s),
    quando: String(s.ano),
    url: s.url,
    ...desdeOPico(s),
    unidade: 'n',
    vivo: true,
  };
}

function aguaGuardada(): Indicador {
  const r = radar.painel?.reservatorios;
  if (!r) return fixos['agua-guardada'];
  const [menor, nivel] = Object.entries(r.reservatorios).sort((a, b) => a[1] - b[1])[0] ?? [];
  const { cuidado: _, ...semAviso } = fixos['agua-guardada'];
  const antes = r.ha_um_ano;
  const nivelAntes = menor ? antes?.reservatorios[menor] : undefined;
  return {
    ...semAviso,
    valor: `${br(r.sistema, 1)}%`,
    compara: [
      antes && `Há um ano, estava em ${br(antes.sistema, 1)}%.`,
      menor && nivel < 90
        ? `${menor}, o mais baixo, está em ${br(nivel, 1)}%${nivelAntes === undefined ? '' : `; há um ano, em ${br(nivelAntes, 1)}%`}.`
        : 'Todos os reservatórios estão acima de 90%.',
    ]
      .filter(Boolean)
      .join(' '),
    quando: new Date(`${r.dia}T12:00`).toLocaleDateString('pt-BR', { day: 'numeric', month: 'long', year: 'numeric' }),
    fonte: 'ANA, acompanhamento de reservatórios',
    url: r.url,
    regua: { valor: r.sistema, ate: 100, bom: 'mais', marcas: [] },
    vivo: true,
  };
}

function calor(): Indicador {
  const c = radar.painel?.calor;
  const inteiros = (c?.anos ?? []).filter((a) => a.ate.endsWith('-12-31'));
  const ultimo = inteiros.at(-1);
  if (!c || !ultimo) return fixos.calor;
  const ateODia = (ate: string) => `${Number(ate.slice(8))}/${Number(ate.slice(5, 7))}`;
  const p = c.parcial;
  return {
    ...fixos.calor,
    valor: br(ultimo.total),
    diz: `dias chegaram a 32 °C na Pampulha em ${ultimo.ano}`,
    compara: p
      ? `Em ${p.ano}, até ${ateODia(p.ate)}, foram ${br(p.total)}; no mesmo período de ${p.ano - 1}, ${br(p.antes)}.`
      : undefined,
    quando: String(ultimo.ano),
    url: c.url,
    barras: c.anos.map((a) => ({
      rotulo: a.ate.endsWith('-12-31') ? String(a.ano) : `${a.ano}, até ${ateODia(a.ate)}`,
      valor: a.total,
      bh: true,
    })),
    vivo: true,
    // Estação parada conta menos dias quentes do que houve.
    cuidado:
      ultimo.dias_medidos < 330
        ? `A estação ficou ${365 - ultimo.dias_medidos} dias sem medir em ${ultimo.ano}.`
        : undefined,
  };
}

function juros(): Indicador | null {
  const n = numero('selic', 'br');
  if (!n) return null;
  return {
    id: 'selic',
    nome: 'Juros básicos',
    valor: `${br(n.valor, 2)}%`,
    diz: 'ao ano: é o piso do custo de pegar dinheiro emprestado',
    compara: 'Mexe com prestação, aluguel, emprego e dívida pública.',
    quando: quandoFoi(n),
    fonte: 'Banco Central',
    url: n.url,
    vivo: true,
  };
}

function dolar(): Indicador | null {
  const n = numero('dolar', 'br');
  if (!n) return null;
  return {
    id: 'dolar',
    nome: 'Dólar',
    valor: `R$ ${br(n.valor, 2)}`,
    diz: 'pesa no pão, no combustível, no remédio e na viagem',
    quando: quandoFoi(n),
    fonte: 'Banco Central',
    url: n.url,
    vivo: true,
  };
}

function divida(): Indicador | null {
  const d = contasBH?.divida;
  if (!d) return null;
  const moradores = d.bruta / d.por_habitante;
  const liquida = d.liquida / moradores;
  const mg = (radar.contas?.mg as typeof contasBH)?.divida;
  const deMinas = mg ? mg.por_habitante : 9734;
  return {
    id: 'divida',
    nome: 'Dívida por morador',
    valor: reais(d.por_habitante),
    diz: `é o que BH deve por morador. Descontado o dinheiro em caixa, ${reais(liquida)}`,
    compara: `Minas deve ${reais(deMinas)} por mineiro. Dever pouco não basta: também conta se sobra dinheiro para obra.`,
    quando: `${d.mes} de ${d.ano}`,
    fonte: 'Siconfi',
    url: SICONFI,
    barras: [
      { rotulo: 'BH, bruta', valor: d.por_habitante, bh: true },
      { rotulo: 'BH, líquida', valor: liquida, bh: true },
      { rotulo: 'Minas, bruta', valor: deMinas },
    ],
    unidade: 'R$',
    vivo: true,
  };
}

function folha(): Indicador | null {
  const f = contasBH?.folha;
  if (!f) return null;
  return {
    id: 'folha',
    nome: 'Salários cabem na receita?',
    valor: `${br(f.percentual, 1)}%`,
    diz: 'da receita da prefeitura paga o pessoal',
    compara: '12ª menor fatia entre 26 capitais.',
    quando: `${f.mes} de ${f.ano}`,
    fonte: 'Siconfi',
    url: SICONFI,
    regua: {
      valor: f.percentual,
      ate: 60,
      bom: 'menos',
      marcas: [
        { rotulo: 'alerta', valor: f.alerta },
        { rotulo: 'limite', valor: f.maximo },
      ],
    },
    vivo: true,
  };
}

function dividaNaReceita(): Indicador | null {
  const d = contasBH?.divida;
  if (!d) return null;
  return {
    id: 'divida-receita',
    nome: 'A dívida cabe na receita?',
    valor: `${br(d.percentual, 1)}%`,
    diz: `da receita do ano pagaria a dívida líquida. A lei aceita até ${br(d.limite)}%`,
    compara: '10ª menor entre 26 capitais.',
    quando: `${d.mes} de ${d.ano}`,
    fonte: 'Siconfi',
    url: SICONFI,
    vivo: true,
  };
}

/** Quanto virou investimento, de cada R$ 100, no mesmo período do ano anterior. */
export function obraAntes(): number | null {
  const linhas = contasBH?.orcamento?.linhas;
  const gastou = linhas?.find((l) => l.nome === 'Gastou')?.antes;
  const investiu = linhas?.find((l) => l.nome === 'Investiu')?.antes;
  return gastou && investiu ? (100 * investiu) / gastou : null;
}

function obra(): Indicador | null {
  const o = contasBH?.orcamento;
  const gastou = o?.linhas.find((l) => l.nome === 'Gastou')?.realizado;
  const investiu = o?.linhas.find((l) => l.nome === 'Investiu')?.realizado;
  if (!o || !gastou || !investiu) return null;
  const antes = obraAntes();
  return {
    id: 'obra',
    nome: 'Quanto vira obra',
    valor: `R$ ${br((100 * investiu) / gastou, 2)}`,
    diz: 'de cada R$ 100 gastos pela prefeitura viram investimento',
    compara: `${antes ? `No mesmo período de ${o.ano - 1}, R$ ${br(antes, 2)}. ` : ''}No ano inteiro de 2025, R$ 3,08.`,
    quando: `até ${o.mes} de ${o.ano}`,
    fonte: 'Siconfi',
    url: SICONFI,
    vivo: true,
  };
}

// Os números conferidos à mão -------------------------------------------------------------------

// Da Prefeitura: séries da cidade e o cadastro da população de rua ---------------------------

const cidade = radar.painel?.cidade;
export const daCidade = (nome: string) => cidade?.series[nome];
/** O último ano que a Prefeitura não chama de preliminar. */
export const firme = (s: SerieDaCidade) => s.anos[s.anos.length - (s.preliminar ? 2 : 1)];
const historia = (s: SerieDaCidade, titulo: string, casas = 1): Serie => ({ ...s, titulo, casas });

function bebes(): Indicador {
  const s = daCidade('bebes');
  if (!s || !cidade) return fixos.bebes;
  const [agora, fim] = [firme(s), s.anos[s.anos.length - 1]];
  return {
    ...fixos.bebes,
    valor: br(agora.valor, 1),
    compara:
      (s.preliminar ? `A conta de ${fim.ano}, ainda preliminar, dá ${br(fim.valor, 1)}. ` : '') + fixos.bebes.compara,
    quando: `${agora.ano}`,
    fonte: 'Prefeitura de BH',
    url: cidade.url,
    // As outras cidades são de 2024: só dá para comparar com o mesmo ano.
    barras: agora.ano === 2024 ? fixos.bebes.barras : undefined,
    serie: historia(s, 'Mortes a cada mil nascidos'),
    vivo: true,
  };
}

function cedo(): Indicador {
  const s = daCidade('cedo');
  if (!s || !cidade) return fixos.cedo;
  const [antes, agora] = [s.anos[0], firme(s)];
  return {
    ...fixos.cedo,
    valor: br(agora.valor),
    compara: `Eram ${br(antes.valor)} em ${antes.ano}.`,
    quando: `${agora.ano}`,
    fonte: 'Prefeitura de BH',
    url: cidade.url,
    serie: historia(s, 'Mortes por 100 mil pessoas de 30 a 69 anos', 0),
    unidade: 'n',
    vivo: true,
  };
}

function ideb(): Indicador {
  const [iniciais, finais] = [daCidade('ideb_iniciais'), daCidade('ideb_finais')];
  if (!iniciais || !finais || !cidade) return fixos.ideb;
  const [i, f] = [firme(iniciais), firme(finais)];
  const [iAntes, fAntes] = [iniciais.anos.at(-2), finais.anos.at(-2)];
  if (i.ano !== f.ano || !iAntes || !fAntes) return fixos.ideb;
  return {
    ...fixos.ideb,
    valor: `${br(i.valor, 1)} e ${br(f.valor, 1)}`,
    compara: [
      `Em ${iAntes.ano}, ${br(iAntes.valor, 1)} e ${br(fAntes.valor, 1)}.`,
      i.ano === 2025 && 'Escolas públicas do Brasil em 2025: 6,1 e 5,0.',
    ]
      .filter(Boolean)
      .join(' '),
    quando: `${i.ano}`,
    fonte: 'Inep, pela Prefeitura de BH',
    url: cidade.url,
    vivo: true,
  };
}

function reciclagem(): Indicador {
  const s = daCidade('reciclagem');
  if (!s || !cidade) return fixos.reciclagem;
  const [agora, pico] = [firme(s), s.anos.reduce((a, b) => (b.valor > a.valor ? b : a))];
  return {
    ...fixos.reciclagem,
    valor: `${br(agora.valor, 1)}%`,
    compara: `O melhor ano foi ${pico.ano}, com ${br(pico.valor, 1)}%. ${fixos.reciclagem.compara}`,
    quando: `${agora.ano}`,
    fonte: 'SLU, Prefeitura de BH',
    url: cidade.url,
    serie: historia(s, 'Parte do lixo das casas que foi reciclada'),
    unidade: '%',
    vivo: true,
  };
}

function aguaPerdida(): Indicador {
  const s = daCidade('agua_perdida');
  const fixo = fixos['agua-perdida'];
  if (!s || !cidade) return fixo;
  const agora = firme(s);
  return {
    ...fixo,
    compara: `${fixo.compara} A Prefeitura usa ${br(agora.valor, 1)}% para ${agora.ano}.`,
    serie: { ...historia(s, 'O número que a Prefeitura usa', 0), fonte: { nome: 'Prefeitura de BH', url: cidade.url } },
    unidade: '%',
  };
}

function jovens(): Indicador {
  const s = daCidade('desemprego_jovem');
  if (!s || !cidade) return fixos.jovens;
  return {
    ...fixos.jovens,
    serie: { ...historia(s, 'A média de cada ano em BH'), fonte: { nome: 'Prefeitura de BH', url: cidade.url } },
  };
}

function informal(): Indicador | null {
  const s = daCidade('informal');
  if (!s || !cidade) return null;
  const [agora, pico] = [firme(s), s.anos.reduce((a, b) => (b.valor > a.valor ? b : a))];
  return {
    id: 'informal',
    nome: 'Trabalho informal',
    valor: `${br(agora.valor)}%`,
    diz: 'de quem trabalha em BH está sem carteira, por conta própria ou ajudando a família',
    compara: `O pico foi em ${pico.ano}: ${br(pico.valor)}%.`,
    quando: `${agora.ano}`,
    fonte: 'Prefeitura de BH, com dados do IBGE',
    url: cidade.url,
    serie: historia(s, 'Parte dos trabalhadores, fora do campo', 0),
    unidade: '%',
    cuidado: 'A conta é da Prefeitura e deixa de fora os donos de empresa: não dá para comparar com a do IBGE.',
    vivo: true,
  };
}

function inundacao(): Indicador {
  const s = daCidade('inundacao');
  if (!s || !cidade) return fixos.inundacao;
  const [antes, agora] = [s.anos.at(-2), s.anos[s.anos.length - 1]];
  return {
    ...fixos.inundacao,
    valor: agua.mil(agora.valor),
    compara: (antes ? `Eram ${agua.mil(antes.valor)} em ${antes.ano}. ` : '') + fixos.inundacao.compara,
    quando: `${agora.ano}`,
    fonte: 'Prefeitura de BH, plano de saneamento',
    url: cidade.url,
    serie: historia(s, 'Moradores na mancha de inundação', 0),
    unidade: 'n',
    cuidado:
      'A Prefeitura não explica o salto: pode ser gente nova ou mapa mais completo, como em 2014. O desenho vem de outra base, o BHMap.',
    vivo: true,
  };
}

function mulher(): Indicador {
  const s = daCidade('violencia_mulher');
  if (!s || !cidade) return fixos.mulher;
  return {
    ...fixos.mulher,
    serie: {
      ...historia(s, 'Registros de violência doméstica por 100 mil mulheres, por ano', 0),
      fonte: { nome: 'Prefeitura de BH', url: cidade.url },
    },
    unidade: 'n',
  };
}

/** A contagem mudou de sistema em 2019: antes disso, não se compara. */
const FEMINICIDIO_DESDE = 2019;

function feminicidio(): Indicador | null {
  const [mortes, tentativas] = [daCidade('feminicidio'), daCidade('feminicidio_tentado')];
  if (!mortes || !tentativas || !cidade) return null;
  const agora = firme(mortes);
  const antes = mortes.anos.find((a) => a.ano === agora.ano - 1);
  const tentou = tentativas.anos.find((a) => a.ano === agora.ano);
  return {
    id: 'feminicidio',
    nome: 'Feminicídios',
    valor: br(agora.valor),
    diz: `mulheres foram mortas em BH por serem mulheres, em ${agora.ano}`,
    compara: [
      tentou && `Outras ${br(tentou.valor)} sofreram tentativa.`,
      antes && `Em ${antes.ano}, foram ${br(antes.valor)} mortes.`,
    ]
      .filter(Boolean)
      .join(' '),
    quando: `${agora.ano}`,
    fonte: 'Sejusp, pela Prefeitura de BH',
    url: cidade.url,
    serie: historia(
      { ...mortes, anos: mortes.anos.filter((a) => a.ano >= FEMINICIDIO_DESDE) },
      'Mortes por ano',
      0,
    ),
    unidade: 'n',
    vivo: true,
  };
}

const A_PE = 'A Prefeitura conta 10 minutos num passo de 4,3 km por hora. O passo mudou em 2023: não dá para comparar com antes.';
const SERVICOS_A_PE = {
  a_pe_saude: 'Posto de saúde',
  a_pe_fundamental: 'Escola pública',
  a_pe_infantil: 'Creche e pré-escola',
  a_pe_esporte: 'Esporte e lazer',
};

function servicosAPe(): Indicador | null {
  const s = daCidade('a_pe');
  if (!s || !cidade) return null;
  const agora = firme(s);
  const servicos = Object.entries(SERVICOS_A_PE)
    .map(([nome, rotulo]) => ({ rotulo, valor: daCidade(nome)?.anos.find((a) => a.ano === agora.ano)?.valor }))
    .filter((b): b is { rotulo: string; valor: number } => b.valor !== undefined)
    .sort((a, b) => a.valor - b.valor);
  const antes = s.anos.find((a) => a.ano === 2023);
  return {
    id: 'a-pe',
    nome: 'Tudo a 10 minutos a pé',
    valor: `${br(agora.valor)}%`,
    diz: 'das moradias de BH têm posto de saúde, creche, escola e esporte a até 10 minutos a pé',
    compara: [
      servicos.length > 1 && `O que mais falta por perto é ${servicos[0].rotulo.toLowerCase()}.`,
      antes && antes.ano < agora.ano && `Em ${antes.ano}, eram ${br(antes.valor)}%.`,
    ]
      .filter(Boolean)
      .join(' '),
    quando: `${agora.ano}`,
    fonte: 'Prefeitura de BH',
    url: cidade.url,
    barras: servicos.map((b) => ({ ...b, bh: true })),
    unidade: '%',
    cuidado: A_PE,
    vivo: true,
  };
}

function culturaAPe(): Indicador | null {
  const s = daCidade('cultura_a_pe');
  if (!s || !cidade) return null;
  const agora = firme(s);
  const daRegional = cidade.regionais?.cultura_a_pe;
  const regionais =
    daRegional?.ano === agora.ano
      ? Object.entries(daRegional.valores)
          .map(([rotulo, valor]) => ({ rotulo, valor, bh: true }))
          .sort((a, b) => b.valor - a.valor)
      : [];
  return {
    id: 'cultura-a-pe',
    nome: 'Cultura a 10 minutos a pé',
    valor: `${br(agora.valor)}%`,
    diz: 'das moradias de BH têm biblioteca, centro cultural ou outro espaço de graça a até 10 minutos a pé',
    compara: regionais.length ? 'Depende muito da região onde se mora.' : undefined,
    quando: `${agora.ano}`,
    fonte: 'Prefeitura de BH',
    url: cidade.url,
    barras: regionais.length ? regionais : undefined,
    unidade: '%',
    cuidado: A_PE,
    vivo: true,
  };
}

function fome(): Indicador | null {
  const s = daCidade('fome');
  if (!s || !cidade) return null;
  const agora = firme(s);
  const antes = s.anos.find((a) => a.ano === agora.ano - 1);
  return {
    id: 'fome',
    nome: 'Falta de comida',
    valor: `${br(agora.valor, 1)}%`,
    diz: 'dos moradores de BH vivem em casas onde falta comida ou a comida é pouca',
    compara: antes && `Em ${antes.ano}, eram ${br(antes.valor, 1)}%.`,
    quando: `${agora.ano}`,
    fonte: 'Prefeitura de BH, com dados do IBGE',
    url: cidade.url,
    // Minas e Brasil: moradores, insegurança moderada mais grave em 2024 (SIDRA, tabela 9552).
    barras:
      agora.ano === 2024
        ? [
            { rotulo: 'BH', valor: agora.valor, bh: true },
            { rotulo: 'Minas', valor: 5.2 },
            { rotulo: 'Brasil', valor: 7.7 },
          ]
        : undefined,
    unidade: '%',
    cuidado: 'É o que o IBGE chama de insegurança alimentar moderada ou grave. A amostra de BH é pequena.',
    vivo: true,
  };
}

function rua(): Indicador {
  const r = radar.painel?.rua;
  const antes = r?.anos.at(-2);
  const agora = r?.anos.at(-1);
  if (!r || !antes || !agora) return fixos.rua;
  const mes = new Date(`${r.mes}-15T12:00`).toLocaleDateString('pt-BR', { month: 'long', year: 'numeric' });
  const onde = Object.entries(r.regionais)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 2)
    .map(([regional, n]) => `${regional} (${br(n)})`);
  const doisAnos = daCidade('rua_dois_anos')?.anos.at(-1);
  return {
    ...fixos.rua,
    valor: br(agora.valor),
    diz: `pessoas em situação de rua estavam no cadastro social de BH em ${mes}`,
    compara: `Eram ${br(antes.valor)} em ${antes.ano}. As regiões com mais gente são ${onde.join(' e ')}.`,
    quando: mes,
    url: r.url,
    serie: { anos: r.anos, preliminar: false, titulo: `No cadastro, em ${mes.split(' ')[0]} de cada ano`, casas: 0 },
    unidade: 'n',
    cuidado:
      'O cadastro guarda registros de até 4 anos. ' +
      (doisAnos ? `Só com os de até 2 anos, eram ${br(doisAnos.valor)} em ${doisAnos.ano}. ` : '') +
      CENSO_DE_RUA,
    vivo: true,
  };
}

const CENSO_DE_RUA =
  'O censo da Prefeitura com a UFMG, que conta quem foi encontrado na rua, achou 5.344 em outubro de 2022; eram 1.827 em 2013.';

const fixos: Record<string, Indicador> = {
  // Direito à cidade
  'uma-hora': {
    id: 'uma-hora',
    nome: 'Mais de 1 hora até o trabalho',
    valor: '18,2%',
    diz: 'dos trabalhadores de BH levam mais de 1 hora, só na ida',
    compara: 'No Brasil, 12,2%. BH é a 5ª pior capital. Quem tem renda mais baixa demora bem mais que quem tem renda alta.',
    legenda: 'Pela renda de cada pessoa da casa, em salários mínimos (algumas faixas)',
    quando: 'Censo 2022',
    fonte: 'IBGE',
    url: SIDRA(10331),
    barras: [
      { rotulo: 'Até ¼', valor: 22.4, bh: true },
      { rotulo: 'De ½ a 1', valor: 24.2, bh: true },
      { rotulo: 'De 1 a 2', valor: 20.7, bh: true },
      { rotulo: 'De 3 a 5', valor: 10.7, bh: true },
      { rotulo: 'Mais de 5', valor: 6.5, bh: true },
    ],
    unidade: '%',
  },
  aluguel: {
    id: 'aluguel',
    nome: 'Aluguel em 12 meses',
    valor: '6,1%',
    diz: 'foi a alta do aluguel na Grande BH, mais que a inflação',
    quando: 'novembro de 2026',
    fonte: 'IBGE',
    url: SIDRA(7060),
    barras: [
      { rotulo: 'Aluguel, Grande BH', valor: 6.06, bh: true },
      { rotulo: 'Inflação, Grande BH', valor: 5.22 },
      { rotulo: 'Aluguel, Brasil', valor: 3.98 },
    ],
    unidade: '%',
  },
  'mora-de-aluguel': {
    id: 'mora-de-aluguel',
    nome: 'Quem mora de aluguel',
    valor: '29,6%',
    diz: 'das casas de BH são alugadas',
    quando: '2025',
    fonte: 'IBGE',
    url: SIDRA(6821),
    barras: [
      { rotulo: 'BH, 2016', valor: 19.5, bh: true },
      { rotulo: 'BH, 2025', valor: 29.6, bh: true },
      { rotulo: 'Brasil, 2025', valor: 23.8 },
    ],
    unidade: '%',
  },
  favelas: {
    id: 'favelas',
    nome: 'Moradores de favelas',
    valor: '13,3%',
    diz: 'dos moradores de BH vivem em favelas: 307 mil pessoas',
    quando: 'Censo 2022',
    fonte: 'IBGE',
    url: SIDRA(9888),
    barras: [
      { rotulo: 'Rio', valor: 21.7 },
      { rotulo: 'BH', valor: 13.3, bh: true },
      { rotulo: 'Brasil', valor: 8.1 },
      { rotulo: 'Curitiba', valor: 6.9 },
    ],
    unidade: '%',
    cuidado: 'Favela não é sinônimo de moradia ruim.',
  },
  alcance: {
    id: 'alcance',
    nome: 'Empregos ao alcance',
    valor: '19% e 67%',
    diz: 'dos empregos de BH estão a até 1 hora de ônibus e metrô dos mais pobres e dos mais ricos',
    compara: 'Onde você mora decide a que trabalho consegue chegar. Curitiba: 22% e 69%.',
    quando: '2019',
    fonte: 'Ipea',
    url: 'https://www.ipea.gov.br/acessooportunidades/dados/',
    barras: [
      { rotulo: '20% mais pobres', valor: 19, bh: true },
      { rotulo: '20% mais ricos', valor: 67, bh: true },
    ],
    unidade: '%',
    cuidado: 'Dados de antes da pandemia: ainda não há versão mais nova.',
  },
  rua: {
    id: 'rua',
    nome: 'Pessoas em situação de rua',
    valor: '16.639',
    diz: 'pessoas em situação de rua estavam no cadastro social de BH em agosto de 2026',
    compara: 'Eram 15.119 em agosto de 2025.',
    quando: 'agosto de 2026',
    fonte: 'Cadastro Único, Prefeitura de BH',
    url: 'https://dados.pbh.gov.br/dataset/populacao-de-rua',
    cuidado: `O cadastro guarda registros de até 4 anos. ${CENSO_DE_RUA}`,
  },
  onibus: {
    id: 'onibus',
    nome: 'Dinheiro da prefeitura nos ônibus',
    valor: 'R$ 680 mi',
    diz: 'foi quanto a prefeitura pôs nos ônibus em 2025, além da passagem',
    compara: 'Em 2026, ela deve cobrir 39% do custo do sistema.',
    quando: '2025',
    fonte: 'Sumob',
    url: 'https://prefeitura.pbh.gov.br/sumob/maisonibus',
  },
  assassinatos: {
    id: 'assassinatos',
    nome: 'Assassinatos',
    valor: '305',
    diz: 'pessoas foram assassinadas em BH em 2025: 12,6 por 100 mil moradores',
    compara: 'De janeiro a novembro de 2026, 263, quase igual a 2025.',
    quando: '2025',
    fonte: 'Sejusp',
    url: SEJUSP,
    barras: [
      { rotulo: '2013', valor: 736, bh: true },
      { rotulo: '2025', valor: 305, bh: true },
    ],
    unidade: 'n',
    cuidado: 'Parte das mortes violentas fica sem causa definida e não entra na conta.',
  },
  roubos: {
    id: 'roubos',
    nome: 'Roubos',
    valor: '5.112',
    diz: 'roubos registrados em BH em 2025',
    compara: 'Em 2026, até novembro, queda de 27% sobre 2025.',
    quando: '2025',
    fonte: 'Sejusp',
    url: SEJUSP,
    barras: [
      { rotulo: '2019', valor: 17192, bh: true },
      { rotulo: '2025', valor: 5112, bh: true },
    ],
    unidade: 'n',
  },
  mulher: {
    id: 'mulher',
    nome: 'Violência contra a mulher',
    valor: '10.137',
    diz: 'casos em BH no primeiro semestre de 2026',
    compara: 'Alta de 7,6% sobre o mesmo período de 2025.',
    quando: '1º semestre de 2026',
    fonte: 'Câmara Municipal, com dados da Sejusp',
    url: 'https://www.cmbh.mg.gov.br/sites/default/files/publicacoes/2026/08/ar_nt_036_2026.pdf',
  },
  // Saneamento e clima
  esgoto: {
    id: 'esgoto',
    nome: 'Esgoto tratado',
    valor: `${br(sinisa.bh.esgoto as number)}%`,
    diz: 'das casas de BH têm o esgoto coletado e tratado',
    compara: `A lei pede 90% até 2033. BH já passa, mas caiu: eram ${br(sinisa.bhAntes.esgoto as number)}% em ${sinisa.bhAntes.ano}.`,
    cuidado:
      'O Trata Brasil usa outra conta oficial, que dá 77%: compara os litros de esgoto tratado com os de água consumida, e não casa por casa.',
    quando: `dados de ${sinisa.ano}, informados pela Copasa`,
    fonte: 'Sinisa, Ministério das Cidades',
    url: sinisa.url,
    regua: { valor: sinisa.bh.esgoto as number, ate: 100, bom: 'mais', marcas: [{ rotulo: 'meta de 2033', valor: 90 }] },
  },
  capitais: {
    id: 'capitais',
    nome: 'BH e as capitais',
    valor: '1 de 3',
    diz: 'metas de saneamento de 2033 já está cumprida em BH: a do esgoto',
    compara: 'Cada ponto é uma capital. Falta levar água a mais casas e perder menos água no caminho.',
    cuidado: 'Cada empresa preenche os próprios números, e alguns têm erro evidente.',
    quando: `dados de ${sinisa.ano}, publicados em ${sinisa.publicado}`,
    fonte: 'Sinisa, Ministério das Cidades',
    url: sinisa.url,
    quadro: 'capitais',
  },
  'caminho-da-agua': {
    id: 'caminho-da-agua',
    nome: 'O caminho da água',
    valor: `${agua.mil(sinisa.caminho.entra)} litros`,
    diz: 'de água tratada por segundo saem das estações para BH. A largura de cada faixa mostra o quanto segue adiante',
    compara: `De cada 100 litros, ${br((100 * sinisa.caminho.usada) / sinisa.caminho.entra)} são usados e ${br((100 * sinisa.caminho.perdida) / sinisa.caminho.entra)} se perdem antes.`,
    cuidado:
      'É uma aproximação: o Sinisa aceita volume de esgoto estimado, e a conta deixa de fora a "água importada", que a Copasa diz ter preenchido errado. A divisão entre os rios é de 2022.',
    quando: `dados de ${sinisa.ano}, em conta do Democa`,
    fonte: 'Sinisa, Ministério das Cidades',
    url: sinisa.url,
    quadro: 'caminho',
  },
  'agua-perdida': {
    id: 'agua-perdida',
    nome: 'Água perdida no caminho',
    valor: `${br(sinisa.bh.perdas as number)}% ou ${br(sinisa.bh.perdas_sem_importada)}%`,
    diz: 'da água tratada não chega à torneira, conforme a conta',
    compara: `${br(sinisa.bh.perdas as number)}% é o número oficial. A Copasa diz que preencheu errado a "água importada"; sem esse campo, a mesma conta dá ${br(sinisa.bh.perdas_sem_importada)}%. A meta é 25% em 2033.`,
    cuidado: `O número oficial supõe ${br(sinisa.bh.agua_ls / 1000)} mil litros por segundo só para BH. A Grande BH inteira usa uns 15 mil.`,
    quando: `dados de ${sinisa.ano}; o segundo número é conta do Democa`,
    fonte: 'Sinisa, Ministério das Cidades',
    url: sinisa.url,
  },
  reciclagem: {
    id: 'reciclagem',
    nome: 'Lixo reciclado',
    valor: 'cerca de 1%',
    diz: 'do lixo das casas vai para a reciclagem',
    compara: '93 bairros têm alguma coleta seletiva.',
    quando: '2025',
    fonte: 'Prefeitura de BH',
    url: 'https://prefeitura.pbh.gov.br/noticias/pbh-avalia-incremento-da-coleta-seletiva-com-apoio-da-iniciativa-privada',
  },
  'esgoto-bacia': {
    id: 'esgoto-bacia',
    nome: 'Esgoto que não chega à estação',
    valor: agua.mil(agua.totais.foraDaEstacao),
    diz: 'moradores têm o esgoto despejado nos córregos, sem passar por estação de tratamento',
    compara: `${agua.mil(agua.totais.semRede)} não têm rede; os outros ${agua.mil(agua.totais.foraDaEstacao - agua.totais.semRede)} têm, mas ela cai no córrego. Em 2004, eram 41% dos moradores; agora, ${Math.round((100 * agua.totais.foraDaEstacao) / agua.totais.populacao)}%. Mais gente assim: ${agua.piores(3).join(', ')}.`,
    quando: `dados de ${agua.plano.ano}, com o Censo de 2022`,
    fonte: agua.plano.nome,
    url: agua.plano.url,
    mapa: 'bacias',
    cuidado: 'Conta aproximada: a Prefeitura publica a porcentagem de cada bacia, e não o número de moradores.',
  },
  'esgoto-nos-rios': {
    id: 'esgoto-nos-rios',
    nome: 'Esgoto no Arrudas e no Onça',
    valor: `${rios.resumo.acima} de ${rios.resumo.coletas}`,
    diz: `coletas perto da foz, de ${rios.resumo.de} a ${rios.resumo.ate}, passaram do limite de matéria orgânica, que vem sobretudo do esgoto`,
    quadro: 'qualidade',
    compara: `No Rio das Velhas, antes de receber os dois, ${rios.resumo.antes.acima || 'nenhuma'} das ${rios.resumo.antes.coletas} coletas do período passou do limite de lá, que é mais rígido. A medida é a DBO, o oxigênio que a matéria orgânica consome da água.`,
    cuidado: 'São quatro coletas por ano, e a chuva muda o resultado. Os dois ribeirões também recebem esgoto de Contagem.',
    quando: `coletas de ${rios.primeiroAno} a ${rios.ultimoAno}`,
    fonte: 'Igam, Águas de Minas',
    url: rios.url,
  },
  estacoes: {
    id: 'estacoes',
    nome: 'Para onde vai o esgoto',
    valor: `${agua.mil(agua.esgotoNasGrandes)} litros`,
    diz: 'de esgoto por segundo chegam às duas grandes estações, Arrudas e Onça',
    compara: 'Elas também atendem Contagem e outras cidades vizinhas. Depois de tratado, volta ao ribeirão e segue para o Rio das Velhas.',
    quando: 'médias informadas em janeiro de 2024',
    fonte: 'Conselho Municipal de Saneamento, ata 158',
    url: 'https://prefeitura.pbh.gov.br/sites/default/files/estrutura-de-governo/obras-e-infraestrutura/2026/ata-no-158-30_01_24.pdf',
    mapa: 'estacoes',
  },
  inundacao: {
    id: 'inundacao',
    nome: 'Gente em área de inundação',
    valor: agua.mil(agua.totais.naMancha),
    diz: 'moradores vivem dentro da mancha de inundação dos córregos',
    compara: `No mapa, as áreas com risco de inundação: ${agua.inundacao.km2.toLocaleString('pt-BR')} km², ${Math.round(100 * agua.inundacao.parte)}% da cidade.`,
    quando: `dados de ${agua.plano.ano}; áreas lidas em ${agua.extraidoEm}`,
    fonte: agua.plano.nome,
    url: agua.plano.url,
    mapa: 'inundacao',
    cuidado: 'O desenho vem de outra base da Prefeitura, o BHMap, e pode não bater com a conta de moradores.',
  },
  nascentes: {
    id: 'nascentes',
    nome: 'Nascentes',
    valor: agua.nascentes.total.toLocaleString('pt-BR'),
    diz: 'nascentes estão no cadastro da Prefeitura',
    compara: `Das ${agua.nascentes.avaliadas.toLocaleString('pt-BR')} avaliadas, ${Math.round((100 * agua.nascentes.nota.abaixo) / agua.nascentes.avaliadas)}% estão abaixo do esperado e ${Math.round((100 * agua.nascentes.nota.otima) / agua.nascentes.avaliadas)}%, em ótima condição.`,
    quando: `cadastro sem data, lido em ${agua.extraidoEm}`,
    fonte: 'BHMap, nascentes e índice de qualidade',
    url: 'https://bhmap.pbh.gov.br/',
    mapa: 'nascentes',
  },
  'rios-escondidos': {
    id: 'rios-escondidos',
    nome: 'Rios escondidos',
    valor: `${Math.round((100 * agua.rios.km.fechado) / agua.rios.total)}%`,
    diz: 'dos rios e córregos de BH correm em canal fechado, debaixo do asfalto',
    compara: `No cadastro da Prefeitura, ${agua.mil(agua.rios.km.fechado, 'km')} de ${agua.mil(agua.rios.total, 'km')}. Em leito natural, ${Math.round((100 * agua.rios.km.natural) / agua.rios.total)}%; outro tipo ou sem cadastro, ${Math.round((100 * agua.rios.km.sem_cadastro) / agua.rios.total)}%.`,
    quando: `cadastro lido em ${agua.extraidoEm}`,
    fonte: 'BHMap, cursos d\'água',
    url: 'https://bhmap.pbh.gov.br/',
    mapa: 'rios',
  },
  'agua-guardada': {
    id: 'agua-guardada',
    nome: 'Água guardada',
    valor: '81,8%',
    diz: 'é o nível dos reservatórios do sistema Paraopeba, que abastece a Grande BH',
    compara: 'Serra Azul, um dos três, está em 42,6%.',
    quando: '19 de dezembro de 2026',
    fonte: 'Copasa',
    url: 'https://www.copasa.com.br/wps/portal/internet/abastecimento-de-agua/nivel-dos-reservatorios',
    regua: { valor: 81.8, ate: 100, bom: 'mais', marcas: [] },
    cuidado: 'Muda todo dia; aqui, ainda sem atualização automática.',
  },
  calor: {
    id: 'calor',
    nome: 'Dias de calor forte',
    valor: '48',
    diz: 'dias chegaram a 32 °C na Pampulha em 2025',
    compara: 'Em 2026, até novembro, foram 31.',
    quando: '2025',
    fonte: 'Inmet',
    url: 'https://portal.inmet.gov.br/dadoshistoricos',
    barras: [
      { rotulo: '2024', valor: 59, bh: true },
      { rotulo: '2025', valor: 48, bh: true },
      { rotulo: '2026, até nov.', valor: 31, bh: true },
    ],
    unidade: 'n',
  },
  arvores: {
    id: 'arvores',
    nome: 'Ruas sem árvore',
    valor: '20,2%',
    diz: 'das casas de BH ficam em ruas sem nenhuma árvore',
    compara: 'BH é a 7ª melhor capital.',
    quando: 'Censo 2022',
    fonte: 'IBGE',
    url: SIDRA(9584),
    barras: [
      { rotulo: 'Brasil', valor: 27.3 },
      { rotulo: 'BH', valor: 20.2, bh: true },
      { rotulo: 'Curitiba', valor: 12.5 },
    ],
    unidade: '%',
  },
  risco: {
    id: 'risco',
    nome: 'Gente em área de risco',
    valor: '3,6 mil',
    diz: 'pessoas, pelo menos, moram em risco geológico alto ou muito alto',
    quando: 'novembro de 2026',
    fonte: 'O Tempo, citando a Urbel',
    url: 'https://www.otempo.com.br/cidades/2026/11/6/com-desabamento-de-cortico-em-bh-sobe-para-99-numero-de-desabrigados-em-mg-no-periodo-chuvoso',
  },
  // IA e trabalho
  vagas: {
    id: 'vagas',
    nome: 'Vagas com carteira',
    valor: '17.648',
    diz: 'vagas com carteira criadas em BH em 2026, até outubro: a maior soma de Minas',
    compara: 'Só em outubro, BH perdeu 1.028.',
    quando: 'janeiro a outubro de 2026',
    fonte: 'Novo Caged',
    url: 'https://www.metropoles.com/minas-gerais/emprego-formal-recua-em-bh-e-contagem-enquanto-interior-de-mg-abre-vagas',
    barras: [
      { rotulo: 'BH', valor: 17648, bh: true },
      { rotulo: 'Betim', valor: 9626 },
      { rotulo: 'Contagem', valor: 7090 },
    ],
    unidade: 'n',
    cuidado: 'É o saldo entre contratações e demissões com carteira assinada. Ainda não se atualiza sozinho: as tabelas por cidade ficam no Google Drive.',
  },
  jovens: {
    id: 'jovens',
    nome: 'Jovens sem trabalho',
    valor: '8,6%',
    diz: 'dos jovens de 18 a 24 anos que procuram trabalho em BH não acham',
    compara: 'Um ano antes, 15,7%. É onde os primeiros efeitos da IA devem aparecer.',
    quando: '3º trimestre de 2026',
    fonte: 'IBGE',
    url: SIDRA(4094),
    barras: [
      { rotulo: 'BH', valor: 8.6, bh: true },
      { rotulo: 'Brasil', valor: 11.1 },
    ],
    unidade: '%',
    cuidado: 'Amostra pequena: oscila muito de um trimestre para o outro.',
  },
  'empresas-ia': {
    id: 'empresas-ia',
    nome: 'Empresas que usam IA',
    valor: '17%',
    diz: 'das empresas brasileiras já usam inteligência artificial',
    compara: 'Entre as grandes, 50%. Não há recorte de BH.',
    quando: '2025',
    fonte: 'Cetic.br',
    url: 'https://cetic.br/pt/noticia/uso-de-inteligencia-artificial-por-empresas-brasileiras-avanca-e-atinge-17-aponta-pesquisa-do-cetic-br/',
    barras: [
      { rotulo: 'Todas, 2024', valor: 13 },
      { rotulo: 'Todas, 2025', valor: 17 },
      { rotulo: 'Grandes, 2025', valor: 50 },
    ],
    unidade: '%',
  },
  'exposto-ia': {
    id: 'exposto-ia',
    nome: 'Trabalho exposto à IA',
    valor: '29,6%',
    diz: 'dos trabalhadores do Brasil têm ocupações que a IA pode mudar',
    compara: 'Exposto não é ameaçado: a IA pode ajudar ou substituir.',
    quando: '3º trimestre de 2025',
    fonte: 'FGV Ibre',
    url: 'https://blogdoibre.fgv.br/posts/inteligencia-artificial-generativa-e-mercado-de-trabalho-no-brasil-evidencias-iniciais-sobre',
  },
  renda: {
    id: 'renda',
    nome: 'Renda do trabalho',
    valor: 'R$ 5.537',
    diz: 'é a renda média do trabalho em BH',
    compara: 'Mulheres recebem 75% do que recebem os homens.',
    quando: '3º trimestre de 2026',
    fonte: 'IBGE',
    url: SIDRA(5436),
    barras: [
      { rotulo: 'Homens, BH', valor: 6247, bh: true },
      { rotulo: 'Mulheres, BH', valor: 4704, bh: true },
      { rotulo: 'Brasil', valor: 3676 },
    ],
    unidade: 'R$',
  },
  'empresas-abertas': {
    id: 'empresas-abertas',
    nome: 'Empresas abertas',
    valor: '29.173',
    diz: 'empresas abertas em BH em 2026, até outubro, sem contar MEI',
    compara: 'Alta de 8,9% sobre 2025. Falta saber quantas fecharam.',
    quando: 'janeiro a outubro de 2026',
    fonte: 'Jucemg',
    url: 'https://bh24horas.com.br/minas-gerais/minas-gerais-abre-105-813-empresas-e-registra-saldo-positivo-de-26-110-negocios-ate-outubro/',
  },
  'abrir-empresa': {
    id: 'abrir-empresa',
    nome: 'Tempo para abrir empresa',
    valor: '8 horas',
    diz: 'é o tempo para abrir uma empresa em BH, da consulta ao registro',
    compara: 'BH é a 10ª entre as capitais. Aracaju: 1 hora. Curitiba: 3.',
    quando: '2º quadrimestre de 2026',
    fonte: 'Mapa de Empresas, do governo federal',
    url: 'https://www.gov.br/empresas-e-negocios/pt-br/mapa-de-empresas',
    barras: [
      { rotulo: 'Aracaju', valor: 1 },
      { rotulo: 'Curitiba', valor: 3 },
      { rotulo: 'BH', valor: 8, bh: true },
    ],
    unidade: 'n',
  },
  pib: {
    id: 'pib',
    nome: 'Tamanho da economia',
    valor: '1,19%',
    diz: 'de tudo que o Brasil produz sai de BH: R$ 130 bilhões',
    compara: 'Eram 1,32% em 2018: BH perde espaço.',
    quando: '2023',
    fonte: 'IBGE',
    url: SIDRA(5938),
  },
  // Orçamento e gestão
  resultado: {
    id: 'resultado',
    nome: 'Sobrou ou faltou no ano?',
    valor: 'R$ 108 mi',
    diz: 'faltaram no orçamento de BH em 2025',
    compara: 'Sem contar juros e previdência, faltaram R$ 273 milhões, 3,5 vezes o que a meta aceitava.',
    quando: '2025',
    fonte: 'Siconfi',
    url: SICONFI,
  },
  capag: {
    id: 'capag',
    nome: 'Nota do Tesouro',
    valor: 'B+',
    diz: 'é a nota de BH para pegar empréstimo com garantia da União',
    compara: 'Nota A em dívida; B em poupança e em caixa. Salvador e Porto Alegre têm A+.',
    quando: 'setembro de 2026',
    fonte: 'Tesouro Nacional',
    url: 'https://www.tesourotransparente.gov.br/ckan/dataset/capag-municipios',
  },
  atraso: {
    id: 'atraso',
    nome: 'Contas em atraso',
    valor: '61,3%',
    diz: 'das famílias de BH têm alguma conta atrasada',
    compara: '27,3% dizem que não vão conseguir pagar. As dívidas levam 34% do orçamento.',
    quando: 'novembro de 2026',
    fonte: 'Fecomércio MG',
    url: 'https://fecomerciomg.org.br/noticias/comprometimento-de-renda-revela-pressao-das-dividas-sobre-o-orcamento-familiar/',
  },
  cesta: {
    id: 'cesta',
    nome: 'Cesta básica',
    valor: 'R$ 898',
    diz: 'custa a cesta básica em BH: 60% do salário mínimo líquido',
    compara: 'Alta de 26% em 12 meses. São 122 horas de trabalho por mês.',
    quando: 'novembro de 2026',
    fonte: 'Dieese',
    url: 'https://www.coreconpr.gov.br/wp-content/uploads/2026/12/nacional.pdf',
  },
  ranking: {
    id: 'ranking',
    nome: 'Ranking de gestão',
    valor: '14ª',
    diz: 'é a posição de BH entre as cidades do país. Na área social, 151ª',
    compara: 'Era 33ª em 2025.',
    quando: '2026',
    fonte: 'CLP',
    url: 'https://clp.org.br/wp-content/uploads/2026/08/MUNICIPIOS-Relatorio-Tecnico-do-Ranking-de-Competitividade-dos-Municipios.pdf',
  },
  // Redes humanas
  leitura: {
    id: 'leitura',
    nome: 'Crianças que leem',
    valor: '68,6%',
    diz: 'das crianças da rede municipal leem bem ao fim do 2º ano. Quase 1 em cada 3, não',
    compara: 'Passou da meta. Em Minas, 74%.',
    quando: '2025',
    fonte: 'MEC, pela Prefeitura de BH',
    url: 'https://prefeitura.pbh.gov.br/noticias/belo-horizonte-recebe-premio-do-mec-por-desempenho-em-alfabetizacao',
    regua: { valor: 68.58, ate: 100, bom: 'mais', marcas: [{ rotulo: 'meta', valor: 61.33 }] },
  },
  ideb: {
    id: 'ideb',
    nome: 'Nota das escolas',
    valor: '6,2 e 5,2',
    diz: 'são as notas da rede municipal até o 5º ano e do 6º ao 9º',
    compara: 'Escolas públicas do Brasil: 6,1 e 5,0. O buraco está nos anos finais.',
    quando: '2025',
    fonte: 'Inep',
    url: 'https://moonbh.com.br/bh-news/2026/08/06/educacao-publica-bh-top-10-capitais-ideb-2025/',
  },
  telas: {
    id: 'telas',
    nome: 'Tempo de tela',
    valor: '28,0%',
    diz: 'dos adultos de BH passam 3 horas ou mais do tempo livre no celular, no computador ou no tablet',
    compara: 'Nas capitais somadas, a fatia subiu de 19,2% em 2016 para 26,3% em 2024.',
    quando: '2023',
    fonte: 'Vigitel, do Ministério da Saúde',
    url: 'https://www.prefeitura.sp.gov.br/cidade/secretarias/upload/saude/vigitel-brasil-2023-vigilancia-de-fatores-de-risco-e-protecao-para-doencas-cronicas-por-inquerito-telefonico%20(1).pdf',
    barras: [
      { rotulo: 'Macapá, a mais alta', valor: 32.8 },
      { rotulo: 'BH', valor: 28.0, bh: true },
      { rotulo: 'Curitiba, a mais baixa', valor: 20.4 },
    ],
    unidade: '%',
    cuidado: 'Pesquisa por telefone, com margem de 4,6 pontos para BH. Tempo de tela não é o mesmo que atenção perdida.',
  },
  bebes: {
    id: 'bebes',
    nome: 'Mortes de bebês',
    valor: '10,7',
    diz: 'bebês morrem antes de 1 ano a cada mil que nascem em BH',
    compara: 'Dentro da cidade, a diferença entre os territórios é enorme: veja o mapa em "Para ver melhor".',
    quando: '2024',
    fonte: 'Saúde de BH',
    url: SAUDE_BH,
    barras: [
      { rotulo: 'BH', valor: 10.7, bh: true },
      { rotulo: 'Curitiba', valor: 7.8 },
      { rotulo: 'Florianópolis', valor: 6.9 },
    ],
    unidade: 'x',
  },
  cedo: {
    id: 'cedo',
    nome: 'Mortes antes da hora',
    valor: '209',
    diz: 'por 100 mil pessoas de 30 a 69 anos morrem de coração, câncer, diabetes ou pulmão',
    compara: 'Queda de 9,4% desde 2015.',
    quando: '2024',
    fonte: 'Saúde de BH',
    url: SAUDE_BH,
  },
  espera: {
    id: 'espera',
    nome: 'Espera por especialista',
    valor: '59,9%',
    diz: 'das consultas e exames especializados são marcados em até 60 dias',
    compara: 'Melhorou ao longo do ano, mas a meta de 2025 era 65%.',
    quando: 'fim de 2025',
    fonte: 'Saúde de BH',
    url: SAUDE_BH,
    barras: [
      { rotulo: 'jan. a abr. de 2025', valor: 55.2, bh: true },
      { rotulo: 'maio a ago. de 2025', valor: 57.7, bh: true },
      { rotulo: 'set. a dez. de 2025', valor: 59.9, bh: true },
    ],
    unidade: '%',
    cuidado: 'O sistema de marcação mudou: a Secretaria de Saúde avisa que os números de 2023 não batem com os de 2024 em diante.',
  },
  idosos: {
    id: 'idosos',
    nome: '60 anos ou mais',
    valor: '20,0%',
    diz: 'dos moradores de BH têm 60 anos ou mais: 462 mil pessoas',
    compara: 'É a 4ª capital mais idosa.',
    quando: 'Censo 2022',
    fonte: 'IBGE',
    url: SIDRA(9514),
    barras: [
      { rotulo: 'BH', valor: 20.0, bh: true },
      { rotulo: 'Brasil', valor: 15.8 },
    ],
    unidade: '%',
  },
  sozinho: {
    id: 'sozinho',
    nome: 'Casas com uma pessoa só',
    valor: '23,0%',
    diz: 'das casas de BH têm um morador só. Em 4 de cada 10, ele tem 60 anos ou mais',
    compara: 'Morar só não é estar só, mas é onde a solidão costuma morar.',
    quando: 'Censo 2022',
    fonte: 'IBGE',
    url: SIDRA(9879),
    barras: [
      { rotulo: 'Porto Alegre', valor: 29.0 },
      { rotulo: 'BH', valor: 23.0, bh: true },
      { rotulo: 'Brasil', valor: 18.9 },
    ],
    unidade: '%',
  },
  abstencao: {
    id: 'abstencao',
    nome: 'Quem não votou',
    valor: '23,6%',
    diz: 'dos eleitores obrigados a votar faltaram no 1º turno para prefeito, em 2024',
    compara: 'A conta oficial, 29,5%, mistura quem não precisa votar e cadastro velho. Quem mais falta tem de 25 a 34 anos.',
    legenda: 'Por idade (algumas faixas)',
    quando: '2024',
    fonte: 'TSE, cálculo do Democa',
    url: 'https://dadosabertos.tse.jus.br/dataset/comparecimento-e-abstencao-2024',
    barras: [
      { rotulo: '18 anos', valor: 14.5, bh: true },
      { rotulo: '25 a 29', valor: 31.7, bh: true },
      { rotulo: '45 a 49', valor: 21.5, bh: true },
      { rotulo: '60 a 64', valor: 16.0, bh: true },
    ],
    unidade: '%',
    cuidado: 'BH tem 9.031 eleitores com 100 anos ou mais; o Censo achou 652 moradores dessa idade. Quem morreu ou se mudou continua contando como ausente.',
  },
  solidao: {
    id: 'solidao',
    nome: 'Quem se sente só',
    valor: '36,5%',
    diz: 'dos brasileiros se sentiram sozinhos ao menos uma vez em duas semanas',
    compara: 'Outra pesquisa, com outra pergunta, chegou a 41,1%. Não há número de BH.',
    quando: '2026',
    fonte: 'Instituto Cactus e AtlasIntel',
    url: 'https://institutocactus.org.br/5a-edicao-do-panorama-da-saude-mental-traz-dados-ineditos-sobre-solidao-e-inteligencia-artificial/',
  },
  cultura: {
    id: 'cultura',
    nome: 'Cultura perto de casa',
    valor: '13%',
    diz: 'dos moradores foram a algum evento cultural no próprio bairro',
    compara: '53% vão a atividades longe de onde moram.',
    quando: '2024',
    fonte: 'Cultura nas Capitais',
    url: 'https://diariodocomercio.com.br/variedades/confira-atividades-culturais-mais-populares-belo-horizonte/',
  },
};

// A montagem ---------------------------------------------------------------------------------

/** Os rios que o noticiário citou no mês. Sem nenhum, o cartão não aparece. */
const riosNoNoticiario = (): Indicador | null => {
  const n = riosNasNoticias.length;
  if (!n) return null;
  return {
    id: 'rios-nas-noticias',
    nome: 'Rios na notícia',
    valor: String(n),
    diz: `${n === 1 ? 'rio ou córrego de BH foi citado' : 'rios e córregos de BH foram citados'} nas notícias dos últimos ${DIAS} dias`,
    quando: `cadastro dos rios lido em ${agua.extraidoEm}`,
    fonte: 'Notícias do Democa e BHMap',
    url: 'https://bhmap.pbh.gov.br/',
    mapa: 'noticias',
    cuidado: 'O robô procura o nome do rio no título e na linha fina. Se o jornal só diz "córrego transborda", o mapa não acende.',
    vivo: true,
  };
};

type Peca = string | (() => Indicador | null);
const montar = (pecas: Peca[]) =>
  pecas.map((p) => (typeof p === 'string' ? fixos[p] : p())).filter((i): i is Indicador => !!i);

// Os subtemas são os de docs/taxonomia.yaml; tests/test_painel_do_site.py acusa nome que sobrou.
const desenho: Record<string, { subtemas: Record<string, Peca[]> }> = {
  direito_a_cidade: {
    subtemas: {
      moradia: [aluguel, 'mora-de-aluguel', 'favelas', rua],
      mobilidade: ['uma-hora', 'alcance', servicosAPe, 'onibus'],
      seguranca: [assassinatos, roubos, mulher, feminicidio],
    },
  },
  saneamento_clima: {
    subtemas: {
      saneamento: ['esgoto', 'capitais', 'caminho-da-agua', aguaPerdida, 'esgoto-bacia', 'estacoes', 'esgoto-nos-rios', reciclagem],
      clima: [aguaGuardada, riosNoNoticiario, inundacao, 'risco', 'rios-escondidos', 'nascentes', 'arvores', calor],
    },
  },
  ia_trabalho: {
    subtemas: {
      ia_disrupcao: [jovens, 'empresas-ia', 'exposto-ia'],
      emprego_renda: [desemprego, 'vagas', renda, informal],
      empresas_investimentos: ['empresas-abertas', 'abrir-empresa', 'pib'],
    },
  },
  orcamento_gestao: {
    subtemas: {
      financas_publicas: [divida, 'resultado', folha, dividaNaReceita, 'capag'],
      financas_privadas: [inflacao, 'cesta', fome, 'atraso'],
      maquina_publica: [obra, 'ranking'],
      macroeconomia: [juros, dolar],
    },
  },
  redes_humanas: {
    subtemas: {
      aprendizado_atencao: ['telas', 'leitura', ideb],
      vida_longa: [bebes, cedo, 'espera', 'idosos'],
      conviver_cidade: ['cultura', culturaAPe, 'sozinho', 'solidao', 'abstencao'],
    },
  },
};

export const painel: PainelDoEpico[] = epicos.flatMap((e) => {
  const d = desenho[e.id];
  if (!d) return [];
  return [
    {
      epico: e.id,
      nome: e.nome,
      pergunta: e.pergunta,
      subtemas: e.subtemas
        .map((s) => ({ id: s.id, nome: s.nome, indicadores: montar(d.subtemas[s.id] ?? []) }))
        .filter((s) => s.indicadores.length > 0),
    },
  ];
});

/** Como escrever o valor de uma barra; as do mesmo gráfico vêm com as mesmas casas. */
export function escreverBarra(v: number, unidade: Indicador['unidade'], casas = v % 1 ? 1 : 0) {
  if (unidade === '%') return `${br(v, casas)}%`;
  if (unidade === 'R$') return reais(v);
  return br(v, casas);
}
