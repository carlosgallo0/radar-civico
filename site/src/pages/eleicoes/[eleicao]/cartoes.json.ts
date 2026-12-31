// O que o cartão de cada área do mapa de votos mostra (components/graficos/MapaDeVotos.astro).
// Fica fora do HTML: a página só busca este arquivo quando o mapa aparece.
import { ELEICOES } from '../../../lib/eleicoes';
import { cartoesDe, coresDe } from '../../../lib/mapaDeVotos';

export const getStaticPaths = () => ELEICOES.map((e) => ({ params: { eleicao: e.id } }));

export const GET = ({ params }: { params: { eleicao: string } }) =>
  new Response(JSON.stringify({ cores: coresDe(params.eleicao), celulas: cartoesDe(params.eleicao) }), {
    headers: { 'Content-Type': 'application/json' },
  });
