// As contas do "Prometido × entregue", sem dados nem tela (testes em tests/metas.test.mjs).
export type Situacao = 'zero' | 'parte' | 'cumprida';
export const SITUACAO: Record<Situacao, string> = {
  zero: 'não saiu do zero',
  parte: 'cumprida em parte',
  cumprida: 'cumprida',
};
export interface Meta {
  nome: string;
  produto: string;
  area: string;
  orgao: string;
  previsto: number;
  feito: number;
  situacao: Situacao;
  por_cento?: boolean;
  /** O texto da Prefeitura, sem mudar nada. */
  explicacoes?: string[];
  /** A nossa leitura da explicação; só nas que não foram cumpridas. */
  motivo?: string;
}
export type Placar = Record<Situacao, number>;
export interface Grupo {
  id: string;
  nome: string;
  metas: Meta[];
  placar: Placar;
}

export const total = (p: Placar) => p.zero + p.parte + p.cumprida;
export const porCento = (p: Placar) => Math.round((100 * p.cumprida) / total(p));
export const deCada10 = (p: Placar) => Math.round((10 * p.cumprida) / total(p));
export const contar = (metas: Meta[]): Placar => {
  const p: Placar = { zero: 0, parte: 0, cumprida: 0 };
  for (const m of metas) p[m.situacao]++;
  return p;
};

/** O quanto da meta saiu, de 0 a 1. */
export const parte = (m: Meta) => Math.min(1, m.feito / m.previsto);
/** Do que menos andou para o que mais andou. */
export const doPior = (metas: Meta[]) =>
  [...metas].sort((a, b) => parte(a) - parte(b) || a.nome.localeCompare(b.nome, 'pt-BR'));

export const apelido = (nome: string) =>
  nome
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '');

/** As áreas, da que menos cumpriu para a que mais cumpriu. */
export function porArea(metas: Meta[]): Grupo[] {
  const nomes = [...new Set(metas.map((m) => m.area))];
  return nomes
    .map((nome) => {
      const delas = doPior(metas.filter((m) => m.area === nome));
      return { id: apelido(nome), nome, metas: delas, placar: contar(delas) };
    })
    .sort((a, b) => a.placar.cumprida / total(a.placar) - b.placar.cumprida / total(b.placar));
}

const quanto = (v: number) => {
  if (v >= 1e6) return `${(v / 1e6).toLocaleString('pt-BR', { maximumFractionDigits: 1 })} mi`;
  return v.toLocaleString('pt-BR', { maximumFractionDigits: v < 10 ? 2 : v < 100 ? 1 : 0 });
};
/** "8 de 145"; a obra, em porcentagem: "46% de 100%". */
export const escrever = (m: Meta) => {
  const p = m.por_cento ? '%' : '';
  return `${quanto(m.feito)}${p} de ${quanto(m.previsto)}${p}`;
};
