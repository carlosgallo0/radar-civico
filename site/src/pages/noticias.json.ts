import { antigas, nomeDaFonte, quando } from '../lib/dados';

/** Notícias com mais de uma semana, já no formato que a página mostra. */
export const GET = () =>
  new Response(
    JSON.stringify(antigas.map((n) => ({ ...n, nome: nomeDaFonte(n.fonte), quando: quando(n.data) }))),
  );
