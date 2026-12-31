// O mapa das casas na gaveta Casas (ADR 0021): a Avenida do Contorno fora de escala, com cada casa
// no ponto que pipeline/contorno.py calculou (lib/contorno.json). Aqui, na montagem, cada casa
// ganha o tamanho do dia, e as que encostam se afastam; a que saiu do lugar ganha uma linha fina
// até o ponto real. Sem acaso: o mesmo radar.json dá sempre o mesmo desenho.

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

const FOLGA = 2; // espaço entre duas casas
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
): (T & Arranjado)[] {
  const valido = (it: Item, p: Ponto) =>
    dentro(p, anel) === it.dentro && distanciaDaAvenida(p, anel) >= it.r * 0.8 + 1;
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
        const minimo = itens[i].r + itens[j].r + FOLGA;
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
    const x = Math.round(pos[i][0] * 10) / 10;
    const y = Math.round(pos[i][1] * 10) / 10;
    return { ...it, x, y, guia: Math.hypot(x - it.x0, y - it.y0) > Math.max(3, it.r * 0.6) };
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
