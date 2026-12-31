// A ficha de cada épico (B5 do backlog): tudo o que o Radar sabe dele numa página só, separado
// pelos três fluxos de Kingdon: problemas (notícias), soluções (casos de outras cidades) e
// política (leis e projetos). Os números vêm do painel (painel.ts), com data e link.
import { casos, epicos, radar, type Epico, type Lei, type MarcaDeEpico, type Noticia } from './dados';
import { aberturaDe, leisDeBH, type Abertura, type LeiDoSubtema } from './leitura';
import { painel, type Indicador } from './painel';

/** O endereço da ficha: "/epicos/direito-a-cidade/". */
export const fichaDoEpico = (id: string) => `/epicos/${id.replaceAll('_', '-')}/`;

/** Quantas notícias aparecem em cada subtema, e quantas leis no fim. */
export const POR_SUBTEMA = 5;
export const LEIS = 6;
const LEIS_DO_SUBTEMA = 2;

const marca = (item: { epicos?: MarcaDeEpico[] }, epico: string) =>
  item.epicos?.find((m) => m.epico === epico);
const maisNovas = (a: { data: string }, b: { data: string }) => b.data.localeCompare(a.data);

/**
 * As mais novas do subtema, primeiro as que o título já põe nele (peso 1) e depois as que só a
 * linha fina põe (peso 0,5, ADR 0012).
 */
function doSubtema(noticias: Noticia[], epico: string, subtema: string) {
  const delas = noticias.filter((n) => marca(n, epico)?.subtemas[subtema] !== undefined);
  const peso = (n: Noticia) => marca(n, epico)!.peso;
  const fortes = delas.filter((n) => peso(n) === 1).sort(maisNovas);
  const fracas = delas.filter((n) => peso(n) < 1).sort(maisNovas);
  return { total: delas.length, noticias: [...fortes, ...fracas].slice(0, POR_SUBTEMA) };
}

/** Só o que muda uma regra: homenagens e rotina (doar um terreno) ficam de fora. */
const leisDo = (epico: string): Lei[] =>
  radar.leis.filter((l) => l.natureza === 'regra' && marca(l, epico)).sort(maisNovas);

export interface FonteDosNumeros {
  fonte: string;
  numeros: { nome: string; url: string }[];
}

/** Cada fonte uma vez só, com os números que vêm dela, na ordem em que aparecem. */
function fontesDos(indicadores: Indicador[]): FonteDosNumeros[] {
  const porFonte = new Map<string, FonteDosNumeros>();
  for (const i of indicadores) {
    const f = porFonte.get(i.fonte) ?? { fonte: i.fonte, numeros: [] };
    f.numeros.push({ nome: i.nome, url: i.url });
    porFonte.set(i.fonte, f);
  }
  return [...porFonte.values()];
}

export interface Ficha {
  epico: Epico;
  /** O veredito e os números que abrem o épico. */
  abertura?: Abertura;
  subtemas: {
    id: string;
    nome: string;
    indicadores: Indicador[];
    total: number;
    noticias: Noticia[];
    casos: typeof casos;
    leis: LeiDoSubtema[];
  }[];
  /** Quantas notícias do épico há no radar, com ou sem subtema. */
  noticias: number;
  leis: Lei[];
  totalDeLeis: number;
  /** Os casos sem subtema; os outros ficam ao lado do problema deles. */
  casos: typeof casos;
  fontes: FonteDosNumeros[];
}

export function montarFicha(epico: Epico): Ficha {
  const p = painel.find((x) => x.epico === epico.id);
  const doEpico = radar.noticias.filter((n) => marca(n, epico.id));
  const abertura = aberturaDe(epico.id);
  const doRepertorio = casos.filter((c) => c.epico === epico.id);
  const subtemas = epico.subtemas.map((s) => ({
    id: s.id,
    nome: s.nome,
    indicadores: abertura?.outros.find((x) => x.id === s.id)?.indicadores ?? [],
    ...doSubtema(doEpico, epico.id, s.id),
    casos: doRepertorio.filter((c) => c.subtema === s.id),
    leis: leisDeBH(epico.id, LEIS_DO_SUBTEMA, s.id),
  }));
  const leis = leisDo(epico.id);
  const indicadores = p?.subtemas.flatMap((s) => s.indicadores) ?? [];
  return {
    epico,
    abertura,
    subtemas,
    noticias: doEpico.length,
    leis: leis.slice(0, LEIS),
    totalDeLeis: leis.length,
    casos: doRepertorio.filter((c) => !c.subtema),
    fontes: fontesDos(indicadores),
  };
}

export const fichas = epicos.map(montarFicha);
