// O mapa das casas na gaveta Casas (ADR 0021): a BH inteira em escala, com cada casa no ponto que
// pipeline/contorno.py calculou (lib/contorno.json). Aqui ficam as contas: o tamanho de cada casa, o
// afastamento das que encostam (a que saiu do lugar ganha uma linha fina até o ponto real), o
// enquadramento das regiões escolhidas e o lugar dos nomes. Sem acaso: a mesma escolha dá sempre o
// mesmo desenho.

export type Ponto = [number, number];

/** Sigla para as casas em destaque; ícone do grupo para as outras com programa; ponto para as pequenas. */
export type Marca = 'sigla' | 'icone' | 'ponto' | 'link';

export interface Item {
  nome: string;
  /** O ponto da casa no desenho. */
  x0: number;
  y0: number;
  r: number;
  /** Dentro da Avenida do Contorno: o arranjo não deixa a casa atravessar a avenida. */
  dentro: boolean;
}

export interface Arranjado extends Item {
  x: number;
  y: number;
  /** Saiu do lugar o bastante para precisar da linha até o ponto real. */
  guia: boolean;
}

/** O tamanho da marca pelo número de programas: as em destaque crescem com a agenda. */
export function marcaDa(n: number, sigla?: string): { marca: Marca; r: number } {
  if (sigla) return { marca: 'sigla', r: Math.round(Math.min(19, Math.max(13, 11 + 1.3 * Math.sqrt(n)))) };
  if (n >= 3) return { marca: 'icone', r: 8 };
  if (n >= 1) return { marca: 'ponto', r: 4 };
  return { marca: 'link', r: 3 };
}

/** O ponto está dentro do polígono? */
export function dentro([x, y]: Ponto, anel: Ponto[]): boolean {
  let cruza = false;
  for (let i = 0, j = anel.length - 1; i < anel.length; j = i++) {
    const [ax, ay] = anel[i];
    const [bx, by] = anel[j];
    if (ay > y !== by > y && x < ax + ((y - ay) * (bx - ax)) / (by - ay)) cruza = !cruza;
  }
  return cruza;
}

/** A menor distância do ponto até a avenida. */
export function distanciaDaAvenida([x, y]: Ponto, anel: Ponto[]): number {
  let menor = Infinity;
  for (let i = 0, j = anel.length - 1; i < anel.length; j = i++) {
    const [ax, ay] = anel[j];
    const [bx, by] = anel[i];
    const dx = bx - ax;
    const dy = by - ay;
    const t = Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy || 1)));
    menor = Math.min(menor, Math.hypot(x - (ax + t * dx), y - (ay + t * dy)));
  }
  return menor;
}

const MOLA = 0.04; // quanto cada volta puxa a casa de volta para o seu ponto
const GIRO = 2.399963; // o ângulo de ouro, para separar casas no mesmo ponto sem sorteio

/**
 * Afasta as casas que encostam, sem tirar nenhuma do quadro e sem deixar nenhuma atravessar a
 * avenida ou ficar em cima dela. A maior se mexe menos.
 */
export function arranjar<T extends Item>(
  itens: T[],
  anel: Ponto[],
  centro: Ponto,
  largura: number,
  altura: number,
  voltas = 300,
  /** O espaço entre duas casas; no zoom, a unidade do desenho vale mais na tela. */
  folga = 2,
): (T & Arranjado)[] {
  const valido = (it: Item, p: Ponto) =>
    dentro(p, anel) === it.dentro && distanciaDaAvenida(p, anel) >= it.r * 0.8 + folga / 2;
  // Onde cada casa quer ficar: o seu ponto, ou o mais perto dele que não fica em cima da avenida
  // (a casa de fora se afasta do centro; a de dentro se aproxima).
  const alvo: Ponto[] = itens.map((it) => {
    const vx = it.x0 - centro[0];
    const vy = it.y0 - centro[1];
    const d = Math.hypot(vx, vy) || 1;
    const passo = it.dentro ? -1 : 1;
    let p: Ponto = [it.x0, it.y0];
    for (let k = 1; k <= 80 && !valido(it, p); k++) p = [it.x0 + (vx / d) * k * passo, it.y0 + (vy / d) * k * passo];
    return p;
  });
  const pos: Ponto[] = alvo.map((p) => [...p] as Ponto);
  // Casas no mesmo endereço começam já um pouco afastadas, cada uma para um lado.
  itens.forEach((it, i) => {
    const iguais = itens.slice(0, i).filter((o) => o.x0 === it.x0 && o.y0 === it.y0).length;
    if (iguais) pos[i] = [alvo[i][0] + Math.cos(iguais * GIRO), alvo[i][1] + Math.sin(iguais * GIRO)];
  });
  for (let volta = 0; volta < voltas; volta++) {
    const antes = pos.map((p) => [...p] as Ponto);
    for (let i = 0; i < itens.length; i++) {
      for (let j = i + 1; j < itens.length; j++) {
        let dx = pos[j][0] - pos[i][0];
        let dy = pos[j][1] - pos[i][1];
        let d = Math.hypot(dx, dy);
        const minimo = itens[i].r + itens[j].r + folga;
        if (d >= minimo) continue;
        if (d < 1e-6) {
          dx = Math.cos((i + j) * GIRO);
          dy = Math.sin((i + j) * GIRO);
          d = 1;
        }
        const empurra = (minimo - d) / d;
        const ri = itens[i].r ** 2;
        const rj = itens[j].r ** 2;
        const parteDeI = rj / (ri + rj);
        pos[i][0] -= dx * empurra * parteDeI;
        pos[i][1] -= dy * empurra * parteDeI;
        pos[j][0] += dx * empurra * (1 - parteDeI);
        pos[j][1] += dy * empurra * (1 - parteDeI);
      }
    }
    itens.forEach((it, i) => {
      pos[i][0] += (alvo[i][0] - pos[i][0]) * MOLA;
      pos[i][1] += (alvo[i][1] - pos[i][1]) * MOLA;
      pos[i][0] = Math.max(it.r + 1, Math.min(largura - it.r - 1, pos[i][0]));
      pos[i][1] = Math.max(it.r + 1, Math.min(altura - it.r - 1, pos[i][1]));
      // Atravessou a avenida ou parou em cima dela: volta para onde estava, se lá era bom.
      if (!valido(it, pos[i]) && valido(it, antes[i])) pos[i] = antes[i];
    });
  }
  return itens.map((it, i) => {
    const x = Math.round(pos[i][0] * 100) / 100;
    const y = Math.round(pos[i][1] * 100) / 100;
    return { ...it, x, y, guia: Math.hypot(x - it.x0, y - it.y0) > Math.max(3, it.r * 0.6) };
  });
}

/** Um retângulo no desenho: canto, largura e altura. */
export type Quadro = [number, number, number, number];

/** O maior zoom em que todos os pontos cabem no quadro, com a margem em volta (na medida da tela), na
 * proporção do quadro. Sem ponto nenhum, a cidade toda. */
export function enquadrar(pontos: Ponto[], largura: number, altura: number, margem = 40, maiorZoom = 8): Quadro {
  if (pontos.length === 0) return [0, 0, largura, altura];
  const xs = pontos.map((p) => p[0]);
  const ys = pontos.map((p) => p[1]);
  const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  const zoom = Math.max(
    1,
    Math.min(maiorZoom, (largura - 2 * margem) / (x1 - x0 || 1), (altura - 2 * margem) / (y1 - y0 || 1)),
  );
  const [w, h] = [largura / zoom, altura / zoom];
  return [(x0 + x1) / 2 - w / 2, (y0 + y1) / 2 - h / 2, w, h];
}

/** O zoom de um quadro: quantas vezes a BH inteira cabe na largura dele. */
export const zoomDo = (q: Quadro, largura: number) => largura / q[2];

/** O quadro não sai da cidade: menor que ela, fica dentro; o zoom vai de 1 (a BH inteira) a 8. */
export function prender([x, y, w, h]: Quadro, largura: number, altura: number, maiorZoom = 8): Quadro {
  const zoom = Math.min(maiorZoom, Math.max(1, largura / w));
  const [nw, nh] = [largura / zoom, altura / zoom];
  const [cx, cy] = [x + w / 2, y + h / 2];
  const nx = Math.min(largura - nw, Math.max(0, cx - nw / 2));
  const ny = Math.min(altura - nh, Math.max(0, cy - nh / 2));
  return [nx, ny, nw, nh];
}

/** Aproxima (fator > 1) ou afasta o quadro em volta de um ponto do desenho, que fica parado na tela:
 * o ponto debaixo do mouse, ou o meio dos dois dedos. */
export function zoomEm(q: Quadro, fator: number, [px, py]: Ponto, largura: number, altura: number, maiorZoom = 8): Quadro {
  const [x, y, w, h] = q;
  const zoom = Math.min(maiorZoom, Math.max(1, (largura / w) * fator));
  const [nw, nh] = [largura / zoom, altura / zoom];
  return prender([px - ((px - x) * nw) / w, py - ((py - y) * nh) / h, nw, nh], largura, altura, maiorZoom);
}

export type Caixa = { x0: number; y0: number; x1: number; y1: number };
export type Circulo = { x: number; y: number; r: number };
/** A largura média de uma letra dos nomes do mapa, na medida do quadro. */
export const LETRA = 4.9;
const seCruzam = (a: Caixa, b: Caixa) => a.x0 < b.x1 && b.x0 < a.x1 && a.y0 < b.y1 && b.y0 < a.y1;
const encosta = (c: Caixa, { x, y, r }: Circulo) =>
  Math.hypot(Math.max(c.x0 - x, 0, x - c.x1), Math.max(c.y0 - y, 0, y - c.y1)) < r + 1.5;

/** A caixa cabe no quadro sem passar por cima de casa nem de outro nome? */
export const livre = (c: Caixa, casas: Circulo[], ocupadas: Caixa[], largura: number, altura: number) =>
  c.x0 > 2 && c.x1 < largura - 2 && c.y0 > 2 && c.y1 < altura - 2 &&
  !casas.some((casa) => encosta(c, casa)) && !ocupadas.some((o) => seCruzam(o, c));

export type Ancora = 'start' | 'middle' | 'end';
export interface LugarDoNome {
  dx: number;
  dy: number;
  ancora: Ancora;
  /** Longe do ponto, a linha fina vai até aqui (a partir do ponto). */
  fio?: Ponto;
}
// Primeiro colado no ponto; sem lado livre, cada vez mais longe, com uma linha fina até ele.
const lados = [1, 2, 3, 4].flatMap((k) =>
  (
    [[5, 3, 'start'], [-5, 3, 'end'], [0, -5, 'middle'], [0, 11, 'middle'], [4, -4, 'start'], [-4, -4, 'end'],
      [4, 10, 'start'], [-4, 10, 'end']] as [number, number, Ancora][]
  ).map(([dx, dy, ancora]) => ({ k, dx: dx * k, dy: dy + (dy > 3 ? 4 : dy < 0 ? -4 : 0) * (k - 1), ancora })),
);

/** O lado livre em volta de cada ponto para escrever o nome, na ordem em que vieram; null é o nome que
 * não coube e fica sem escrever. As caixas usadas entram em `ocupadas`. */
export function colocarNomes(
  nomes: { nome: string; x: number; y: number }[],
  casas: Circulo[],
  ocupadas: Caixa[],
  largura: number,
  altura: number,
): (LugarDoNome | null)[] {
  return nomes.map(({ nome, x, y }) => {
    const w = nome.length * LETRA;
    for (const { k, dx, dy, ancora } of lados) {
      const x0 = x + dx - (ancora === 'start' ? 0 : ancora === 'end' ? w : w / 2);
      const caixa = { x0, y0: y + dy - 8, x1: x0 + w, y1: y + dy + 2.5 };
      if (!livre(caixa, casas, ocupadas, largura, altura)) continue;
      ocupadas.push(caixa);
      const fio: Ponto = [
        Math.min(Math.max(x, caixa.x0), caixa.x1) - x,
        Math.min(Math.max(y, caixa.y0 + 1), caixa.y1 - 1) - y,
      ];
      return { dx, dy, ancora, fio: k > 1 ? fio : undefined };
    }
    return null;
  });
}

const programas = (n: number) => `${n.toLocaleString('pt-BR')} ${n === 1 ? 'programa' : 'programas'}`;

/** A linha do balão sobre a agenda da casa: quantos programas tem, quantos passam pelos filtros de
 * agora e quantos têm dia marcado hoje. n = 0 é a casa que só tem o link da programação. Os filmes
 * das salas de rua podem passar de n: aí vale o total da casa. */
export function textoDaAgenda(n: number, passa: number, hoje: number, dia = 'hoje') {
  if (n === 0) return 'Programação no site da casa';
  if (passa === 0) return 'Nada com os filtros de agora';
  const quanto = passa < n ? `${passa} de ${programas(n)} com os filtros` : programas(n);
  return hoje > 0 ? `${quanto} · ${hoje} ${dia}` : quanto;
}

const CURTOS = ['dom', 'seg', 'ter', 'qua', 'qui', 'sex', 'sáb'];
const LONGOS = ['domingo', 'segunda', 'terça', 'quarta', 'quinta', 'sexta', 'sábado'];

/** O dia na régua da semana ("Hoje", "Amanhã", "sáb 2") e nas frases do mapa ("hoje", "no sábado",
 * "no sábado, 2/1"). Os dias vêm como "2027-01-02". */
export function nomeDoDia(dia: string, hoje: string, amanha: string) {
  if (dia === hoje) return { curto: 'Hoje', semData: 'hoje', comData: 'hoje' };
  if (dia === amanha) return { curto: 'Amanhã', semData: 'amanhã', comData: 'amanhã' };
  const semana = new Date(`${dia}T12:00:00Z`).getUTCDay();
  const artigo = semana === 0 || semana === 6 ? 'no' : 'na';
  const data = `${Number(dia.slice(8, 10))}/${Number(dia.slice(5, 7))}`;
  return {
    curto: `${CURTOS[semana]} ${Number(dia.slice(8, 10))}`,
    semData: `${artigo} ${LONGOS[semana]}`,
    comData: `${artigo} ${LONGOS[semana]}, ${data}`,
  };
}

// Perto de mim ------------------------------------------------------------------------------------

/** 15 minutos a pé: a 80 m por minuto, com as ruas 30% mais longas que a linha reta. */
export const A_PE = { minutos: 15, metrosPorMinuto: 80, desvio: 1.3 };
export const minutosAPe = (metrosEmLinhaReta: number) =>
  Math.max(1, Math.round((metrosEmLinhaReta * A_PE.desvio) / A_PE.metrosPorMinuto));
/** Até onde, em linha reta, cabem os 15 minutos. */
export const RAIO_A_PE = (A_PE.minutos * A_PE.metrosPorMinuto) / A_PE.desvio;

/** Latitude e longitude (WGS 84, o GPS do aparelho) para UTM 23 S, a projeção do BHMap. O SIRGAS
 * 2000 e o WGS 84 diferem em centímetros. */
export function utmDe(lat: number, lon: number): Ponto {
  const a = 6378137;
  const f = 1 / 298.257223563;
  const k0 = 0.9996;
  const e2 = f * (2 - f);
  const ep2 = e2 / (1 - e2);
  const φ = (lat * Math.PI) / 180;
  const λ = ((lon + 45) * Math.PI) / 180; // o meridiano central do fuso 23 é 45° O
  const n = a / Math.sqrt(1 - e2 * Math.sin(φ) ** 2);
  const t = Math.tan(φ) ** 2;
  const c = ep2 * Math.cos(φ) ** 2;
  const A = Math.cos(φ) * λ;
  const [e4, e6] = [e2 * e2, e2 * e2 * e2];
  const m =
    a *
    ((1 - e2 / 4 - (3 * e4) / 64 - (5 * e6) / 256) * φ -
      ((3 * e2) / 8 + (3 * e4) / 32 + (45 * e6) / 1024) * Math.sin(2 * φ) +
      ((15 * e4) / 256 + (45 * e6) / 1024) * Math.sin(4 * φ) -
      ((35 * e6) / 3072) * Math.sin(6 * φ));
  const leste =
    500000 + k0 * n * (A + ((1 - t + c) * A ** 3) / 6 + ((5 - 18 * t + t * t + 72 * c - 58 * ep2) * A ** 5) / 120);
  const norte =
    10000000 +
    k0 *
      (m +
        n *
          Math.tan(φ) *
          ((A * A) / 2 +
            ((5 - t + 9 * c + 4 * c * c) * A ** 4) / 24 +
            ((61 - 58 * t + t * t + 600 * c - 330 * ep2) * A ** 6) / 720));
  return [leste, norte];
}

/** Sem acento e em minúsculas, para achar "santa ines" em "Santa Inês". */
export const semAcento = (texto: string) =>
  texto.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLowerCase().trim();

// O calor por regional ---------------------------------------------------------------------------

export type CalorDaRegiao = { programas: number; gratis: number; porCemMil: number; parteGratis: number; calor: number };

/** Programas por 100 mil moradores em cada regional, quanto disso é grátis e a cor (de 0 a 1). A cor
 * vai em escala de logaritmo: o Hipercentro, com poucos moradores e muita casa, fica dezenas de vezes
 * acima das outras, e numa escala reta todas as outras ficariam da mesma cor. Sem programa, 0. */
export function calorDasRegioes(
  contas: Record<string, [number, number]>,
  moradores: Record<string, number>,
): Record<string, CalorDaRegiao> {
  const linhas = Object.entries(moradores).map(([nome, gente]) => {
    const [programas = 0, gratis = 0] = contas[nome] ?? [];
    return { nome, programas, gratis, porCemMil: gente > 0 ? (programas / gente) * 100000 : 0 };
  });
  const comPrograma = linhas.map((l) => l.porCemMil).filter((v) => v > 0);
  const [menor, maior] = [Math.min(...comPrograma), Math.max(...comPrograma)];
  const calor = (v: number) =>
    v <= 0 ? 0 : maior === menor ? 1 : 0.15 + (0.85 * Math.log(v / menor)) / Math.log(maior / menor);
  return Object.fromEntries(
    linhas.map((l) => [
      l.nome,
      {
        programas: l.programas,
        gratis: l.gratis,
        porCemMil: l.porCemMil,
        parteGratis: l.programas ? l.gratis / l.programas : 0,
        calor: calor(l.porCemMil),
      },
    ]),
  );
}

/** "12", "3,4", "0,8": uma casa decimal só abaixo de 10. */
export const numeroCurto = (v: number) =>
  v.toLocaleString('pt-BR', { maximumFractionDigits: v < 10 ? 1 : 0 });

