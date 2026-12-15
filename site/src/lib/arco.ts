// O arco do dia na capa: a meia elipse por onde o sol (de dia) e a lua (de noite) andam.
// Não tem lugar fixo: a cada tamanho de tela, ela é encaixada no céu livre, abaixo do texto e
// da previsão e acima da crista, com as pontas escondidas atrás da serra.

/** Um retângulo na capa, em px, com y crescendo para baixo. */
export interface Caixa {
  x0: number;
  y0: number;
  x1: number;
  y1: number;
}

/** A meia elipse: centro em x, meia largura, a linha das pontas (y) e a altura do pico sobre ela. */
export interface Arco {
  xc: number;
  a: number;
  base: number;
  h: number;
}

export interface Regras {
  /** Distância mínima entre o arco e o texto (já conta o raio do astro). */
  folga: number;
  /** Quanto o astro, no miolo do arco, fica acima da crista. */
  folgaDaCrista: number;
  /** Quanto as pontas descem abaixo da crista, para sumirem atrás dela. */
  afundar: number;
  /** A altura do pico não passa desta fração da meia largura: menor, mais achatado. */
  achatamento: number;
  /** Abaixo desta altura, o arco não vale a pena: não aparece. */
  minimo: number;
  /** Quanto do céu livre o arco usa, de 0 (rente à crista) a 1 (até perto do texto). */
  uso: number;
  /** A largura mínima do arco, em fração da capa: um arquinho num canto não conta o dia. */
  largura: number;
}

/** Os pontos (x, y) de um relevo "M0 420 L x y x y … L1600 420Z", sem os dois cantos de baixo. */
export function pontosDoRelevo(d: string): [number, number][] {
  const n = d.match(/-?\d+(\.\d+)?/g)!.map(Number);
  const pontos: [number, number][] = [];
  for (let i = 0; i + 1 < n.length; i += 2) pontos.push([n[i], n[i + 1]]);
  return pontos.slice(1, -1);
}

/**
 * A crista: para cada x da capa (de `passo` em `passo` px), o y mais alto entre as camadas do relevo.
 * `caixa` é onde o desenho de 1600 × 420 está na capa (o relevo é esticado, sem manter a proporção).
 */
export function crista(camadas: [number, number][][], caixa: Caixa, largura: number, passo: number) {
  const sx = (caixa.x1 - caixa.x0) / 1600;
  const sy = (caixa.y1 - caixa.y0) / 420;
  const ys: number[] = [];
  for (let x = 0; x <= largura + passo; x += passo) {
    const vx = (x - caixa.x0) / sx;
    let topo = Infinity;
    for (const p of camadas) {
      let i = 1;
      while (i < p.length - 1 && p[i][0] < vx) i++;
      const [x0, y0] = p[i - 1];
      const [x1, y1] = p[i];
      const t = x1 === x0 ? 0 : Math.min(Math.max((vx - x0) / (x1 - x0), 0), 1);
      topo = Math.min(topo, y0 + t * (y1 - y0));
    }
    ys.push(caixa.y0 + topo * sy);
  }
  return (x: number) => ys[Math.min(Math.max(Math.round(x / passo), 0), ys.length - 1)];
}

/** Quanto da altura do pico vale em x: 1 no meio, 0 nas pontas. */
function seno(arco: Pick<Arco, 'xc' | 'a'>, x: number) {
  const u = (x - arco.xc) / arco.a;
  return Math.sqrt(Math.max(0, 1 - u * u));
}

/**
 * O maior arco que cabe: passa por baixo de todo texto, fica acima da crista no miolo e
 * esconde as pontas atrás dela. Sem lugar, devolve undefined.
 */
export function encaixar(
  largura: number,
  cristaEm: (x: number) => number,
  obstaculos: Caixa[],
  r: Regras,
): Arco | undefined {
  const passo = Math.max(largura / 80, 4);
  let melhor: Arco | undefined;
  let nota = 0;
  for (let esq = 0; esq <= largura * (1 - r.largura); esq += passo) {
    for (let dir = largura; dir >= esq + largura * r.largura; dir -= passo) {
      const a = (dir - esq) / 2;
      const xc = esq + a;
      const base = Math.max(cristaEm(esq), cristaEm(dir)) + r.afundar;
      // O teto: o texto, a borda de cima da capa e o achatamento.
      let teto = Math.min(r.achatamento * a, base - r.folga);
      for (const o of obstaculos) {
        if (o.x1 + r.folga < esq || o.x0 - r.folga > dir || o.y0 > base) continue;
        // O ponto do obstáculo mais perto do meio do arco é o que mais aperta.
        const x = Math.min(Math.max(xc, o.x0 - r.folga), o.x1 + r.folga);
        teto = Math.min(teto, (base - o.y1 - r.folga) / Math.max(seno({ xc, a }, x), 0.05));
      }
      // O piso: no miolo (sem as pontas), o arco fica acima da crista.
      let piso = r.minimo;
      for (let x = xc - 0.8 * a; x <= xc + 0.8 * a; x += passo) {
        piso = Math.max(piso, (base - cristaEm(x) + r.folgaDaCrista) / seno({ xc, a }, x));
      }
      if (teto < piso) continue;
      const h = piso + r.uso * (teto - piso);
      // Vale a área visível: largo e alto ao mesmo tempo.
      const visivel = a * (h - (base - Math.min(cristaEm(xc), base)));
      if (visivel > nota) {
        nota = visivel;
        melhor = { xc, a, base, h };
      }
    }
  }
  return melhor;
}

/** O ponto do arco na fração f do caminho (0 numa ponta, 1 na outra), andando por igual no ângulo. */
export function pontoDoArco(arco: Arco, f: number): [number, number] {
  const angulo = Math.PI * Math.min(Math.max(f, 0), 1);
  return [arco.xc - arco.a * Math.cos(angulo), arco.base - arco.h * Math.sin(angulo)];
}

/** O desenho do arco, da ponta esquerda até a fração f (1 = inteiro). */
export function desenhoDoArco(arco: Arco, f = 1) {
  const [x, y] = pontoDoArco(arco, f);
  const n = (v: number) => v.toFixed(1);
  return `M${n(arco.xc - arco.a)} ${n(arco.base)}A${n(arco.a)} ${n(arco.h)} 0 0 1 ${n(x)} ${n(y)}`;
}
