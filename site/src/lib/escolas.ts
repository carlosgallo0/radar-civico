// "Escolas que surpreendem": a nota do Enem ao lado da renda dos alunos. Sai de
// pipeline/escolas.py; as contas e as frases, de contaDeEscolas.ts.
import dados from './escolas.json';
import type { Escola } from './contaDeEscolas';

export const { anos, url, fora, grupos } = dados;
export const escolas = dados.escolas as Escola[];

export type Rede = 'publica' | 'particular';
export const REDES: Record<Rede, { nome: string; renda: number }> = {
  publica: { nome: 'Estaduais', renda: 2023 },
  particular: { nome: 'Particulares', renda: 2015 },
};
/** As federais e as militares aparecem no gráfico das estaduais. */
export const daRede = (r: Rede) =>
  escolas.filter((e) => e.grupo === r || (r === 'publica' && e.grupo === 'especial'));
/** Em ordem alfabética, de propósito: a página não é um ranking. */
export const surpresas = (r: Rede) =>
  escolas.filter((e) => e.grupo === r && e.surpreende).sort((a, b) => a.nome.localeCompare(b.nome, 'pt-BR'));

/** O que essas escolas fazem, contado por outra fonte. À mão: só entra o que tem link. */
export interface Historia {
  id: number;
  texto: string;
  fonte: string;
  url: string;
}
const HISTORIAS: Historia[] = [
  {
    id: 31002500,
    texto:
      'Fica no Planalto. Tem ensino integral, integral com curso técnico e noturno, laboratórios e biblioteca grande. É uma das 95 escolas estaduais com gestão leiloada pelo governo de Minas a um fundo de investimento.',
    fonte: 'Assembleia de Minas',
    url: 'https://www.almg.gov.br/comunicacao/noticias/arquivos/Escola-estadual-com-gestao-leiloada-pelo-governo-e-referencia-no-ensino/',
  },
  {
    id: 31324663,
    texto:
      'Particular e de graça, no Barreiro. A bolsa é para família com renda de até um salário mínimo e meio por pessoa e inclui uniforme, material e lanche. A entrada é por processo seletivo.',
    fonte: 'Escola Profissionalizante Santo Agostinho',
    url: 'https://epsa.com.br/',
  },
];
/** Só as que continuam surpreendendo no dado mais novo. */
export const historias = HISTORIAS.flatMap((h) => {
  const e = escolas.find((x) => x.id === h.id && x.surpreende);
  return e ? [{ ...h, escola: e }] : [];
});
