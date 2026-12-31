// O esgoto na foz do Arrudas e do Onça: as contas do quadro (EsgotoNosRios.astro) e do cartão.
// As coletas vêm de qualidade_agua.json, que sai de pipeline/qualidade_agua.py (à mão, uma vez por ano).
import dados from './qualidade_agua.json';

export const { url } = dados;

export interface Coleta {
  dia: string;
  ano: number;
  /** DBO, em mg/L. */
  valor: number;
}
export interface Periodo {
  de: number;
  ate: number;
  coletas: number;
  acima: number;
  /** O valor do meio: metade das coletas deu mais, metade deu menos. */
  meio: number;
}

const ler = (id: keyof typeof dados.pontos) => {
  const p = dados.pontos[id];
  const coletas: Coleta[] = p.coletas.map(([dia, valor]) => ({
    dia: String(dia),
    ano: Number(String(dia).slice(0, 4)),
    valor: Number(valor),
  }));
  return { onde: p.onde, limite: p.limite, coletas };
};

const arrudas = ler('arrudas');
const onca = ler('onca');
const antes = ler('velhas_antes');

export const primeiroAno = Math.min(...arrudas.coletas.map((c) => c.ano));
export const ultimoAno = Math.max(...arrudas.coletas.map((c) => c.ano));

function meio(valores: number[]): number {
  const v = [...valores].sort((a, b) => a - b);
  const m = v.length >> 1;
  return v.length % 2 ? v[m]! : (v[m - 1]! + v[m]!) / 2;
}

/** De cinco em cinco anos, contados do último para trás; o primeiro período pode ser menor. */
function periodos({ coletas, limite }: { coletas: Coleta[]; limite: number }): Periodo[] {
  const lista: Periodo[] = [];
  for (let ate = ultimoAno; ate >= primeiroAno; ate -= 5) {
    const de = Math.max(primeiroAno, ate - 4);
    const valores = coletas.filter((c) => c.ano >= de && c.ano <= ate).map((c) => c.valor);
    if (!valores.length) continue;
    lista.unshift({
      de,
      ate,
      coletas: valores.length,
      acima: valores.filter((v) => v > limite).length,
      meio: meio(valores),
    });
  }
  return lista;
}

export const RIOS = [
  { id: 'arrudas', nome: 'Ribeirão Arrudas', ...arrudas, periodos: periodos(arrudas) },
  { id: 'onca', nome: 'Ribeirão do Onça', ...onca, periodos: periodos(onca) },
];

/** O topo do gráfico, igual para os dois rios. */
export const TETO = Math.ceil(Math.max(...RIOS.flatMap((r) => r.coletas.map((c) => c.valor))) / 20) * 20;

const recentes = RIOS.map((r) => r.periodos.at(-1)!);
export const resumo = {
  de: recentes[0]!.de,
  ate: ultimoAno,
  coletas: recentes.reduce((t, p) => t + p.coletas, 0),
  acima: recentes.reduce((t, p) => t + p.acima, 0),
  /** O Rio das Velhas antes de receber os ribeirões de BH, no mesmo período. */
  antes: periodos(antes).at(-1)!,
};
export const escrever = (v: number) => v.toLocaleString('pt-BR', { maximumFractionDigits: 0 });
