// "Prometido × entregue": as metas do plano da Prefeitura no último ano fechado e as obras no
// mapa. Os dados vêm de pipeline/metas.py; aqui ficam os grupos e os textos.
import dados from './metas.json';
import { doPior, porArea, type Meta, type Placar } from './contaDeMetas';

export const { ano, url, exatas, fora } = dados;
export const publicado = dados.publicado_em;
export const extraido = dados.extraido_em;
export const metas = dados.metas as Meta[];
export const anos = Object.entries(dados.anos as Record<string, Placar>).map(([a, placar]) => ({
  ano: Number(a),
  placar,
}));
export const primeiro = anos[0];
export const ultimo = anos.at(-1)!;
export const areas = porArea(metas);

const MOTIVOS: Record<string, string> = {
  procura: 'Menos procura do que o previsto',
  atraso: 'Obra, licitação ou licença atrasada',
  dinheiro: 'Faltou dinheiro',
  decisao: 'A Prefeitura mudou o plano',
  vaga: 'Só diz “restrição administrativa”',
  outro: 'Outra explicação',
  nada: 'Nenhuma explicação',
};
/** O que não foi cumprido, pelo motivo que a Prefeitura deu; "outra" e "nenhuma" no fim. */
export const motivos = Object.entries(MOTIVOS)
  .map(([id, nome]) => ({ id, nome, metas: doPior(metas.filter((m) => m.motivo === id)) }))
  .filter((g) => g.metas.length)
  .sort((a, b) => Number(a.id === 'outro') - Number(b.id === 'outro') || b.metas.length - a.metas.length);

export interface Obra {
  nome: string;
  tema: string;
  regional: string;
  situacao: 'em_obra' | 'paradas';
  x: number;
  y: number;
}
export const obras = dados.obras as Obra[];
