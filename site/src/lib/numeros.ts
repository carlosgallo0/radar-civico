// Como escrever cada número da economia: o painel e a pista da gaveta usam os mesmos.
import type { Numero } from './dados';

const taxa = (casas: number) => (v: number) =>
  `${v.toLocaleString('pt-BR', { minimumFractionDigits: casas, maximumFractionDigits: casas })}%`;
const reais = (v: number) => `R$ ${v.toLocaleString('pt-BR', { maximumFractionDigits: 0 })}`;
export const tipos: Record<
  Numero['indicador'],
  { nome: string; fonte: string; escrever: (v: number) => string; /** Só no painel. */ detalhe?: true }
> = {
  selic: { nome: 'Juros ao ano (Selic)', fonte: 'Banco Central', escrever: taxa(2) },
  dolar: {
    nome: 'Dólar',
    fonte: 'Banco Central',
    escrever: (v) => v.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' }),
  },
  inflacao: { nome: 'Inflação em 12 meses', fonte: 'IBGE', escrever: taxa(1) },
  aluguel: { nome: 'Aluguel em 12 meses', fonte: 'IBGE', escrever: taxa(1) },
  desemprego: { nome: 'Desemprego', fonte: 'IBGE', escrever: taxa(1) },
  renda: { nome: 'Renda média do trabalho', fonte: 'IBGE', escrever: reais },
  renda_homens: { nome: 'Renda dos homens', fonte: 'IBGE', escrever: reais, detalhe: true },
  renda_mulheres: { nome: 'Renda das mulheres', fonte: 'IBGE', escrever: reais, detalhe: true },
};
export const nome = (n: Numero) =>
  (n.indicador === 'inflacao' || n.indicador === 'aluguel') && n.lugar === 'bh'
    ? `${tipos[n.indicador].nome}, Grande BH`
    : tipos[n.indicador].nome;
