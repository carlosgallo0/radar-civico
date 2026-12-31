// As cadeiras de um plenário em semicírculo, para qualquer número de cadeiras (41 em BH, 77 na
// Assembleia, 81 no Senado, 513 na Câmara dos Deputados). Receita do Anexo C de
// docs/modulo_camara_votos.md. Sem dependência: os testes rodam com `node --test`.

export interface Posicao {
  /** 0 é a fileira de dentro. */
  fila: number;
  /** Em radianos: π na ponta esquerda, 0 na direita. */
  ang: number;
  /** Num semicírculo de raio 1 com centro em (0, 0); y cresce para baixo, então é ≤ 0. */
  x: number;
  y: number;
  /** A ordem da esquerda para a direita. */
  i: number;
}

export interface Opcoes {
  filas?: number;
  /** O raio da fileira de dentro, em fração do de fora. */
  rInt?: number;
  rExt?: number;
}

export function filasPara(n: number) {
  return Math.max(2, Math.round(Math.sqrt(n / 5)));
}

/** Devolve as n cadeiras na ordem esquerda → direita: basta dar a cadeira i ao i-ésimo da lista já ordenada. */
export function hemiciclo(n: number, { filas = filasPara(n), rInt = 0.45, rExt = 1 }: Opcoes = {}): Posicao[] {
  const raios = Array.from({ length: filas }, (_, i) => rInt + ((rExt - rInt) * i) / (filas - 1));
  const soma = raios.reduce((a, b) => a + b, 0);
  // Cada fileira leva cadeiras na proporção do comprimento; a sobra vai de fora para dentro.
  const porFila = raios.map((r) => Math.floor((n * r) / soma));
  for (let i = filas - 1; porFila.reduce((a, b) => a + b, 0) < n; i = (i - 1 + filas) % filas) porFila[i]++;
  return raios
    .flatMap((r, fila) =>
      Array.from({ length: porFila[fila] }, (_, k) => {
        const t = porFila[fila] === 1 ? 0.5 : k / (porFila[fila] - 1);
        const ang = Math.PI * (1 - t);
        return { fila, ang, x: r * Math.cos(ang), y: -r * Math.sin(ang) };
      }),
    )
    .sort((a, b) => b.ang - a.ang || a.fila - b.fila)
    .map((c, i) => ({ ...c, i }));
}

/** O maior raio de cadeira que não encosta na vizinha, nem na da fileira ao lado. */
export function raioDaCadeira(posicoes: Posicao[], { rInt = 0.45, rExt = 1 }: Opcoes = {}) {
  const filas = Math.max(...posicoes.map((p) => p.fila)) + 1;
  const passoEntreFilas = (rExt - rInt) / (filas - 1);
  let menor = passoEntreFilas;
  for (let f = 0; f < filas; f++) {
    const daFila = posicoes.filter((p) => p.fila === f);
    if (daFila.length < 2) continue;
    const r = rInt + f * passoEntreFilas;
    const angulo = Math.PI / (daFila.length - 1);
    menor = Math.min(menor, 2 * r * Math.sin(angulo / 2));
  }
  return menor * 0.42;
}

export interface ColunaDaPilha {
  acima: number;
  abaixo: number;
}

/**
 * Quantas bolinhas cabem lado a lado em cada coluna das pilhas, e o passo entre elas, para a
 * maior bolinha possível: uma de largura deixa o PL da Câmara dos Deputados (79 homens) com
 * bolinhas de 2 unidades; quatro de largura, com 6,6. O passo nunca passa de `passoMaximo` (o
 * tamanho das cadeiras no semicírculo) e, no empate, vale a coluna mais estreita.
 */
export function arrumarPilhas(
  colunas: ColunaDaPilha[],
  { larguraDaColuna, altura, passoMaximo }: { larguraDaColuna: number; altura: number; passoMaximo: number },
) {
  const maxA = Math.max(1, ...colunas.map((c) => c.acima));
  const maxB = Math.max(1, ...colunas.map((c) => c.abaixo));
  let melhor = { largura: 1, passo: 0 };
  for (let k = 1; k <= Math.max(maxA, maxB); k++) {
    const linhas = Math.ceil(maxA / k) + Math.ceil(maxB / k);
    const passo = Math.min(passoMaximo, (larguraDaColuna * 0.9) / k, altura / linhas);
    if (passo > melhor.passo + 1e-9) melhor = { largura: k, passo };
  }
  return { ...melhor, linhasAcima: Math.ceil(maxA / melhor.largura), linhasAbaixo: Math.ceil(maxB / melhor.largura) };
}

/** Onde fica a bolinha `k` de uma pilha com `n`, em linhas de `largura`: cada linha centrada. */
export function lugarNaPilha(k: number, n: number, largura: number) {
  const linha = Math.floor(k / largura);
  const naLinha = Math.min(largura, n - linha * largura);
  return { linha, deslocamento: (k % largura) - (naLinha - 1) / 2 };
}
