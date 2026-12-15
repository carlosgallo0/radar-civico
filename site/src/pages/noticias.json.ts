import {
  antigas, fontesDa, grupoDa, idsDosEpicos, idsDosSubtemas, nomeDaFonte, posicaoDa, quando,
} from '../lib/dados';
import { imagemDaNoticia } from '../lib/fotos';

/** Notícias com mais de uma semana, já no formato que a página mostra. */
export const GET = () =>
  new Response(
    JSON.stringify(
      antigas.map((n) => ({
        n: posicaoDa(n),
        titulo: n.titulo,
        linha_fina: n.linha_fina ?? '',
        url: n.url,
        fonte: fontesDa(n),
        data: n.data,
        lugar: n.lugar,
        eixo: n.eixo,
        tema: n.tema,
        idioma: n.idioma,
        epicos: idsDosEpicos(n),
        subtemas: idsDosSubtemas(n),
        grupo: grupoDa(n),
        nome: nomeDaFonte(n.fonte),
        tambem: (n.tambem ?? []).map((t) => ({ nome: nomeDaFonte(t.fonte), url: t.url })),
        quando: quando(n.data),
        imagem: imagemDaNoticia(n),
      })),
    ),
  );
