// O modo Candidato do mapa de votos (components/graficos/MapaDeVotos.astro): os votos de cada
// candidato e partido por área. A página só busca este arquivo quando alguém escolhe um nome.
import { ELEICOES } from '../../../lib/eleicoes';
import { candidatosDe, coresDe } from '../../../lib/mapaDeVotos';

export const getStaticPaths = () => ELEICOES.map((e) => ({ params: { eleicao: e.id } }));

export const GET = ({ params }: { params: { eleicao: string } }) =>
  new Response(JSON.stringify({ ...candidatosDe(params.eleicao), cores: coresDe(params.eleicao) }), {
    headers: { 'Content-Type': 'application/json' },
  });
