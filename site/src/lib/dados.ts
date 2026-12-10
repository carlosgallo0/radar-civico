import bruto from '../data/radar.json';

export interface Noticia {
  titulo: string;
  linha_fina: string | null;
  url: string;
  fonte: string;
  data: string;
  lugar: 'bh' | 'mg' | 'br';
}

export interface Lei {
  rotulo: string;
  especie: 'lei' | 'decreto' | 'projeto';
  ementa: string;
  resumo: string | null;
  autores: { nome: string; partido: string | null }[];
  situacao: string | null;
  temas: string[];
  data: string;
  url: string;
  simbolico: boolean;
}

interface Radar {
  atualizado_em: string;
  fontes: { id: string; nome: string; url: string | null; espectro: string | null }[];
  noticias: Noticia[];
  leis: Lei[];
}

export const radar = bruto as unknown as Radar;

const nomes = new Map(radar.fontes.map((f) => [f.id, f.nome]));
export const nomeDaFonte = (id: string) => nomes.get(id) ?? id;

const FUSO = { timeZone: 'America/Sao_Paulo' } as const;
const comHora = new Intl.DateTimeFormat('pt-BR', {
  ...FUSO,
  day: '2-digit',
  month: '2-digit',
  hour: '2-digit',
  minute: '2-digit',
});
const soDia = new Intl.DateTimeFormat('pt-BR', { ...FUSO, day: '2-digit', month: '2-digit' });

/** "10/12, 11:58" */
export const quando = (iso: string) => comHora.format(new Date(iso));
/** Data sem hora, como "2026-12-04": meio-dia evita cair na véspera. */
export const dia = (iso: string) => soDia.format(new Date(`${iso}T12:00:00-03:00`));

export const plural = (n: number, um: string, varios: string) =>
  `${n.toLocaleString('pt-BR')} ${n === 1 ? um : varios}`;
