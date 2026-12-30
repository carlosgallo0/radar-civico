// BH e as outras capitais no Sinisa, o sistema nacional de saneamento, diante das metas de 2033.
// Os números vêm de sinisa.json, que sai de pipeline/sinisa.py (à mão, uma vez por ano).
import dados from './sinisa.json';

/** "acima": mais ligações que domicílios estimados; o Sinisa não publica. null: ninguém informou. */
export type Valor = number | 'acima' | null;
type Indicador = 'agua' | 'esgoto' | 'perdas';
export type Capital = { nome: string; uf: string } & Record<Indicador, Valor>;

export const capitais = dados.capitais as Capital[];
/** A água de BH em cada etapa, em litros por segundo. */
export const { ano, url, caminho } = dados;
export const bh = dados.bh[dados.bh.length - 1];
export const bhAntes = dados.bh[dados.bh.length - 2];
export const publicado = new Date(`${dados.publicado}T12:00`).toLocaleDateString('pt-BR', {
  month: 'long',
  year: 'numeric',
});

/** As metas de 2033: 99% e 90% (Lei 11.445/2007, art. 11-B); perdas, Portaria 788/2024 das Cidades. */
export const QUADRO = [
  { id: 'agua', nome: 'Casas com água da rede', meta: 99, bom: 'mais' },
  { id: 'esgoto', nome: 'Casas com esgoto coletado e tratado', meta: 90, bom: 'mais' },
  { id: 'perdas', nome: 'Água perdida no caminho', meta: 25, bom: 'menos' },
] as const;
export type Linha = (typeof QUADRO)[number];

/** Onde o ponto cai na régua de 0 a 100; quem passou de 100% fica no fim dela. */
export const posicao = (v: Valor) => (v === 'acima' ? 100 : v);
export const cumpre = (v: Valor, l: Linha) => {
  const p = posicao(v);
  return p !== null && (l.bom === 'mais' ? p >= l.meta : p <= l.meta);
};
export const comNumero = (l: Linha) => capitais.filter((c) => c[l.id] !== null);
export const naMeta = (l: Linha) => comNumero(l).filter((c) => cumpre(c[l.id], l));
export const escrever = (v: Valor) =>
  v === null ? 'sem dado' : v === 'acima' ? 'passou de 100%' : `${v.toLocaleString('pt-BR', { maximumFractionDigits: 1 })}%`;
