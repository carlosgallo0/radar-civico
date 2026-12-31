// Os mapas de votos (docs/modulo_camara_votos.md, F3), na hora do build e sem biblioteca de mapa.
// Os arquivos saem de pipeline/mapa_votos.py, um par por eleição, em public/eleicoes/<id>/:
// celulas.geojson (as áreas) e votos.json (os votos de cada área, por partido e candidato).
//
// Uma eleição é um recorte (onde), um cargo e um turno. Hoje só BH, vereador, 2024; Minas e
// Brasil entram pela mesma lista, com outra unidade (município no lugar da célula).
// Este arquivo não importa nada do site, para o teste rodar no Node sem o radar.json.
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';

export interface Eleicao {
  id: string;
  /** A instância do site em que o mapa aparece (bh, mg, br). */
  onde: string;
  cargo: string;
  ano: number;
  turno: number;
  /** O nome da unidade do mapa, no singular e no plural. */
  unidade: [string, string];
}

export const ELEICOES: Eleicao[] = [
  { id: 'bh-2024-vereador', onde: 'bh', cargo: 'Vereador', ano: 2024, turno: 1, unidade: ['área', 'áreas'] },
];

interface Feicao {
  id: number;
  geometry: { type: 'Polygon' | 'MultiPolygon'; coordinates: number[][][] | number[][][][] };
  properties: { locais: string[]; bairro: string; eleitores: number; ponto: [number, number] };
}

export interface Votos {
  eleicao: string;
  cargo: string;
  turno: number;
  fontes: Record<string, string>;
  resumo: Record<string, unknown> & { fatia_mediana_do_lider: number };
  validos: number[];
  brancos: number[];
  nulos: number[];
  /** Por sigla: [célula, votos], só onde houve voto. Inclui o voto de legenda. */
  partidos: Record<string, [number, number][]>;
  candidatos: Record<
    string,
    { nome: string; numero: string; partido: string; situacao: string; genero?: string; votos: [number, number][] }
  >;
}

function pasta(id: string) {
  // O build roda de site/; o teste também. Da raiz do repositório, procura em site/.
  for (const base of ['public', 'site/public']) {
    const p = join(process.cwd(), base, 'eleicoes', id);
    if (existsSync(p)) return p;
  }
  throw new Error(`Eleição sem arquivos em public/eleicoes/${id}: rode pipeline.mapa_votos`);
}

export function ler(id: string): { celulas: Feicao[]; votos: Votos } {
  const p = pasta(id);
  const geo = JSON.parse(readFileSync(join(p, 'celulas.geojson'), 'utf-8'));
  const votos = JSON.parse(readFileSync(join(p, 'votos.json'), 'utf-8')) as Votos;
  return { celulas: geo.features, votos };
}

// Nomes ------------------------------------------------------------------------------------------

const MINUSCULAS = new Set(['a', 'as', 'o', 'os', 'da', 'das', 'de', 'do', 'dos', 'e', 'em', 'na', 'no']);

const ROMANOS = /^(i{1,3}|iv|v|vi{1,3}|ix|x{1,3})$/;

/** "ESCOLA MUNICIPAL DE BELO HORIZONTE" → "Escola Municipal de Belo Horizonte". */
export function nomeProprio(texto: string): string {
  return texto
    .toLowerCase()
    .split(/\s+/)
    .filter(Boolean)
    .map((p, i) =>
      i > 0 && ROMANOS.test(p)
        ? p.toUpperCase()
        : i > 0 && MINUSCULAS.has(p)
          ? p
          : p.charAt(0).toUpperCase() + p.slice(1),
    )
    .join(' ');
}

// Desenho -----------------------------------------------------------------------------------------

export interface Projecao {
  largura: number;
  altura: number;
  /** [lon, lat] → [x, y] em pixels do desenho. */
  xy: (p: number[]) => [number, number];
}

/** Equirretangular com o cosseno da latitude média: na escala de uma cidade, não se vê erro. */
export function projecao(celulas: Feicao[], largura: number): Projecao {
  let [x0, x1, y0, y1] = [Infinity, -Infinity, Infinity, -Infinity];
  for (const c of celulas)
    for (const anel of aneis(c))
      for (const [lon, lat] of anel) {
        x0 = Math.min(x0, lon);
        x1 = Math.max(x1, lon);
        y0 = Math.min(y0, lat);
        y1 = Math.max(y1, lat);
      }
  const kx = Math.cos((((y0 + y1) / 2) * Math.PI) / 180);
  const k = largura / ((x1 - x0) * kx);
  return {
    largura,
    altura: Math.ceil((y1 - y0) * k),
    xy: ([lon, lat]) => [(lon - x0) * kx * k, (y1 - lat) * k],
  };
}

function aneis(c: Feicao): number[][][] {
  return c.geometry.type === 'Polygon'
    ? (c.geometry.coordinates as number[][][])
    : (c.geometry.coordinates as number[][][][]).flat();
}

const um = (v: number) => (Math.round(v * 10) / 10).toString();

/** O contorno da célula como `d` de um <path>, com um décimo de pixel. */
export function caminho(c: Feicao, proj: Projecao): string {
  return aneis(c)
    .map((anel) => 'M' + anel.map((p) => proj.xy(p).map(um).join(',')).join('L') + 'Z')
    .join('');
}

function areaDoAnel(anel: [number, number][]) {
  let a = 0;
  for (let i = 0, j = anel.length - 1; i < anel.length; j = i++)
    a += (anel[j][0] + anel[i][0]) * (anel[j][1] - anel[i][1]);
  return Math.abs(a / 2);
}

export const areaEmPixels = (c: Feicao, proj: Projecao) =>
  aneis(c).reduce((t, anel, i) => t + (i === 0 || c.geometry.type === 'MultiPolygon' ? 1 : -1) * areaDoAnel(anel.map(proj.xy)), 0);

// Contas da cidade ----------------------------------------------------------------------------

export interface Celula {
  id: number;
  /** Os partidos com mais votos; mais de um quando empatam. */
  lideres: string[];
  /** A parte dos votos válidos que o partido à frente teve, de 0 a 1. */
  fatia: number;
  validos: number;
  brancos: number;
  nulos: number;
  eleitores: number;
  locais: string[];
  bairro: string;
  ponto: [number, number];
}

export function cidade(celulas: Feicao[], votos: Votos): Celula[] {
  const porCelula: Map<string, number>[] = celulas.map(() => new Map());
  for (const [sigla, pares] of Object.entries(votos.partidos))
    for (const [c, q] of pares) porCelula[c].set(sigla, q);
  return celulas.map((f, c) => {
    const maior = Math.max(...porCelula[c].values());
    const lideres = [...porCelula[c]].filter(([, q]) => q === maior).map(([s]) => s).sort();
    return {
      id: c,
      lideres,
      fatia: maior / votos.validos[c],
      validos: votos.validos[c],
      brancos: votos.brancos[c],
      nulos: votos.nulos[c],
      eleitores: f.properties.eleitores,
      locais: f.properties.locais,
      bairro: f.properties.bairro,
      ponto: f.properties.ponto,
    };
  });
}

/** Quantas células cada partido lidera sozinho, do que mais lidera ao que menos; e os empates. */
export function liderancas(cs: Celula[]) {
  const n = new Map<string, number>();
  for (const c of cs) if (c.lideres.length === 1) n.set(c.lideres[0], (n.get(c.lideres[0]) ?? 0) + 1);
  return {
    partidos: [...n].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).map(([sigla, celulas]) => ({ sigla, celulas })),
    empates: cs.filter((c) => c.lideres.length > 1),
  };
}

export function mediana(valores: number[]) {
  const v = [...valores].sort((a, b) => a - b);
  const m = v.length >> 1;
  return v.length % 2 ? v[m] : (v[m - 1] + v[m]) / 2;
}

/**
 * Os degraus da intensidade: a cor é do partido à frente, a força é a fatia dele.
 * Em 2024 a fatia mediana foi 17,8%: com cor cheia em todas, o mapa mentiria.
 */
export const DEGRAUS_DA_FATIA = [
  { ate: 0.15, rotulo: 'até 15%', opacidade: 0.28 },
  { ate: 0.2, rotulo: '15 a 20%', opacidade: 0.45 },
  { ate: 0.25, rotulo: '20 a 25%', opacidade: 0.62 },
  { ate: 0.35, rotulo: '25 a 35%', opacidade: 0.8 },
  { ate: Infinity, rotulo: 'mais de 35%', opacidade: 1 },
];

export const degrauDaFatia = (f: number) => DEGRAUS_DA_FATIA.findIndex((d) => f <= d.ate);

/** Os n candidatos mais votados em cada célula: [sq, votos], do mais votado ao menos. */
export function maisVotadosPorCelula(votos: Votos, celulas: number, n: number): [string, number][][] {
  const por: [string, number][][] = Array.from({ length: celulas }, () => []);
  for (const [sq, c] of Object.entries(votos.candidatos)) for (const [i, q] of c.votos) por[i].push([sq, q]);
  return por.map((l) => l.sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).slice(0, n));
}

// Círculos ---------------------------------------------------------------------------------------

export interface Circulo {
  id: number;
  x: number;
  y: number;
  r: number;
}

/**
 * Um círculo por célula, com a área proporcional ao eleitorado, no ponto da escola, empurrados
 * até não se encostarem. Mesma ideia dos "quadrados" do Nexo: a área do mapa engana, porque as
 * células grandes da periferia têm, muitas vezes, menos eleitores que as pequenas do centro.
 */
export function circulos(cs: Celula[], proj: Projecao, areaTotal: number, ocupacao = 0.42): Circulo[] {
  const soma = cs.reduce((t, c) => t + c.eleitores, 0);
  const k = Math.sqrt((ocupacao * areaTotal) / (Math.PI * soma));
  const bolas = cs.map((c) => {
    const [x, y] = proj.xy(c.ponto);
    return { id: c.id, x, y, x0: x, y0: y, r: k * Math.sqrt(c.eleitores) };
  });
  const folga = 0.6;
  for (let volta = 0; volta < 160; volta++) {
    // Uma mola fraca puxa cada um de volta ao lugar da escola; depois, ninguém se encosta.
    for (const b of bolas) {
      b.x += (b.x0 - b.x) * 0.02;
      b.y += (b.y0 - b.y) * 0.02;
    }
    for (let i = 0; i < bolas.length; i++)
      for (let j = i + 1; j < bolas.length; j++) {
        const a = bolas[i];
        const b = bolas[j];
        let dx = b.x - a.x;
        let dy = b.y - a.y;
        const minimo = a.r + b.r + folga;
        const d2 = dx * dx + dy * dy;
        if (d2 >= minimo * minimo) continue;
        let d = Math.sqrt(d2);
        if (d < 1e-6) [dx, dy, d] = [1e-3 * (j - i), 1e-3, 1e-3];
        const empurra = (minimo - d) / d / 2;
        a.x -= dx * empurra;
        a.y -= dy * empurra;
        b.x += dx * empurra;
        b.y += dy * empurra;
      }
  }
  return bolas.map(({ id, x, y, r }) => ({ id, x, y, r }));
}
