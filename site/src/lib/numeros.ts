// Como escrever cada número da economia: o painel e a pista da gaveta usam os mesmos.
import type { Numero } from './dados';

const taxa = (casas: number) => (v: number) =>
  `${v.toLocaleString('pt-BR', { minimumFractionDigits: casas, maximumFractionDigits: casas })}%`;
export const tipos: Record<Numero['indicador'], { nome: string; fonte: string; escrever: (v: number) => string }> = {
  selic: { nome: 'Juros ao ano (Selic)', fonte: 'Banco Central', escrever: taxa(2) },
  dolar: {
    nome: 'Dólar',
    fonte: 'Banco Central',
    escrever: (v) => v.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' }),
  },
  inflacao: { nome: 'Inflação em 12 meses', fonte: 'IBGE', escrever: taxa(1) },
  desemprego: { nome: 'Desemprego', fonte: 'IBGE', escrever: taxa(1) },
};
export const nome = (n: Numero) =>
  n.indicador === 'inflacao' && n.lugar === 'bh' ? 'Inflação em 12 meses, Grande BH' : tipos[n.indicador].nome;
