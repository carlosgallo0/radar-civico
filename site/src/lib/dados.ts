import bruto from '../data/radar.json';

// O Radar é uma matriz: eixos são as colunas (e as cores); instâncias, as linhas.
export const eixos = [
  { id: 'politica', nome: 'Política' },
  { id: 'economia', nome: 'Economia, espaço e vida' },
  { id: 'cultura', nome: 'Cultura' },
] as const;
export type Eixo = (typeof eixos)[number]['id'];

export const instancias = [
  { id: 'bh', nome: 'BH+', em: 'em BH+' },
  { id: 'mg', nome: 'Minas', em: 'em Minas' },
  { id: 'br', nome: 'Brasil', em: 'no Brasil' },
  { id: 'mundo', nome: 'Mundo', em: 'no mundo' },
] as const;
export type Instancia = (typeof instancias)[number]['id'];

/** Na ordem em que aparecem. Os recolhidos só se mostram a quem pedir. */
export const temas = {
  economia: 'Economia',
  obras: 'Obras e moradia',
  transporte: 'Transporte',
  saude: 'Saúde',
  educacao: 'Educação',
  ambiente: 'Meio ambiente',
  seguranca: 'Segurança',
  camara: 'Na Câmara',
  noticias: 'Na imprensa',
  onu: 'ONU',
  ue: 'União Europeia',
  eua: 'Estados Unidos',
  china: 'China',
  mercosul: 'Mercosul',
  artes: 'Artes',
  patrimonio: 'Patrimônio',
  outros: 'Outros',
  ocorrencias: 'Crimes, acidentes e tempo',
  famosos: 'Famosos',
} as const;
export type Tema = keyof typeof temas;
// "Outros" também fica recolhido: esporte, loteria e curiosidades (ADR 0013).
export const recolhidos: Tema[] = ['ocorrencias', 'famosos', 'outros'];

export interface Noticia {
  titulo: string;
  linha_fina: string | null;
  url: string;
  fonte: string;
  data: string;
  lugar: Instancia;
  eixo: Eixo;
  tema: Tema;
  idioma: string;
  /** O nome da miniatura em /fotos/itens; vazio quando não há foto própria. */
  foto: string | null;
  credito: string | null;
  /** Os épicos, por palavras-chave (ADR 0012). Peso 1 pelo título; 0,5 só pela linha fina. */
  epicos?: MarcaDeEpico[];
  /** Os rios de BH que a notícia cita, pelo id em lib/rios.json (pipeline/rios.py). */
  rios?: string[];
  /** Os outros veículos que deram a mesma notícia, do primeiro ao último (pipeline/repetidas.py). */
  tambem?: { fonte: string; url: string }[];
}

export interface MarcaDeEpico {
  epico: string;
  peso: number;
  subtemas: Record<string, number>;
}

/** Os cinco épicos, na ordem de exibição, vindos de docs/taxonomia.yaml. */
export interface Epico {
  id: string;
  nome: string;
  pergunta: string;
  subtemas: { id: string; nome: string }[];
}

export interface Lei {
  rotulo: string;
  especie: 'lei' | 'decreto' | 'projeto';
  lugar: Instancia;
  /** Só para projetos, onde há mais de uma casa: "Câmara" ou "Senado". */
  casa: string | null;
  ementa: string;
  resumo: string | null;
  autores: { nome: string; partido: string | null; parlamentar: boolean }[];
  situacao: string | null;
  temas: string[];
  data: string;
  url: string;
  /** Muda uma regra, só homenageia ou vale para um caso (doar um terreno, por exemplo). */
  natureza: 'regra' | 'homenagem' | 'rotina';
  epicos?: MarcaDeEpico[];
  /** Em poucas palavras, o que o texto faz (docs/leis_titulos.yaml); sem ele, a ementa. */
  titulo?: string | null;
}

export const nomeDaCategoria = {
  musica: 'Shows e música',
  teatro: 'Teatro e dança',
  exposicoes: 'Exposições',
  cinema: 'Cinema',
  carnaval: 'Carnaval',
  festas: 'Festas e feiras',
  encontros: 'Oficinas e encontros',
} as const;
export type Categoria = keyof typeof nomeDaCategoria;
/** O tipo do evento na agenda: os ensaios vêm como festas, mas têm pílula própria. */
export const tipoDe = (e: Evento): Categoria => (e.secao === 'carnaval' ? 'carnaval' : e.categoria);
/** O nome é de uma casa, e não só um endereço? */
export const ehLugar = (nome: string | null): nome is string =>
  !!nome && !/^(Rua|Av|Avenida|Alameda|Redes)\b/.test(nome);

export const nomeDoPeriodo = { manha: 'Manhã', tarde: 'Tarde', noite: 'Noite' } as const;
export type Periodo = keyof typeof nomeDoPeriodo;
export const iconeDoPeriodo: Record<Periodo, string> = { manha: '☀️', tarde: '🌤️', noite: '🌙' };
/**
 * Manhã das 5h às 11h59, tarde das 12h às 17h59, noite das 18h às 4h59: a madrugada é a noite
 * do dia em que começou. "00:01" é o jeito de algumas agendas dizerem que não há hora.
 */
export function periodoDe(hora: string | null): Periodo | null {
  if (!hora || hora === '00:01') return null;
  const h = Number(hora.slice(0, 2));
  return h >= 5 && h < 12 ? 'manha' : h >= 12 && h < 18 ? 'tarde' : 'noite';
}

/** Na ordem em que aparecem; pipeline/cultura.py diz o grupo de cada lugar. */
export const nomeDoGrupo = {
  teatros: 'Teatros e concertos',
  centros: 'Centros culturais',
  museus: 'Museus e galerias',
  shows: 'Bares e casas de show',
  cinemas: 'Cinemas',
  rua: 'Parques e ruas',
  outros: 'Outros lugares',
} as const;
export type Grupo = keyof typeof nomeDoGrupo;

export interface Regiao {
  id: string;
  nome: string;
  /** Do Censo 2022. */
  moradores: number;
}

export interface Evento {
  titulo: string;
  descricao: string | null;
  categoria: Categoria;
  /** Vazio quando já começou e a agenda não diz em que dia. */
  inicio: string | null;
  /** Vazio quando o site da casa não diz até quando vai. */
  fim: string | null;
  hora: string | null;
  /** Dias da semana das temporadas, quando a agenda diz; domingo é 0. */
  dias: number[];
  casa: string | null;
  /** "Rua da Bahia, 1201 - Centro", quando a agenda diz; o mapa usa docs/casas.yaml. */
  endereco?: string | null;
  grupo: Grupo;
  /** Em que parte da agenda aparece. */
  secao: 'dia' | 'cartaz' | 'cinema' | 'programacao' | 'carnaval';
  gratis: boolean;
  /** Saiu da agenda oficial ou foi anunciado como cancelado. */
  atencao: boolean;
  url: string;
  /** O nome da miniatura em /fotos/itens; vazio quando não há foto própria. */
  foto: string | null;
  credito: string | null;
  /** Em que regiões acontece (os ids de `regioes`, ou "entorno"); vazio quando não se sabe. */
  regioes: string[];
  /** O bairro, quando o evento fica num lugar só. */
  bairro: string | null;
  /** A cidade, quando não é BH. */
  municipio: string | null;
  /** Do TMDB, nas sessões em que se achou o filme. */
  generos?: string[];
  paises?: string[];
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
  /** O nome da miniatura em /fotos/itens; vazio quando não há foto própria. */
  foto: string | null;
  credito: string | null;
  /** Do TMDB, quando achou o filme. */
  generos?: string[];
  paises?: string[];
  nota?: number | null;
  nota_imdb?: number | null;
}

/** O que a Prefeitura anuncia: obras e atos de governo. */
export interface Anuncio {
  /** `diario`: ato do Diário Oficial de BH (decreto, portaria, licitação, contrato…). */
  tipo: 'obra' | 'governo' | 'diario';
  titulo: string;
  url: string;
  data: string;
  /** Só nas obras, quando o título diz. */
  etapa: string | null;
  /** Os rios que o título cita, como em Noticia. */
  rios?: string[];
  /** Só no Diário Oficial. */
  categoria?: string;
  numero?: string;
  orgao?: string;
}

export interface Nobel {
  ano: number;
  categoria: string;
  premiados: string[];
  url: string;
}

interface Parte {
  nome: string;
  valor: number;
}
export type Barra = Parte & { divida?: boolean; partes: Parte[] };
interface ContasDeUmGoverno {
  orcamento: {
    ano: number;
    mes: string;
    /** Quanto do ano já passou, de 0 a 1. */
    corrido: number;
    linhas: { nome: string; previsto: number; realizado: number; antes: number | null }[];
    venda_de_bens: number;
  };
  /** `icms`: fatia dos impostos e taxas, de 0 a 1, antes da parte das cidades. Só em Minas. */
  origens: { fontes: Barra[]; icms: number | null } | null;
  areas: Barra[];
  /** Em % da receita de um ano, menos `valor`. */
  folha: {
    ano: number;
    mes: string;
    valor: number;
    percentual: number;
    maximo: number;
    prudencial: number;
    alerta: number;
    antes: { ano: number; percentual: number }[];
  };
  divida: {
    ano: number;
    mes: string;
    bruta: number;
    liquida: number;
    por_habitante: number;
    /** A líquida, em % da receita de um ano. */
    percentual: number;
    limite: number | null;
    partes: Parte[];
  };
}
/** Falta a instância que ainda não foi coletada. */
export type Contas = Partial<Record<'bh' | 'mg' | 'br', ContasDeUmGoverno>>;

interface EmendasDeUmLugar {
  ano: number;
  total: number;
  pago: number;
  impedido: number;
  quem: Barra[];
  destino: Barra[];
  areas: Barra[];
}
interface Gasto {
  ano: number;
  ate: string;
  dias: { dia: string; valor: number; partes: Parte[] }[];
  empresas: Barra[];
}
export type Emendas = Partial<Record<'bh' | 'mg' | 'br', EmendasDeUmLugar>>;

export interface DiaDePrevisao {
  dia: string;
  maxima: number;
  minima: number;
  resumo: string;
  tempo: 'sol' | 'parcial' | 'nublado' | 'chuva' | 'trovoada';
}

/** Uma série de crimes em BH, resumida por pipeline/painel.py. */
export interface SerieDeCrimes {
  /** O último ano inteiro. */
  ano: number;
  total: number;
  por_100_mil: number;
  /** O pior ano da série. */
  pico: { ano: number; total: number };
  /** Todos os anos inteiros. Os resumos feitos até 30/12/2026 não têm. */
  anos?: PorAno;
  /** O ano corrente até o último mês publicado, e o mesmo período do ano anterior. */
  parcial: { ano: number; ate_mes: number; total: number; antes: number } | null;
  /** O dia em que a fonte atualizou o conjunto: "2026-12-18". */
  atualizado: string | null;
  url: string;
}
/** O valor de cada ano, em ordem. */
export type PorAno = { ano: number; valor: number }[];
/** Uma série anual da Prefeitura; `preliminar` vale para o último ano. */
export interface SerieDaCidade {
  anos: PorAno;
  preliminar: boolean;
}
/** O nível do sistema e o de cada reservatório num dia, em %. */
export interface NivelDosReservatorios {
  dia: string;
  sistema: number;
  reservatorios: Record<string, number>;
}
/** As reclamações à Ouvidoria da Prefeitura, contadas em connectors/ouvidoria_bh.py. */
export interface Reclamacoes {
  /** O placar vai de um mês ao outro, 12 no total: "2025-12" a "2026-11". */
  de: string;
  ate: string;
  total: number;
  /** Quantas não dizem a regional. */
  sem_regional: number;
  /** Os meses das séries, que começam antes do placar. */
  meses: string[];
  /** Do tema com mais reclamações ao com menos. */
  temas: Record<string, { total: number; meses: number[]; servicos: { nome: string; total: number }[] }>;
  /** `null` é contagem pequena demais para publicar. */
  regionais: Record<string, { total: number; temas: Record<string, number | null> }>;
  url: string;
}
/** Os números do painel dos épicos que têm conector próprio. */
export interface NumerosDoPainel {
  assassinatos?: SerieDeCrimes;
  roubos?: SerieDeCrimes;
  /** O Sistema Paraopeba, no último dia medido e um ano antes. */
  reservatorios?: NivelDosReservatorios & { ha_um_ano?: NivelDosReservatorios | null; url: string };
  /** As séries da cidade que a Prefeitura publica; os nomes estão em connectors/indicadores_bh.py. */
  cidade?: {
    series: Record<string, SerieDaCidade | undefined>;
    /** O último ano, por regional, dos indicadores que saem assim. */
    regionais?: Record<string, { ano: number; valores: Record<string, number> } | undefined>;
    url: string;
  };
  reclamacoes?: Reclamacoes;
  /** Pessoas em situação de rua no cadastro: o mês mais novo ("2026-08") e o mesmo mês de cada ano. */
  rua?: { mes: string; anos: PorAno; regionais: Record<string, number>; url: string };
  /** Dias que chegaram a 32 °C na Pampulha, por ano; `ate` é o último dia medido. */
  calor?: {
    anos: { ano: number; total: number; ate: string; dias_medidos: number }[];
    parcial: { ano: number; ate: string; total: number; antes: number } | null;
    /** Ano → estação → { "MM-DD": máxima do dia }, para o calendário. */
    dias?: Record<string, Record<string, Record<string, number>>>;
    url: string;
  };
}

export interface Numero {
  indicador:
    | 'selic'
    | 'dolar'
    | 'inflacao'
    | 'aluguel'
    | 'desemprego'
    | 'renda'
    | 'renda_homens'
    | 'renda_mulheres';
  lugar: 'bh' | 'mg' | 'br';
  valor: number;
  /** O mesmo número no Brasil, para comparar. */
  brasil: number | null;
  /** Um dia, como "2026-12-04", ou o período, como "3º trimestre 2026". */
  referencia: string;
  url: string;
  /** O mesmo número um período antes: um mês; no desemprego, um ano. */
  antes?: { valor: number; referencia: string } | null;
}

/** Um assunto em alta, contado por pipeline/em_alta.py. */
export interface Assunto {
  termo: string;
  /** Em quantas notícias aparece, no título ou na linha fina. */
  n: number;
  /** Em quantas delas aparece no título. */
  titulo: number;
  /** O mesmo na janela anterior; vazio quando ainda não há notícias guardadas dela. */
  antes: number | null;
  /** Quantas em cada eixo, na ordem de `eixos`. */
  eixos: number[];
  /** Quantas em cada pedaço da janela, do mais antigo ao mais recente. */
  calor: number[];
  /** Em que notícias foi contado, de qualquer data: a posição delas em `radar.noticias`. */
  noticias: number[];
}
type Janela = '24h' | '7d' | '60d';
/** Na janela de 7 dias, os assuntos contados só nas notícias de cada faixa. */
export type AssuntoDaFaixa = Pick<Assunto, 'termo' | 'noticias'> & {
  /** As do New York Times, achadas pelas etiquetas dele e fora da contagem (pipeline/etiquetas.py). */
  do_times?: number[];
};
export type EmAlta = Record<
  Janela,
  Record<
    Instancia,
    {
      total: number;
      termos: Assunto[];
      /** Os assuntos de cada épico, contados só nas notícias dele: o Em alta segue o chapéu. */
      epicos?: Record<string, Assunto[]>;
      eixos?: Record<Eixo, AssuntoDaFaixa[]>;
    }
  >
>;

/** Um caso do repertório "Cidades que resolvem" (docs/casos.yaml). */
export interface Caso {
  id: string;
  cidade: string;
  pais: string;
  quando: string;
  titulo: string;
  problema: string;
  solucao: string;
  epico: string;
  subtema?: string;
  fonte: string;
  url: string;
  /** O que mudou, com número medido, e de onde vem. Sem isso, o caso é só uma ideia. */
  resultado?: string;
  resultado_url?: string;
  /** O que BH já tem de parecido. */
  bh?: string;
  bh_url?: string;
}

/** Um projeto, requerimento ou lei da Câmara de BH, como as pautas o descrevem. */
export interface TextoDaCamara {
  rotulo: string;
  /** "PL", "PELO", "Requerimento", "LEI"… */
  selo: string;
  projeto: boolean;
  texto: string;
  solicitacao: string | null;
  turno: string | null;
  autores: string[];
  relator: string | null;
  resultado: string | null;
  /** Só nos textos de um vereador: quando e onde apareceu por último. */
  data?: string;
  onde?: string | null;
  url?: string;
  lei?: boolean;
}

export interface ReuniaoDaComissao {
  id: string;
  titulo: string;
  dia: string;
  finalidade: string | null;
  cancelada: boolean;
}

export interface Comissao {
  id: string;
  nome: string;
  /** "Permanente", "CPI", "Estudo"… */
  tipo: string;
  permanente: boolean;
  url: string;
  assuntos: string[];
  reuniao_fixa: { dia: string; hora: string | null; local: string | null } | null;
  prazo: string | null;
  membros: { id: string; nome: string; cargo: string | null; suplente: boolean }[];
  proximas: ReuniaoDaComissao[];
  ultimas: ReuniaoDaComissao[];
  no_mes: { reunioes: number; visitas: number; audiencias: number };
  pauta: {
    dia: string;
    titulo: string;
    url: string;
    documento: 'resultado' | 'pauta';
    situacao: string | null;
    audiencia: string | null;
    itens: TextoDaCamara[];
  } | null;
}

export interface Camara {
  comissoes: Comissao[];
  outras_comissoes: { nome: string; tipo: string; url: string }[];
  /** A pauta mais antiga que entrou na conta dos vereadores. */
  pautas_desde: string | null;
  resumo: {
    permanentes: number;
    temporarias: number;
    cpis: number;
    reunioes_no_mes: number;
    audiencias_no_mes: number;
    visitas_no_mes: number;
    proxima: (ReuniaoDaComissao & { comissao: string; comissao_id: string }) | null;
    partidos: { sigla: string; n: number }[];
  };
}

export interface Vereador {
  id: string;
  nome: string;
  url: string;
  partido: string | null;
  bloco: string | null;
  liderancas: string[];
  /** O nome da miniatura em /fotos/itens; vazio quando a montagem não baixou. */
  foto: string | null;
  credito: string;
  comissoes: { id: string; nome: string; tipo: string; cargo: string | null; suplente: boolean }[];
  conta: { projetos: number; requerimentos: number; leis: number; relatorias: number };
  recentes: TextoDaCamara[];
  /** Da composição (pipeline/composicao.py): vazio quando o vereador não tem par no TSE. */
  condicao: 'titular' | 'suplente' | null;
  partido_eleicao: string | null;
  mudou_de_partido: boolean;
  votos_2024: number | null;
  genero: string | null;
  desde: string | null;
  /** posse, tse, casa, radar ("já estava em") ou manual. */
  desde_origem: OrigemDaData | null;
}

export type OrigemDaData = 'posse' | 'tse' | 'casa' | 'radar' | 'manual';

export interface Partido {
  sigla: string;
  nome: string;
  numero: number | null;
  cor: string;
  cor_texto: string;
}

/** Quem ocupa a casa hoje e quem passou por ela (pipeline/composicao.py). */
export interface Composicao {
  cadeiras: number;
  maioria: number;
  dois_tercos: number;
  em_exercicio: Record<string, Pick<Vereador, 'condicao' | 'partido_eleicao' | 'mudou_de_partido' | 'votos_2024' | 'genero' | 'desde' | 'desde_origem'>>;
  saidas: {
    id: string;
    nome: string;
    partido: string | null;
    condicao: 'titular' | 'suplente';
    partido_eleicao: string | null;
    votos_2024: number | null;
    ate: string;
    ate_origem: OrigemDaData;
  }[];
}

/** Um vereador, deputado estadual, deputado federal ou senador (pipeline/parlamentos.py; ADR 0022).
 * Os de BH vêm de lib/cmbh.ts, que monta a Câmara de BH no mesmo formato; os campos opcionais são
 * os que só a Câmara de BH tem (a eleição de 2024 e as pautas lidas). */
export interface Parlamentar {
  /** "camara-204549", "cmbh-arruda": único entre as casas. */
  id: string;
  nome: string;
  url: string;
  partido: string | null;
  uf: string | null;
  genero: 'feminino' | 'masculino' | null;
  /** O nome da miniatura em /fotos/itens; vazio quando a montagem não baixou. */
  foto: string | null;
  credito: string;
  condicao: 'titular' | 'suplente' | null;
  desde: string | null;
  /** De onde vem o "desde": posse, tse, casa, radar ("já estava em") ou manual. */
  desde_origem?: OrigemDaData | null;
  bloco: string | null;
  liderancas: string[];
  comissoes: { id: string; nome: string; tipo: string; cargo: string | null; suplente: boolean }[];
  /** Os projetos que assina, entre os que o Radar leu da casa: uma amostra. Em BH, também os
   * requerimentos, as leis e as relatorias das pautas lidas. */
  conta: { projetos: number; requerimentos?: number; leis?: number; relatorias?: number };
  /** Só em BH: a eleição de 2024 (TSE). */
  votos_2024?: number | null;
  partido_eleicao?: string | null;
  mudou_de_partido?: boolean;
  /** Só em BH: o que assinou por último, nas pautas lidas. */
  recentes?: TextoDaCamara[];
}

export interface MembroDaComissao {
  /** O id na casa, sem o prefixo: o parlamentar é `${casa.id}-${id}`. */
  id: string | null;
  nome: string;
  partido: string | null;
  cargo: string | null;
  suplente: boolean;
  presidente: boolean;
}

export interface ComissaoDaCasa {
  id: string;
  sigla: string | null;
  nome: string;
  curto: string;
  /** permanente, extraordinaria, cpi ou, em BH, estudo. */
  tipo: string;
  url: string;
  membros: MembroDaComissao[];
  // O resto só a Câmara de BH tem, das pautas que o Radar lê (pipeline/camara.py).
  /** Ainda mais curto, para a miniatura da gaveta fechada. */
  mini?: string;
  /** Os épicos da comissão, até dois, o principal primeiro. */
  epicos?: string[];
  assuntos?: string[];
  reuniao_fixa?: { dia: string; hora: string | null; local: string | null } | null;
  prazo?: string | null;
  proximas?: ReuniaoDaComissao[];
  ultimas?: ReuniaoDaComissao[];
  pauta?: Comissao['pauta'];
}

/** Câmara de BH, Assembleia, Câmara dos Deputados ou Senado. */
export interface Parlamento {
  id: 'cmbh' | 'almg' | 'camara' | 'senado';
  nome: string;
  lugar: 'bh' | 'mg' | 'br';
  /** O nome de quem senta lá, no singular e no plural. */
  membro: [string, string];
  cadeiras: number;
  maioria: number;
  /** O quórum de uma emenda à Constituição (no Congresso e na Assembleia). */
  tres_quintos?: number;
  /** O quórum de uma emenda à Lei Orgânica (em BH). */
  dois_tercos?: number;
  lido_em: string;
  url: string;
  em_exercicio: number;
  membros: Parlamentar[];
  comissoes: ComissaoDaCasa[];
  // Só em BH.
  /** Comissões especiais sem membros publicados: só o nome e o link. */
  outras_comissoes?: { nome: string; tipo: string; url: string }[];
  /** A pauta mais antiga que entrou na conta dos projetos. */
  pautas_desde?: string | null;
  proxima?: Camara['resumo']['proxima'];
  /** Quem saiu desde a eleição. */
  saidas?: Composicao['saidas'];
}

interface Radar {
  /** Câmara de BH: comissões e vereadores (pipeline/camara.py). */
  camara?: Camara;
  vereadores?: Vereador[];
  /** As cores dos partidos (docs/partidos.yaml). */
  partidos?: { lista: Partido[]; sem_partido: { cor: string; cor_texto: string } };
  composicao?: { cmbh?: Composicao };
  /** Assembleia, Câmara dos Deputados e Senado. */
  parlamentos?: Partial<Record<Exclude<Parlamento['id'], 'cmbh'>, Parlamento>>;
  em_alta?: EmAlta;
  numeros?: Numero[];
  painel?: NumerosDoPainel;
  previsao?: DiaDePrevisao[];
  atualizado_em: string;
  fontes: { id: string; nome: string; url: string | null; espectro: string | null }[];
  noticias: Noticia[];
  epicos?: Epico[];
  casos?: Caso[];
  leis: Lei[];
  eventos: Evento[];
  /** As 9 regionais e o Hipercentro, para filtrar e comparar os rolês. */
  regioes?: Regiao[];
  filmes: Filme[];
  executivo: Anuncio[];
  nobel: Nobel[];
  contas: Contas;
  emendas: Emendas;
  /** Emendas de deputados estaduais: BH e Minas. */
  emendas_mg?: Emendas;
  /** Só de BH. */
  gasto: Gasto | null;
}

export const radar = bruto as unknown as Radar;
export const epicos: Epico[] = radar.epicos ?? [];
export const casos: Caso[] = radar.casos ?? [];
const nomesDosEpicos = new Map(epicos.map((e) => [e.id, e.nome]));
export const nomeDoEpico = (id: string) => nomesDosEpicos.get(id) ?? id;
/** "uma|outra", para o filtro ler no HTML. */
type ComEpicos = { epicos?: MarcaDeEpico[] };
export const idsDosEpicos = (n: ComEpicos) => (n.epicos ?? []).map((e) => e.epico).join('|');
/**
 * Na faixa filtrada por épico, onde a notícia cai quando não se escolhe nada: "epico" aparece em
 * "Tudo"; "outros", "ocorrencias" e "famosos" ficam recolhidos (docs/epicos/filtros.md).
 */
export const grupoDa = (n: Noticia) =>
  n.tema === 'ocorrencias' || n.tema === 'famosos' ? n.tema : n.epicos?.length ? 'epico' : 'outros';
/** Os grupos recolhidos, na ordem dos botões. */
export const gruposRecolhidos = ['outros', 'ocorrencias', 'famosos'] as const;
export const idsDosSubtemas = (n: ComEpicos) =>
  (n.epicos ?? []).flatMap((e) => Object.keys(e.subtemas)).join('|');

/** A posição de cada notícia em `radar.noticias`: é por ela que um assunto em alta as acha. */
const posicoes = new Map(radar.noticias.map((n, i) => [n, i]));
export const posicaoDa = (n: Noticia) => posicoes.get(n)!;

/** A página já nasce com a última semana; o resto vem de noticias.json, se alguém pedir. */
const semanaPassada = Date.parse(radar.atualizado_em) - 7 * 86_400_000;
export const daSemana = radar.noticias.filter((n) => Date.parse(n.data) >= semanaPassada);
export const antigas = radar.noticias.filter((n) => Date.parse(n.data) < semanaPassada);

/** Órgãos públicos que publicam notícias; o resto é jornal. */
const publicas = new Set(['cmbh_noticias', 'almg_noticias', 'camara_noticias', 'senado_noticias', 'fjp', 'ibge_noticias', 'pbh_cultura', 'pbh_temas', 'agencia_minas', 'agencia_brasil', 'onu_news', 'comissao_europeia', 'casa_branca', 'unesco_patrimonio']);
const comNoticia = new Set(radar.noticias.flatMap((n) => fontesDa(n).split(' ')));
const queNoticiam = radar.fontes.filter((f) => comNoticia.has(f.id));
export const gruposDeFontes = [
  { nome: 'Páginas públicas', todas: 'Todas as páginas públicas', fontes: queNoticiam.filter((f) => publicas.has(f.id)) },
  { nome: 'Jornais', todas: 'Todos os jornais', fontes: queNoticiam.filter((f) => !publicas.has(f.id)) },
].filter((g) => g.fontes.length > 0);

/** Todos os veículos que deram a notícia, separados por espaço: o filtro de fonte acha qualquer um. */
export function fontesDa(n: Noticia) {
  return [n.fonte, ...(n.tambem ?? []).map((t) => t.fonte)].join(' ');
}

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
/** O dia em que os dados foram lidos, como "2026-12-11". */
export const hoje = new Date(radar.atualizado_em).toLocaleDateString('sv-SE', FUSO);
/** Data sem hora, como "2026-12-04": meio-dia evita cair na véspera. */
export const dia = (iso: string) => soDia.format(new Date(`${iso}T12:00:00-03:00`));
/** Com o ano, quando não é o atual: "25/11" ou "25/11/2023". */
export const diaEAno = (iso: string) =>
  radar.atualizado_em.startsWith(iso.slice(0, 4)) ? dia(iso) : `${dia(iso)}/${iso.slice(0, 4)}`;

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
const diasCurtos = ['dom', 'seg', 'ter', 'qua', 'qui', 'sex', 'sáb'];
/** [0, 1, 4, 5, 6] → "qui a seg"; [5, 6] → "sex e sáb" */
export function diasPorExtenso(dias: number[]): string {
  if (dias.length === 7) return 'todo dia';
  const comeco = dias.filter((d) => !dias.includes((d + 6) % 7));
  if (comeco.length === 1 && dias.length > 2) {
    return `${diasCurtos[comeco[0]]} a ${diasCurtos[(comeco[0] + dias.length - 1) % 7]}`;
  }
  const nomes = dias.map((d) => diasCurtos[d]);
  return [nomes.slice(0, -1).join(', '), ...nomes.slice(-1)].filter(Boolean).join(' e ');
}
/** "20:00" → "20h"; "20:30" → "20h30" */
export const horaCurta = (hora: string) => hora.replace(/^0/, '').replace(':', 'h').replace(/h00$/, 'h');

const UNIDADES: [number, string][] = [
  [1e12, ' tri'],
  [1e9, ' bi'],
  [1e6, ' mi'],
];
/** 17957420981 → "R$ 18,0 bi"; 1557.17 → "R$ 1.557" */
export const dinheiro = (valor: number) => {
  const [divisor, sufixo] = UNIDADES.find(([u]) => Math.abs(valor) >= u) ?? [1, ''];
  const n = valor / divisor;
  const casas = sufixo && Math.abs(n) < 100 ? 1 : 0;
  return `R$ ${n.toLocaleString('pt-BR', { minimumFractionDigits: casas, maximumFractionDigits: casas })}${sufixo}`;
};
export const porcento = (valor: number, casas = 0) =>
  `${valor.toLocaleString('pt-BR', { maximumFractionDigits: casas })}%`;

export const plural = (n: number, um: string, varios: string) =>
  `${n.toLocaleString('pt-BR')} ${n === 1 ? um : varios}`;

/** Os gêneros do filme: os do TMDB ou, sem eles, os do cinema ("Ficção-científica, Aventura"). */
export function generosDoFilme(f: { generos?: string[]; genero?: string | null }): string[] {
  if (f.generos?.length) return f.generos;
  return (f.genero ?? '')
    .split(/\s*[,/|]\s*/)
    .map((g) => g.trim().replace(/-/g, ' '))
    .filter(Boolean)
    .map((g) => g[0].toUpperCase() + g.slice(1).toLowerCase());
}

/** Filme brasileiro, inclusive em coprodução, pelos países do TMDB. */
export const ehBrasileiro = (f: { paises?: string[] }) => (f.paises ?? []).includes('BR');
