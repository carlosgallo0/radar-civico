import { antigas, idsDosEpicos, idsDosSubtemas, nomeDaFonte, quando } from '../lib/dados';
import { imagemDaNoticia } from '../lib/fotos';

/** Notícias com mais de uma semana, já no formato que a página mostra. */
export const GET = () =>
  new Response(
    JSON.stringify(
      antigas.map((n) => ({
        titulo: n.titulo,
        url: n.url,
        fonte: n.fonte,
        data: n.data,
        lugar: n.lugar,
        eixo: n.eixo,
        tema: n.tema,
        idioma: n.idioma,
        epicos: idsDosEpicos(n),
        subtemas: idsDosSubtemas(n),
        nome: nomeDaFonte(n.fonte),
        quando: quando(n.data),
        imagem: imagemDaNoticia(n),
      })),
    ),
  );
