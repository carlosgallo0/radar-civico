// As contas do "Um dia de BH, de ônibus", sem dados nem tela (testes em tests/onibus.test.mjs).

export interface Regiao {
  nome: string;
  /** Viagens que saem dela até as 9h. */
  viagens: number;
  /** A distância do meio da lista, em linha reta. */
  km: number;
  /** Para que região vão, da mais procurada à menos. */
  vao: Record<string, number>;
  /** [lugar, viagens]: só os hexágonos com gente bastante. */
  caminhos: number[][];
}

/** A região com o artigo de quem fala: "vão para a Pampulha", "ficam no Barreiro". */
const COM_ARTIGO: Record<string, [para: string, em: string, de: string]> = {
  Barreiro: ['o Barreiro', 'no Barreiro', 'do Barreiro'],
  Pampulha: ['a Pampulha', 'na Pampulha', 'da Pampulha'],
  'Venda Nova': ['Venda Nova', 'em Venda Nova', 'de Venda Nova'],
  'Fora de BH': ['fora de BH', 'fora de BH', 'de fora de BH'],
};
const comArtigo = (r: string) => COM_ARTIGO[r] ?? [`a região ${r}`, `na região ${r}`, `da região ${r}`];
export const da = (r: string) => comArtigo(r)[2];

/** O tamanho do hexágono: a área acompanha o número de pessoas. 1 é o hexágono inteiro. */
export const tamanho = (pessoas: number, cheio: number) =>
  Math.round(100 * Math.sqrt(Math.abs(pessoas) / cheio)) / 100;

/** "De cada 10 viagens da manhã, 4 vão para a região Centro-Sul e 2 ficam em Venda Nova." */
export function paraOndeVao(r: Pick<Regiao, 'nome' | 'vao'>) {
  const total = Object.values(r.vao).reduce((a, b) => a + b, 0);
  const partes = Object.entries(r.vao)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 2)
    .map(([nome, n]) => {
      const dez = Math.round((10 * n) / total);
      const [para, em] = comArtigo(nome);
      if (nome === r.nome) return `${dez} ${dez === 1 ? 'fica' : 'ficam'} ${em}`;
      return `${dez} ${dez === 1 ? 'vai' : 'vão'} para ${para}`;
    });
  return `De cada 10 viagens da manhã, ${partes.join(' e ')}.`;
}

/** A hora até onde a conta foi: a faixa das 12h fecha às 13h; a última, à meia-noite. */
export const horaDe = (i: number, inicio: number) => {
  const h = inicio + i + 1;
  return h === 24 ? 'meia-noite' : `${h}h`;
};

/** "2.123 pessoas a mais do que às 3h", com o sinal em palavras. */
export function saldoPorExtenso(v: number, inicio: number) {
  if (v === 0) return `o mesmo tanto de gente que às ${inicio}h`;
  const n = Math.abs(v).toLocaleString('pt-BR');
  return `${n} ${Math.abs(v) === 1 ? 'pessoa' : 'pessoas'} a ${v > 0 ? 'mais' : 'menos'} do que às ${inicio}h`;
}
