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

export const nomeDaCategoria = {
  musica: 'Shows e música',
  teatro: 'Teatro e dança',
  exposicoes: 'Exposições',
  cinema: 'Cinema',
  festas: 'Festas e feiras',
  encontros: 'Oficinas e encontros',
} as const;
export type Categoria = keyof typeof nomeDaCategoria;

export interface Evento {
  titulo: string;
  descricao: string | null;
  categoria: Categoria;
  /** Vazio quando já começou e a agenda não diz em que dia. */
  inicio: string | null;
  /** Vazio quando o site da casa não diz até quando vai. */
  fim: string | null;
  hora: string | null;
  casa: string | null;
  gratis: boolean;
  /** Saiu da agenda oficial ou foi anunciado como cancelado. */
  atencao: boolean;
  url: string;
}

export interface Filme {
  titulo: string;
  genero: string | null;
  classificacao: string | null;
  /** Cinemas independentes em que passa; vazio quando só está nas redes. */
  casas: string[];
  /** Só para os que ainda vão estrear. */
  estreia: string | null;
  url: string;
}

interface Radar {
  atualizado_em: string;
  fontes: { id: string; nome: string; url: string | null; espectro: string | null }[];
  noticias: Noticia[];
  leis: Lei[];
  eventos: Evento[];
  filmes: Filme[];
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

const pedaco = (iso: string, opcoes: Intl.DateTimeFormatOptions) =>
  new Intl.DateTimeFormat('pt-BR', { ...FUSO, ...opcoes })
    .format(new Date(`${iso}T12:00:00-03:00`))
    .replace('.', '');
/** Para a folhinha: { semana: "sex", numero: "11", mes: "dez" } */
export const cartela = (iso: string) => ({
  semana: pedaco(iso, { weekday: 'short' }),
  numero: pedaco(iso, { day: 'numeric' }),
  mes: pedaco(iso, { month: 'short' }),
});
/** "20:00" → "20h"; "20:30" → "20h30" */
export const horaCurta = (hora: string) => hora.replace(/^0/, '').replace(':', 'h').replace(/h00$/, 'h');

export const plural = (n: number, um: string, varios: string) =>
  `${n.toLocaleString('pt-BR')} ${n === 1 ? um : varios}`;
