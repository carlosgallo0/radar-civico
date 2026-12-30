// Os rios de BH citados nas notícias recentes, para acender no mapa. Quem reconhece o nome é o
// pipeline/rios.py; os desenhos, em lib/rios.json, saem de pipeline/bacias.py.
import desenhos from './rios.json';
import { nomeDaFonte, radar } from './dados';

export const DIAS = 30;
/** Quantas notícias cada rio lista; as outras ficam só na conta. */
const POR_RIO = 3;

interface Citacao {
  titulo: string;
  url: string;
  fonte: string;
  data: string;
  rios: string[];
}

const desde = Date.parse(radar.atualizado_em) - DIAS * 86_400_000;
const citacoes: Citacao[] = [
  ...radar.noticias.map((n) => ({ ...n, fonte: nomeDaFonte(n.fonte), rios: n.rios ?? [] })),
  ...radar.executivo.map((n) => ({ ...n, fonte: 'Prefeitura de BH', rios: n.rios ?? [] })),
]
  .filter((n) => n.rios.length > 0 && Date.parse(n.data) >= desde)
  .sort((a, b) => b.data.localeCompare(a.data));

/** Do mais citado ao menos citado. */
export const riosNasNoticias = desenhos.rios
  .map((rio) => {
    const todas = citacoes.filter((n) => n.rios.includes(rio.id));
    return { ...rio, lagoa: 'lagoa' in rio, quantas: todas.length, noticias: todas.slice(0, POR_RIO) };
  })
  .filter((rio) => rio.quantas > 0)
  .sort((a, b) => b.quantas - a.quantas);
