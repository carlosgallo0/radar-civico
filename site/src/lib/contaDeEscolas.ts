// As contas do "Escolas que surpreendem", sem dados nem tela (testes em tests/escolas.test.mjs).

export interface Escola {
  id: number;
  nome: string;
  /** As federais e as militares são "especial": têm regra própria de entrada. */
  grupo: 'publica' | 'particular' | 'especial';
  /** O índice do Inep. As públicas e as particulares estão em réguas de anos diferentes. */
  renda: number;
  nota: number;
  alunos: number;
  participacao: number;
  diferenca?: number;
  /** Quanto a média pode variar só pelo número de alunos. */
  margem?: number;
  surpreende?: boolean;
}

const pontos = (n: number) => `${n} ${n === 1 ? 'ponto' : 'pontos'}`;

/** Onde a escola está, em palavras. Dentro da margem, não há diferença a contar. */
export function situacao(e: Escola) {
  if (e.diferenca === undefined) return 'fica fora da comparação, porque tem regra própria de entrada';
  const n = Math.abs(e.diferenca);
  if (n <= e.margem!) return 'perto do que se espera para a renda dos alunos';
  return `${pontos(n)} ${e.diferenca > 0 ? 'acima' : 'abaixo'} do que se espera para a renda dos alunos`;
}

/** "Média de 562: 43 pontos acima…. São 131 alunos em dois anos; 5 de cada 10 do 3º ano fizeram a prova." */
export function resumo(e: Escola) {
  const dez = Math.round(10 * e.participacao);
  const quantos = dez >= 10 ? 'quase todo o 3º ano fez' : `${dez} de cada 10 do 3º ano fizeram`;
  return `Média de ${e.nota}: ${situacao(e)}. São ${e.alunos} alunos em dois anos; em 2025, ${quantos} a prova.`;
}

/** Do valor ao desenho: uma régua de `de` a `ate` num espaço de `tamanho`. */
export const regua = (de: number, ate: number, tamanho: number) => (v: number) =>
  Math.round((10 * tamanho * (v - de)) / (ate - de)) / 10;
