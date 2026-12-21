import type { Evento, Filme, Lei, Noticia } from './dados';
import bruto from './fotos.json';

/** Foto geral, livre, para o que não tem foto própria. Os créditos completos ficam no rodapé. */
export interface Foto {
  id: string;
  legenda: string;
  /** Vazio: serve a qualquer eixo. */
  eixo: string;
  /** Vazio: serve a qualquer instância. */
  lugares: string[];
  /**
   * Vazio: serve a qualquer tema, se faltar uma mais certeira. Um tema que o Radar não dá
   * (como "residuos", das fotos de limpeza urbana) faz a foto aparecer só pelas palavras.
   */
  temas: string[];
  /** Temas a que serve além de servir a todos. */
  tambem?: string[];
  /** Se o título fala disso, a foto ganha das outras. */
  palavras?: string;
  autor: string;
  licenca: string;
  licencaUrl: string;
  pagina: string;
}

export const fotos: Foto[] = bruto;

/** O que a página precisa saber para mostrar uma foto. */
export interface Imagem {
  mini: string;
  grande: string;
  credito: string;
  /** De 0 a 1: que pedaço da foto aparece na fatia. */
  corte: number;
}

interface Pedido {
  eixo?: string;
  lugar: string;
  tema: string;
  /** Onde procurar as palavras de cada foto. */
  texto: string;
  url: string;
}

interface Propria {
  foto: string | null;
  credito: string | null;
}

// Crime, acidente e fofoca não combinam com foto de ilustração.
const SEM_FOTO = ['ocorrencias', 'famosos'];
const POUCAS = 3;

function embaralhar(texto: string): number {
  let soma = 0;
  for (const letra of texto) soma = (soma * 31 + letra.charCodeAt(0)) >>> 0;
  return soma;
}

const usos = new Map<string, number>();

/** Entre as fotos que combinam, a menos usada até agora na página. */
function escolherGeral({ eixo, lugar, tema, texto, url }: Pedido): Imagem | null {
  if (SEM_FOTO.includes(tema)) return null;
  const doEixo = fotos.filter((f) => !f.eixo || !eixo || f.eixo === eixo);
  const doLugar = doEixo.filter((f) => f.lugares.length === 0 || f.lugares.includes(lugar));
  const citadas = doEixo.filter(
    (f) => f.palavras && new RegExp(`(^|[^\\p{L}])(${f.palavras})`, 'iu').test(texto),
  );
  const doTema = doLugar.filter((f) => f.temas.includes(tema) || f.tambem?.includes(tema));
  const deTodos = doLugar.filter((f) => f.temas.length === 0);
  let opcoes = citadas.length > 0 ? citadas : doTema;
  if (opcoes.length < POUCAS && citadas.length === 0) opcoes = [...opcoes, ...deTodos];
  if (opcoes.length === 0) return null;

  const sorte = embaralhar(url);
  const menosUsada = Math.min(...opcoes.map((f) => usos.get(f.id) ?? 0));
  const livres = opcoes.filter((f) => (usos.get(f.id) ?? 0) === menosUsada);
  const foto = livres[sorte % livres.length];
  usos.set(foto.id, menosUsada + 1);
  return {
    mini: `/fotos/mini/${foto.id}.webp`,
    grande: `/fotos/${foto.id}.webp`,
    credito: `Ilustração: ${foto.legenda}. Foto de ${foto.autor}`,
    corte: (sorte % 7) / 6,
  };
}

/** A foto do próprio item, se a montagem do site conseguiu baixar. */
function propria({ foto, credito }: Propria, padrao: string): Imagem | null {
  if (!foto || !/^[0-9a-f]{16}$/.test(foto)) return null;
  const endereco = `/fotos/itens/${foto}.webp`;
  const deQuem = credito && (credito.startsWith('Cartaz') ? credito : `Foto: ${credito}`);
  return { mini: endereco, grande: endereco, credito: deQuem || padrao, corte: 0.5 };
}

export const imagemDaNoticia = (n: Noticia) =>
  propria(n, 'Foto: divulgação') ??
  escolherGeral({ eixo: n.eixo, lugar: n.lugar, tema: n.tema, texto: n.titulo, url: n.url });

export const imagemDoEvento = (e: Evento) =>
  propria(e, e.casa ? `Divulgação: ${e.casa}` : 'Divulgação') ??
  escolherGeral({
    eixo: 'cultura',
    lugar: 'bh',
    tema: e.categoria,
    texto: `${e.titulo} ${e.casa ?? ''}`,
    url: e.url + e.titulo,
  });

export const imagemDoFilme = (f: Filme) =>
  propria(f, 'Cartaz: divulgação') ??
  escolherGeral({ eixo: 'cultura', lugar: 'bh', tema: 'cinema', texto: f.titulo, url: f.url });

// Os temas das casas legislativas, nos nomes que o Radar usa.
const temaDaLei: [RegExp, string][] = [
  [/saúde/i, 'saude'],
  [/educação/i, 'educacao'],
  [/segurança pública|defesa e segurança/i, 'seguranca'],
  [/transporte|trânsito/i, 'transporte'],
  [/ambiente|água/i, 'ambiente'],
  [/agro/i, 'agro'],
  [/cultura/i, 'cultura'],
  [/trabalho/i, 'trabalho'],
  [/finanças|indústria|comércio|consumidor|^economia$/i, 'economia'],
  [/municípios|desenvolvimento (?:regional|urbano)/i, 'cidades'],
];

export function imagemDaLei(l: Lei): Imagem | null {
  // O primeiro da lista que o texto tiver: "Administração Pública" está em quase todos e não ajuda.
  const tema = temaDaLei.find(([padrao]) => l.temas.some((t) => padrao.test(t)))?.[1] ?? 'leis';
  // A cor da faixa é a da política, mas a foto pode vir de qualquer eixo.
  return escolherGeral({ lugar: l.lugar, tema, texto: '', url: l.url });
}
