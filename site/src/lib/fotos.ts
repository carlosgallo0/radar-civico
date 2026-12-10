import bruto from './fotos.json';

/** Foto de ilustração, livre, para a notícia principal. Os créditos ficam no rodapé. */
export interface Foto {
  id: string;
  legenda: string;
  /** Vazio: serve a qualquer eixo. */
  eixo: string;
  lugares: string[];
  /** Vazio: serve a qualquer tema. */
  temas: string[];
  /** Se o título fala disso, a foto ganha das outras do mesmo eixo. */
  palavras?: string;
  autor: string;
  licenca: string;
  licencaUrl: string;
  pagina: string;
}

export const fotos: Foto[] = bruto;
export const enderecoDaFoto = ({ id }: Foto) => `/fotos/${id}.webp`;

interface Pedido {
  eixo: string;
  lugar: string;
  tema: string;
  titulo: string;
  url: string;
}

// Crime, acidente e fofoca não combinam com foto de ilustração.
const SEM_FOTO = ['ocorrencias', 'famosos'];

/** A mesma notícia recebe sempre a mesma foto. */
export function escolherFoto({ eixo, lugar, tema, titulo, url }: Pedido): Foto | null {
  if (SEM_FOTO.includes(tema)) return null;
  const doEixo = fotos.filter((f) => !f.eixo || f.eixo === eixo);
  const doLugar = doEixo.filter((f) => f.lugares.includes(lugar));
  const opcoes = [
    doEixo.filter((f) => f.palavras && new RegExp(`(^|[^\\p{L}])(${f.palavras})`, 'iu').test(titulo)),
    doLugar.filter((f) => f.temas.includes(tema)),
    doLugar.filter((f) => f.temas.length === 0),
  ].find((grupo) => grupo.length > 0);
  if (!opcoes) return null;
  let soma = 0;
  for (const letra of url) soma = (soma * 31 + letra.charCodeAt(0)) >>> 0;
  return opcoes[soma % opcoes.length];
}
