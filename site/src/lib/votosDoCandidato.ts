// O modo Candidato do mapa de votos (docs/modulo_camara_votos.md, F3): as contas que o
// navegador faz ao escolher um nome, e o build para a referência dos eleitos.
// Sem import nenhum: roda no script da página, no build e no teste do Node.

/** Um candidato ou um partido (com os votos de legenda), como o JSON da página traz. */
export interface Votavel {
  /** O número de urna do candidato, ou a sigla do partido: vai na URL (?candidato=). */
  id: string;
  tipo: 'candidato' | 'partido';
  nome: string;
  partido: string;
  situacao?: string;
  /** "f" ou "m", do TSE. */
  genero?: string;
  total: number;
  /** Só as células com voto, em pares [distância da célula anterior, votos]. */
  v: number[];
}

/** [célula, votos] → os pares em distância, que deixam o JSON bem menor. */
export function compactar(votos: [number, number][]): number[] {
  const saida: number[] = [];
  let antes = 0;
  for (const [c, q] of [...votos].sort((a, b) => a[0] - b[0])) {
    saida.push(c - antes, q);
    antes = c;
  }
  return saida;
}

/** Os votos em cada uma das n células, zero onde não houve. */
export function porCelula(v: number[], n: number): Float64Array {
  const saida = new Float64Array(n);
  let c = 0;
  for (let i = 0; i < v.length; i += 2) {
    c += v[i];
    saida[c] = v[i + 1];
  }
  return saida;
}

/** A fatia dos votos válidos em cada célula. */
export function fatias(votos: ArrayLike<number>, validos: ArrayLike<number>): number[] {
  return Array.from(votos, (q, i) => (validos[i] ? q / validos[i] : 0));
}

/** Arredonda para dois algarismos, para a legenda não mostrar 0,3471%. */
function redondo(x: number) {
  if (x <= 0) return 0;
  const passo = 10 ** (Math.floor(Math.log10(x)) - 1);
  return Math.round(x / passo) * passo;
}

/**
 * Os quatro cortes da escala de uma cor só. A cor mais forte vai para os 5% de células em que o
 * nome foi mais forte; os outros cortes dividem o caminho até lá em partes iguais. Assim um
 * candidato pequeno também mostra onde foi votado, e um lugar fora da curva não apaga o resto.
 */
export function cortes(fs: number[]): number[] {
  const positivas = fs.filter((f) => f > 0).sort((a, b) => a - b);
  if (!positivas.length) return [];
  const teto = positivas[Math.min(positivas.length - 1, Math.floor(positivas.length * 0.95))];
  const saida = [0.2, 0.4, 0.6, 0.8].map((k) => redondo(teto * k));
  // Com pouquíssimo voto, dois cortes podem cair no mesmo número.
  return saida.filter((c, i) => c > 0 && c !== saida[i - 1]);
}

/** O degrau de uma célula: -1 sem voto nenhum, depois de 0 até cortes.length. */
export function degrau(f: number, cs: number[]): number {
  if (f <= 0) return -1;
  let d = 0;
  while (d < cs.length && f > cs[d]) d++;
  return d;
}

const porcento = (f: number) =>
  `${(Math.round(f * 10000) / 100).toLocaleString('pt-BR', { maximumFractionDigits: 2 })}%`;

/** Os rótulos da escala, um por degrau. */
export function rotulos(cs: number[]): string[] {
  if (!cs.length) return [];
  return [
    `até ${porcento(cs[0])}`,
    ...cs.slice(1).map((c, i) => `${porcento(cs[i])} a ${porcento(c)}`),
    `mais de ${porcento(cs[cs.length - 1])}`,
  ];
}

/** As n células com mais votos, da maior para a menor (o empate vai pela fatia). */
export function maisFortes(votos: ArrayLike<number>, validos: ArrayLike<number>, n: number): number[] {
  return Array.from(votos, (_, i) => i)
    .filter((i) => votos[i] > 0)
    .sort((a, b) => votos[b] - votos[a] || votos[b] / validos[b] - votos[a] / validos[a] || a - b)
    .slice(0, n);
}

/**
 * Quanto da votação veio dos 10% de células em que o nome teve mais votos. Perto de 10%, o voto
 * está espalhado pela cidade; bem acima, está concentrado em poucos lugares.
 */
export function concentracao(votos: ArrayLike<number>): { celulas: number; fatia: number } {
  const lista = Array.from(votos).sort((a, b) => b - a);
  const celulas = Math.ceil(lista.length / 10);
  const total = lista.reduce((t, q) => t + q, 0);
  const topo = lista.slice(0, celulas).reduce((t, q) => t + q, 0);
  return { celulas, fatia: total ? topo / total : 0 };
}

/** Sem acento e em minúsculas, para a busca. */
export const normalizar = (texto: string) =>
  texto.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();

/** Cada palavra do termo é o começo de uma palavra do texto, sem acento nem maiúscula. */
export function comeca(texto: string, termo: string): boolean {
  const palavras = normalizar(termo).trim().split(/\s+/).filter(Boolean);
  const doTexto = normalizar(texto).split(/[\s.'()-]+/);
  return palavras.every((p) => doTexto.some((w) => w.startsWith(p)));
}

/**
 * A busca: cada palavra digitada é o começo de uma palavra do nome; ou é o número de urna (ou o
 * começo dele); ou é a sigla do partido, que traz o partido e os candidatos dele. Os mais
 * votados primeiro.
 */
export function buscar(lista: Votavel[], termo: string, n: number): Votavel[] {
  const q = normalizar(termo).trim();
  const ordem = [...lista].sort((a, b) => b.total - a.total);
  if (!q) return ordem.filter((x) => x.tipo === 'candidato').slice(0, n);
  const casa = (x: Votavel) => {
    if (/^\d+$/.test(q)) return x.tipo === 'candidato' && x.id.startsWith(q);
    if (normalizar(x.partido) === q) return true;
    return comeca(x.nome, q);
  };
  // O partido com a sigla digitada vem antes dos candidatos dele.
  return ordem
    .filter(casa)
    .sort((a, b) => Number(b.tipo === 'partido') - Number(a.tipo === 'partido'))
    .slice(0, n);
}

// Região --------------------------------------------------------------------------------------
// O modo Região: a pessoa escolhe algumas células (ou um bairro) e vê quem foi votado ali,
// comparado com a cidade.

/** Uma linha do ranking da região: o índice na lista, os votos, a fatia e quantas vezes a
    fatia da cidade ela é. */
export interface NaRegiao {
  i: number;
  votos: number;
  fatia: number;
  razao: number;
}

/** A soma de uma lista de números nas células escolhidas. */
export function somar(v: ArrayLike<number>, celulas: number[]): number {
  let t = 0;
  for (const c of celulas) t += v[c];
  return t;
}

/**
 * Todos os nomes de um tipo na região, do mais votado para o menos. `validos` são os votos
 * válidos de cada célula; a cidade é a soma de todas.
 */
export function naRegiao(
  lista: Pick<Votavel, 'tipo' | 'total'>[],
  densos: ArrayLike<number>[],
  validos: ArrayLike<number>,
  celulas: number[],
  tipo: Votavel['tipo'],
): NaRegiao[] {
  const daRegiao = somar(validos, celulas);
  const daCidade = Array.from(validos).reduce((t, q) => t + q, 0);
  const saida: NaRegiao[] = [];
  for (const [i, x] of lista.entries()) {
    if (x.tipo !== tipo) continue;
    const votos = somar(densos[i], celulas);
    if (!votos) continue;
    const fatia = votos / daRegiao;
    saida.push({ i, votos, fatia, razao: fatia / (x.total / daCidade) });
  }
  return saida.sort((a, b) => b.votos - a.votos || a.i - b.i);
}

/**
 * Quem foi bem melhor ali do que na cidade: pelo menos 1% dos válidos da região (e 20 votos,
 * para uma escola pequena não virar notícia), com uma vez e meia a fatia da cidade ou mais.
 */
export function acimaDaMedia(linhas: NaRegiao[], validosDaRegiao: number, n: number): NaRegiao[] {
  const minimo = Math.max(20, validosDaRegiao * 0.01);
  return linhas
    .filter((l) => l.votos >= minimo && l.razao >= 1.5)
    .sort((a, b) => b.razao - a.razao)
    .slice(0, n);
}

/** 2.345 → "2,3×". */
export const vezes = (r: number) =>
  `${r.toLocaleString('pt-BR', { minimumFractionDigits: 1, maximumFractionDigits: 1 })}×`;
