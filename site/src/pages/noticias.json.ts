import {
  antigas, grupoDa, idsDosEpicos, idsDosSubtemas, nomeDaFonte, posicaoDa, quando,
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
        fonte: n.fonte,
        data: n.data,
        lugar: n.lugar,
        eixo: n.eixo,
        tema: n.tema,
        idioma: n.idioma,
        epicos: idsDosEpicos(n),
        subtemas: idsDosSubtemas(n),
        grupo: grupoDa(n),
        nome: nomeDaFonte(n.fonte),
        quando: quando(n.data),
        imagem: imagemDaNoticia(n),
      })),
    ),
  );
