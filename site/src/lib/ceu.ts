// O céu de BH, calculado no aparelho de quem lê: sem rede e sem custo.
// Sol: as fórmulas da NOAA (erram por um ou dois minutos).
// Lua: o algoritmo de Jean Meeus (Astronomical Algorithms, cap. 49), o mesmo dos almanaques;
// os instantes das fases batem com as tabelas publicadas por poucos minutos.

export const BH = { lat: -19.92, lon: -43.94 };
const RAD = Math.PI / 180;
const MIN = 60e3;
const DIA = 864e5;
/** Brasília não tem horário de verão desde 2019: UTC−3 o ano todo. */
const FUSO = -3 * 3600e3;

// Sol ----------------------------------------------------------------------

/** Altura do sol sobre o horizonte de BH, em graus. */
export function alturaDoSol(agora: Date) {
  const inicioDoAno = Date.UTC(agora.getUTCFullYear(), 0, 1);
  const horas = agora.getUTCHours() + agora.getUTCMinutes() / 60 + agora.getUTCSeconds() / 3600;
  const dia = Math.floor((agora.getTime() - inicioDoAno) / DIA);
  const g = ((2 * Math.PI) / 365) * (dia + (horas - 12) / 24);
  const equacaoDoTempo =
    229.18 *
    (0.000075 + 0.001868 * Math.cos(g) - 0.032077 * Math.sin(g) - 0.014615 * Math.cos(2 * g) - 0.040849 * Math.sin(2 * g));
  const declinacao =
    0.006918 -
    0.399912 * Math.cos(g) +
    0.070257 * Math.sin(g) -
    0.006758 * Math.cos(2 * g) +
    0.000907 * Math.sin(2 * g) -
    0.002697 * Math.cos(3 * g) +
    0.00148 * Math.sin(3 * g);
  const minutosSolares = horas * 60 + equacaoDoTempo + 4 * BH.lon;
  const angulo = (minutosSolares / 4 - 180) * RAD;
  const seno =
    Math.sin(BH.lat * RAD) * Math.sin(declinacao) + Math.cos(BH.lat * RAD) * Math.cos(declinacao) * Math.cos(angulo);
  return Math.asin(seno) / RAD;
}

/** Meia-noite de Brasília do dia em que está `agora`. */
export function meiaNoite(agora: Date) {
  const local = agora.getTime() + FUSO;
  return new Date(local - (((local % DIA) + DIA) % DIA) - FUSO);
}

/** Nascer e pôr do sol no dia de Brasília de `agora` (o disco toca o horizonte: −0,833°). */
export function nascerEPor(agora: Date) {
  const inicio = meiaNoite(agora).getTime();
  const alvo = -0.833;
  let nascer: Date | undefined;
  let por: Date | undefined;
  let antes = alturaDoSol(new Date(inicio)) - alvo;
  for (let t = inicio + 5 * MIN; t <= inicio + DIA; t += 5 * MIN) {
    const agoraH = alturaDoSol(new Date(t)) - alvo;
    if (antes < 0 !== agoraH < 0) {
      const cruzou = new Date(t - 5 * MIN + (5 * MIN * antes) / (antes - agoraH));
      if (antes < 0) nascer = cruzou;
      else por = cruzou;
    }
    antes = agoraH;
  }
  return { nascer: nascer!, por: por! };
}

// Lua ----------------------------------------------------------------------

export const NOMES = ['Lua nova', 'Lua crescente', 'Lua cheia', 'Lua minguante'] as const;

/** Instante de uma fase principal (Meeus, cap. 49). k inteiro: nova; +0,25 crescente; +0,5 cheia; +0,75 minguante. */
function instanteDaFase(k: number): Date {
  const T = k / 1236.85;
  let jde =
    2451550.09766 + 29.530588861 * k + 0.00015437 * T ** 2 - 0.00000015 * T ** 3 + 0.00000000073 * T ** 4;
  const E = 1 - 0.002516 * T - 0.0000074 * T ** 2;
  const M = (2.5534 + 29.1053567 * k - 0.0000014 * T ** 2 - 0.00000011 * T ** 3) * RAD;
  const Ml = (201.5643 + 385.81693528 * k + 0.0107582 * T ** 2 + 0.00001238 * T ** 3 - 0.000000058 * T ** 4) * RAD;
  const F = (160.7108 + 390.67050284 * k - 0.0016118 * T ** 2 - 0.00000227 * T ** 3 + 0.000000011 * T ** 4) * RAD;
  const O = (124.7746 - 1.56375588 * k + 0.0020672 * T ** 2 + 0.00000215 * T ** 3) * RAD;
  const s = Math.sin;
  const fase = Math.round((k - Math.floor(k)) * 4) % 4;
  if (fase === 0 || fase === 2) {
    const [a, b, c, d, e, f, g] =
      fase === 0
        ? [-0.4072, 0.17241, 0.01608, 0.01039, 0.00739, -0.00514, 0.00208]
        : [-0.40614, 0.17302, 0.01614, 0.01043, 0.00734, -0.00515, 0.00209];
    jde +=
      a * s(Ml) +
      b * E * s(M) +
      c * s(2 * Ml) +
      d * s(2 * F) +
      e * E * s(Ml - M) +
      f * E * s(Ml + M) +
      g * E * E * s(2 * M) -
      0.00111 * s(Ml - 2 * F) -
      0.00057 * s(Ml + 2 * F) +
      0.00056 * E * s(2 * Ml + M) -
      0.00042 * s(3 * Ml) +
      0.00042 * E * s(M + 2 * F) +
      0.00038 * E * s(M - 2 * F) -
      0.00024 * E * s(2 * Ml - M) -
      0.00017 * s(O);
  } else {
    jde +=
      -0.62801 * s(Ml) +
      0.17172 * E * s(M) -
      0.01183 * E * s(Ml + M) +
      0.00862 * s(2 * Ml) +
      0.00804 * s(2 * F) +
      0.00454 * E * s(Ml - M) +
      0.00204 * E * E * s(2 * M) -
      0.0018 * s(Ml - 2 * F) -
      0.0007 * s(Ml + 2 * F) -
      0.0004 * s(3 * Ml) -
      0.00034 * E * s(2 * Ml - M) +
      0.00032 * E * s(M + 2 * F) +
      0.00032 * E * s(M - 2 * F) -
      0.00028 * E * E * s(Ml + 2 * M) +
      0.00027 * E * s(2 * Ml + M) -
      0.00017 * s(O);
    const W =
      0.00306 -
      0.00038 * E * Math.cos(M) +
      0.00026 * Math.cos(Ml) -
      0.00002 * Math.cos(Ml - M) +
      0.00002 * Math.cos(Ml + M) +
      0.00002 * Math.cos(2 * F);
    jde += fase === 1 ? W : -W;
  }
  // Dia juliano (tempo terrestre) para UTC: ΔT de uns 70 segundos.
  return new Date((jde - 2440587.5) * DIA - 70e3);
}

export interface Lua {
  /** 0 nova, 1 crescente, 2 cheia, 3 minguante: a fase do calendário, que vale até a próxima. */
  fase: number;
  nome: (typeof NOMES)[number];
  desde: Date;
  ate: Date;
  proximaCheia: Date;
  /** Quanto do disco está aceso, de 0 a 1. */
  luz: number;
  /** Quanto da lunação já passou, de 0 (nova) a 1 (a próxima nova). */
  giro: number;
}

export function lua(agora: Date): Lua {
  // Um palpite pelo mês médio, depois o ajuste pelos instantes de verdade.
  const t = agora.getTime();
  let k = Math.floor(((t - Date.UTC(2000, 0, 6, 18, 14)) / DIA / 29.530588861) * 4) / 4 - 0.5;
  while (instanteDaFase(k + 0.25).getTime() <= t) k += 0.25;
  while (instanteDaFase(k).getTime() > t) k -= 0.25;
  const desde = instanteDaFase(k);
  const ate = instanteDaFase(k + 0.25);
  const fase = Math.round((k - Math.floor(k)) * 4) % 4;
  // Entre duas fases, o ângulo avança por igual: dá a fração acesa sem mais contas.
  const giro = (fase + (t - desde.getTime()) / (ate.getTime() - desde.getTime())) / 4;
  let cheia = Math.floor(k) + 0.5;
  while (instanteDaFase(cheia).getTime() <= t) cheia += 1;
  return {
    fase,
    nome: NOMES[fase],
    desde,
    ate,
    proximaCheia: instanteDaFase(cheia),
    luz: (1 - Math.cos(2 * Math.PI * giro)) / 2,
    giro,
  };
}

/**
 * O desenho da parte acesa, num quadro de 24 × 24 com a lua de raio r no centro.
 * No hemisfério sul a lua aparece invertida: crescendo, acende à esquerda e forma um C.
 */
export function desenhoDaLua(giro: number, r = 8.5) {
  const topo = 12 - r;
  const pe = 12 + r;
  const crescendo = giro < 0.5;
  const luz = (1 - Math.cos(2 * Math.PI * giro)) / 2;
  const rx = (r * Math.abs(1 - 2 * luz)).toFixed(2);
  const fina = luz < 0.5;
  // Borda: do topo ao pé, pelo lado aceso. Linha da sombra: do pé de volta ao topo.
  const borda = crescendo ? 0 : 1;
  // Fina, a sombra curva para o lado aceso; cheia demais, para o outro.
  const sombra = crescendo === fina ? 1 : 0;
  return `M12 ${topo}A${r} ${r} 0 0 ${borda} 12 ${pe}A${rx} ${r} 0 0 ${sombra} 12 ${topo}Z`;
}
