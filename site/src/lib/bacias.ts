// As contas dos mapas da água (lib/bacias.json, de pipeline/bacias.py), para o painel e os mapas.
import mapa from './bacias.json';

/** Degraus da parte dos moradores cujo esgoto não chega à estação. */
export const CLASSES_DE_BACIA = [
  { ate: 0.02, rotulo: 'até 2%' },
  { ate: 0.05, rotulo: '2 a 5%' },
  { ate: 0.15, rotulo: '5 a 15%' },
  { ate: 0.4, rotulo: '15 a 40%' },
  { ate: Infinity, rotulo: 'mais de 40%' },
];

export const classeDaBacia = (parte: number) => CLASSES_DE_BACIA.findIndex((c) => parte <= c.ate);

export const CANAIS = {
  natural: 'leito natural',
  aberto: 'canal aberto',
  fechado: 'canal fechado',
  sem_cadastro: 'outro ou sem cadastro',
} as const;

export const NOTAS = {
  otima: 'ótima',
  boa: 'boa',
  abaixo: 'abaixo do esperado',
  sem_nota: 'sem avaliação',
} as const;

/** 2512076 → "2,5 milhões"; 259400 → "259 mil"; 3757 → "3,8 mil"; 812 → "812"; com unidade, só arredonda. */
export function mil(v: number, unidade?: string): string {
  if (unidade) return `${Math.round(v).toLocaleString('pt-BR')} ${unidade}`;
  if (v >= 1_000_000)
    return `${(v / 1_000_000).toLocaleString('pt-BR', { maximumFractionDigits: 1 })} milhões`;
  if (v < 1000) return String(v);
  const casas = v < 10_000 ? 1 : 0;
  return `${(v / 1000).toLocaleString('pt-BR', { maximumFractionDigits: casas })} mil`;
}

const soma = (f: (b: (typeof mapa.bacias)[number]) => number) =>
  mapa.bacias.reduce((t, b) => t + f(b), 0);

export const totais = {
  populacao: soma((b) => b.populacao),
  semRede: soma((b) => b.sem_rede),
  foraDaEstacao: soma((b) => b.fora_da_estacao),
  naMancha: mapa.plano.na_mancha,
};

/** As bacias com mais gente cujo esgoto não chega à estação, sem repetir o nome. */
export function piores(n: number): string[] {
  const vistos = new Map<string, number>();
  for (const b of mapa.bacias.filter((b) => !/sem nome/i.test(b.nome)))
    vistos.set(b.nome, (vistos.get(b.nome) ?? 0) + b.fora_da_estacao);
  return [...vistos.entries()]
    .sort((a, b) => b[1] - a[1])
    .slice(0, n)
    .map(([nome]) => nome);
}

const km = Object.fromEntries(mapa.rios.map((r) => [r.canal, r.km])) as Record<keyof typeof CANAIS, number>;
export const rios = { km, total: Object.values(km).reduce((a, b) => a + b, 0) };

/** As áreas de risco de inundação e quanto da cidade elas tomam. */
export const inundacao = { km2: mapa.inundacao.km2, parte: mapa.inundacao.km2 / mapa.area_km2 };

const nota = Object.fromEntries(mapa.nascentes.grupos.map((g) => [g.nota, g.quantas])) as Record<
  keyof typeof NOTAS,
  number
>;
export const nascentes = { total: mapa.nascentes.total, avaliadas: mapa.nascentes.total - nota.sem_nota, nota };

/** O esgoto que chega às duas grandes estações, em litros por segundo. */
export const esgotoNasGrandes = mapa.estacoes
  .filter((e) => e.tipo === 'grande')
  .reduce((t, e) => t + (e.vazao_ls ?? 0), 0);

/** De onde vêm os moradores e o esgoto de cada bacia. */
export const plano = mapa.plano;

/** "2026-12-26" → "26/12/2026". */
export const extraidoEm = mapa.extraido_em.split('-').reverse().join('/');
