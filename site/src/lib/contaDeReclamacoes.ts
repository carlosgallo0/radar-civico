// As contas do quadro "Do que BH mais reclama?", sem dado nenhum dentro: valem na montagem da
// página, no navegador e no teste (tests/reclamacoes.test.mjs).

export const NOMES: Record<string, string> = {
  consultas: 'Consultas, exames e cirurgias',
  posto: 'Posto de saúde',
  remedios: 'Remédios e materiais de saúde',
  urgencia: 'UPA, hospital e saúde mental',
  servidor: 'Servidores e gestão interna',
  transito: 'Trânsito, placas e multas',
  impostos: 'Impostos e dívidas',
  irregular: 'Obras e comércios irregulares',
  ruas: 'Asfalto, calçadas e praças',
  lixo: 'Lixo, limpeza e esgoto',
  escolas: 'Escolas e creches',
  arvores: 'Árvores',
  onibus: 'Ônibus',
  animais: 'Animais e mosquitos',
  social: 'Assistência social e moradia',
  barulho: 'Barulho',
  outros: 'Outros assuntos',
};
export const SAUDE = ['consultas', 'posto', 'remedios', 'urgencia'];

/** Com menos que isso, "mais que na cidade" pode ser acaso. */
const BASTANTE = 50;
/** Um terço a mais que a média das regionais. */
const ACIMA = 4 / 3;

interface Contagem {
  total: number;
  temas: Record<string, { total: number }>;
}
interface Regional {
  total: number;
  temas: Record<string, number | null>;
}
type Regionais = Record<string, Regional>;

/** 33% → 3: quantas de cada 10 são destes temas. */
export const emDez = (d: Contagem, temas: string[]) =>
  Math.round((10 * temas.reduce((s, t) => s + (d.temas[t]?.total ?? 0), 0)) / d.total);

const MESES = 'janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro'.split(' ');
/** "2026-11" → "novembro de 2026". */
export const mesPorExtenso = (mes: string) => `${MESES[Number(mes.slice(5)) - 1]} de ${mes.slice(0, 4)}`;

export const parte = (n: number | null | undefined, total: number) => (n == null ? null : (100 * n) / total);

/** A parte de cada tema nas reclamações que dizem a regional: a régua para comparar as regionais. */
export function mediaDasRegionais(regionais: Regionais): Record<string, number> {
  const soma: Record<string, number> = {};
  let total = 0;
  for (const r of Object.values(regionais)) {
    total += r.total;
    for (const [t, n] of Object.entries(r.temas)) soma[t] = (soma[t] ?? 0) + (n ?? 0);
  }
  return Object.fromEntries(Object.entries(soma).map(([t, n]) => [t, (100 * n) / total]));
}

/** O tema mais comum numa regional e os (até dois) que mais passam da média. */
export function resumoDaRegional(regionais: Regionais, nome: string) {
  const { total, temas } = regionais[nome];
  const media = mediaDasRegionais(regionais);
  const lista = Object.entries(temas).filter((x): x is [string, number] => x[1] != null && x[0] !== 'outros');
  const [tema, n] = lista.reduce((a, b) => (b[1] > a[1] ? b : a));
  const vezes = (x: [string, number]) => (100 * x[1]) / total / media[x[0]];
  const acima = lista
    .filter((x) => x[1] >= BASTANTE && vezes(x) >= ACIMA)
    .sort((a, b) => vezes(b) - vezes(a))
    .slice(0, 2)
    .map(([t]) => t);
  return { tema, parte: Math.round((100 * n) / total), acima };
}
