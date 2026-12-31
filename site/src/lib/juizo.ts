// A regra dos sinais do painel (docs/decisoes/0023-vereditos-com-regra.md): quando um número
// melhorou, piorou, parou ou preocupa. Só contas, sem dados e sem texto do site, para poder
// ser testada (site/tests/juizo.test.mjs). Nenhum sinal é escolhido à mão.

export type Tom = 'bom' | 'ruim' | 'alerta' | 'neutro';
export interface Juizo {
  tom: Tom;
  /** O desenho ao lado da palavra: a direção do número, ou um visto, ou um aviso. */
  sinal: '↑' | '↓' | '=' | '✓' | '!' | '–';
  palavra: string;
  /** A conta por trás, para quem abre o "?". */
  porque: string;
  /** Com o que se compara, em duas ou três palavras: "Meta: 25%", "Em 2019: 8.708". */
  nota?: string;
}
export type Bom = 'mais' | 'menos';
type Escrever = (v: number) => string;
interface Ponto {
  ano: number;
  valor: number;
}

/** O último ano antes da pandemia: 2020 e 2021 foram anos fora do normal. */
export const BASE = 2019;
/** Mudança menor que isto (5%) não conta como melhora nem piora. */
export const MINIMO = 0.05;
/** Entre grupos ou lugares da cidade, a partir de quanto a distância preocupa. */
export const DISTANCIA = 0.2;

/** Hoje contra 2019, ou contra o ano medido mais perto dele. */
export function noTempo(anos: Ponto[], bom: Bom, escrever: Escrever): Juizo | null {
  const agora = anos[anos.length - 1];
  const antes = anos
    .slice(0, -1)
    .reduce<Ponto | null>((m, a) => (!m || Math.abs(a.ano - BASE) < Math.abs(m.ano - BASE) ? a : m), null);
  if (!antes || antes.valor === 0) return null;
  const mudou = (agora.valor - antes.valor) / antes.valor;
  const porque = `era ${escrever(antes.valor)} em ${antes.ano} e foi a ${escrever(agora.valor)} em ${agora.ano}.`;
  const nota = `Em ${antes.ano}: ${escrever(antes.valor)}`;
  if (Math.abs(mudou) < MINIMO) return { tom: 'alerta', sinal: '=', palavra: 'Parado', porque, nota };
  const melhor = mudou > 0 === (bom === 'mais');
  return { tom: melhor ? 'bom' : 'ruim', sinal: mudou > 0 ? '↑' : '↓', palavra: melhor ? 'Melhorou' : 'Piorou', porque, nota };
}

/** Diante de uma meta ou de um limite da lei. */
export function daMeta(valor: number, meta: number, bom: Bom, escrever: Escrever, lei = false): Juizo {
  const cumpre = bom === 'mais' ? valor >= meta : valor <= meta;
  const porque = `${lei ? 'o limite da lei' : 'a meta'} é ${escrever(meta)}, e BH está em ${escrever(valor)}.`;
  const nota = `${lei ? 'Limite' : 'Meta'}: ${escrever(meta)}`;
  if (cumpre) return { tom: 'bom', sinal: '✓', palavra: lei ? 'Dentro da lei' : 'Meta cumprida', porque, nota };
  return { tom: 'alerta', sinal: '!', palavra: lei ? 'Acima do limite' : 'Fora da meta', porque, nota };
}

/** BH contra o Brasil, quando não há história nem meta. */
export function doBrasil(bh: number, brasil: number, bom: Bom, escrever: Escrever): Juizo {
  const porque = `BH tem ${escrever(bh)}; o Brasil, ${escrever(brasil)}.`;
  const nota = `Brasil: ${escrever(brasil)}`;
  if (Math.abs(bh - brasil) / brasil < MINIMO) return { tom: 'neutro', sinal: '=', palavra: 'Igual ao Brasil', porque, nota };
  const melhor = bh > brasil === (bom === 'mais');
  return melhor
    ? { tom: 'bom', sinal: '✓', palavra: 'Melhor que o Brasil', porque, nota }
    : { tom: 'alerta', sinal: '!', palavra: 'Pior que o Brasil', porque, nota };
}

/** Um preço que sobe mais que a inflação pesa mais no bolso; menos, pesa menos. */
export function doPreco(alta: number, inflacao: number, escrever: Escrever): Juizo {
  const porque = `em 12 meses, subiu ${escrever(alta)}; todos os preços juntos, ${escrever(inflacao)}.`;
  const nota = `Inflação: ${escrever(inflacao)}`;
  if (Math.abs(alta - inflacao) / inflacao < MINIMO) return { tom: 'alerta', sinal: '=', palavra: 'Igual à inflação', porque, nota };
  return alta > inflacao
    ? { tom: 'ruim', sinal: '↑', palavra: 'Mais caro', porque, nota }
    : { tom: 'bom', sinal: '↓', palavra: 'Mais em conta', porque, nota };
}

/** Dois grupos ou dois lugares da cidade, longe um do outro. */
export function daDistancia(menor: number, maior: number, escrever: Escrever): Juizo | null {
  if (maior === 0 || (maior - menor) / maior < DISTANCIA) return null;
  return {
    tom: 'alerta',
    sinal: '!',
    palavra: 'Desigual',
    porque: `uns têm ${escrever(menor)}, e outros, ${escrever(maior)}.`,
  };
}

export const semNumeroDeBH: Juizo = {
  tom: 'neutro',
  sinal: '–',
  palavra: 'Sem número de BH',
  porque: 'só existe a conta do Brasil inteiro.',
};

// A abertura do painel -----------------------------------------------------------------------

/** O número que abre o épico: o que piorou, senão o que preocupa, senão o primeiro da fila. */
export function maisGrave<T>(fila: T[], tomDe: (x: T) => Tom | undefined): T | undefined {
  return (['ruim', 'alerta'] as const).map((t) => fila.find((x) => tomDe(x) === t)).find(Boolean) ?? fila[0];
}

/** O que mudou de um período para outro. Abaixo de 5%, não mudou. Sem `bom`, só diz a direção. */
export function mudou(agora: number, antes: number, bom?: Bom): { tom: Tom; seta: '↑' | '↓' } | null {
  if (antes === 0 || Math.abs(agora - antes) / Math.abs(antes) < MINIMO) return null;
  const subiu = agora > antes;
  return { tom: !bom ? 'neutro' : subiu === (bom === 'mais') ? 'bom' : 'ruim', seta: subiu ? '↑' : '↓' };
}

const MESES = 'janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro'.split(' ');
/** O último dia do período, para pôr em ordem: "novembro 2026" e "3º trimestre 2026" viram data. */
export function fimDoPeriodo(quando: string): string | null {
  if (/^\d{4}-\d\d-\d\d$/.test(quando)) return quando;
  const ano = quando.match(/\b20\d\d\b/)?.[0];
  if (!ano) return null;
  const trimestre = quando.match(/(\d)º trimestre/)?.[1];
  const mes = trimestre ? 3 * Number(trimestre) : MESES.findLastIndex((m) => quando.toLowerCase().includes(m)) + 1;
  return `${ano}-${String(mes || 12).padStart(2, '0')}-${new Date(Number(ano), mes || 12, 0).getDate()}`;
}

/** As mais novas, com uma de cada épico antes de repetir algum. */
export function maisNovas<T extends { epico: string; dia: string }>(lista: T[], quantas: number): T[] {
  const porData = (a: T, b: T) => b.dia.localeCompare(a.dia);
  const emOrdem = [...lista].sort(porData);
  const primeiras = emOrdem.filter((m, i) => emOrdem.findIndex((o) => o.epico === m.epico) === i);
  const resto = emOrdem.filter((m) => !primeiras.includes(m));
  return [...primeiras, ...resto].slice(0, quantas).sort(porData);
}
