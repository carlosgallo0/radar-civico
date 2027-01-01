// As contas do "Quantos empregos cabem em uma hora", sem dados nem tela (testes em
// tests/empregos.test.mjs).

/** x, y, bairro e, depois, a parte dos empregos por meio de transporte, na ordem de `meios`. */
export type Lugar = number[];
const ANTES = 3;

/** Os degraus do mapa, em % dos empregos: o tom mais forte alcança mais. */
export const DEGRAUS = [10, 25, 50, 75];
export const NOMES = ['menos de 10%', '10 a 25%', '25 a 50%', '50 a 75%', '75% ou mais'];
export const degrau = (v: number) => DEGRAUS.filter((d) => v >= d).length;

/** O contorno de um hexágono a partir do próprio meio, em traços relativos. */
export function forma(pontas: number[][]) {
  const r = (v: number) => Math.round(v * 100) / 100;
  const passos = pontas.slice(1).map(([x, y], i) => `${r(x - pontas[i][0])} ${r(y - pontas[i][1])}`);
  return `m${pontas[0].join(' ')}l${passos.join(' ')}z`;
}
export const desenhoDe = (lugares: Lugar[], hex: string) => lugares.map(([x, y]) => `M${x} ${y}${hex}`).join('');

/** Um desenho por degrau: cinco formas grandes em vez de 2.548 pequenas. */
export function camadas(lugares: Lugar[], meio: number, hex: string) {
  const grupos: Lugar[][] = NOMES.map(() => []);
  for (const l of lugares) grupos[degrau(l[ANTES + meio])].push(l);
  return grupos.map((g) => desenhoDe(g, hex));
}

/** O hexágono debaixo do dedo, ou nada se o toque caiu longe de todos. */
export function maisPerto(lugares: Lugar[], x: number, y: number, limite: number) {
  let [melhor, menor] = [-1, limite];
  lugares.forEach((l, i) => {
    const d = Math.hypot(l[0] - x, l[1] - y);
    if (d < menor) [melhor, menor] = [i, d];
  });
  return melhor;
}

/** "43%", "<1%". */
export const porcento = (v: number) => (v > 0 && v < 1 ? '<1%' : `${Math.round(v)}%`);

/** "308 mil", "7 mil", "menos de mil". */
export function quantos(parte: number, total: number) {
  const mil = Math.round((parte * total) / 100_000);
  return mil ? `${mil.toLocaleString('pt-BR')} mil` : 'menos de mil';
}
