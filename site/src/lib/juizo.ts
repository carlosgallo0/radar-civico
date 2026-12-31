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
  if (Math.abs(mudou) < MINIMO) return { tom: 'alerta', sinal: '=', palavra: 'Parado', porque };
  const melhor = mudou > 0 === (bom === 'mais');
  return { tom: melhor ? 'bom' : 'ruim', sinal: mudou > 0 ? '↑' : '↓', palavra: melhor ? 'Melhorou' : 'Piorou', porque };
}

/** Diante de uma meta ou de um limite da lei. */
export function daMeta(valor: number, meta: number, bom: Bom, escrever: Escrever, lei = false): Juizo {
  const cumpre = bom === 'mais' ? valor >= meta : valor <= meta;
  const porque = `${lei ? 'o limite da lei' : 'a meta'} é ${escrever(meta)}, e BH está em ${escrever(valor)}.`;
  if (cumpre) return { tom: 'bom', sinal: '✓', palavra: lei ? 'Dentro da lei' : 'Meta cumprida', porque };
  return { tom: 'alerta', sinal: '!', palavra: lei ? 'Acima do limite' : 'Fora da meta', porque };
}

/** BH contra o Brasil, quando não há história nem meta. */
export function doBrasil(bh: number, brasil: number, bom: Bom, escrever: Escrever): Juizo {
  const porque = `BH tem ${escrever(bh)}; o Brasil, ${escrever(brasil)}.`;
  if (Math.abs(bh - brasil) / brasil < MINIMO) return { tom: 'neutro', sinal: '=', palavra: 'Igual ao Brasil', porque };
  const melhor = bh > brasil === (bom === 'mais');
  return melhor
    ? { tom: 'bom', sinal: '✓', palavra: 'Melhor que o Brasil', porque }
    : { tom: 'alerta', sinal: '!', palavra: 'Pior que o Brasil', porque };
}

/** Um preço que sobe mais que a inflação pesa mais no bolso; menos, pesa menos. */
export function doPreco(alta: number, inflacao: number, escrever: Escrever): Juizo {
  const porque = `em 12 meses, subiu ${escrever(alta)}; todos os preços juntos, ${escrever(inflacao)}.`;
  if (Math.abs(alta - inflacao) / inflacao < MINIMO) return { tom: 'alerta', sinal: '=', palavra: 'Igual à inflação', porque };
  return alta > inflacao
    ? { tom: 'ruim', sinal: '↑', palavra: 'Mais caro', porque }
    : { tom: 'bom', sinal: '↓', palavra: 'Mais em conta', porque };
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
