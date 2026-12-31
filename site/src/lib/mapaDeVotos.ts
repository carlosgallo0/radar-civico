// O que o componente do mapa de votos precisa, montado uma vez por eleição no build:
// os desenhos (células e círculos), quem lidera cada célula e a legenda.
// As contas ficam em lib/eleicoes.ts, que não depende do site; a cor vem de lib/partidos.ts.
import {
  areaEmPixels, caminho, cidade, circulos, DEGRAUS_DA_FATIA, degrauDaFatia, ELEICOES, ler,
  liderancas, maisVotadosPorCelula, mediana, nomeProprio, projecao, type Eleicao,
} from './eleicoes';
import { corDe, partido } from './partidos';
import { compactar, concentracao, porCelula, type Votavel } from './votosDoCandidato';

export const LARGURA = 600;

const cache = new Map<string, ReturnType<typeof montar>>();

export function mapaDe(id: string) {
  if (!cache.has(id)) cache.set(id, montar(id));
  return cache.get(id)!;
}

function montar(id: string) {
  const eleicao = ELEICOES.find((e) => e.id === id) as Eleicao;
  if (!eleicao) throw new Error(`Eleição desconhecida: ${id}`);
  const { celulas, votos } = ler(id);
  const proj = projecao(celulas, LARGURA);
  const cs = cidade(celulas, votos);
  const area = celulas.reduce((t, c) => t + areaEmPixels(c, proj), 0);
  const bolas = circulos(cs, proj, area);
  const { partidos, empates } = liderancas(cs);
  return {
    eleicao,
    votos,
    largura: proj.largura,
    altura: proj.altura,
    celulas: cs.map((c, i) => ({
      ...c,
      d: caminho(celulas[i], proj),
      circulo: bolas[i],
      degrau: degrauDaFatia(c.fatia),
      empate: c.lideres.length > 1,
      // O destaque da legenda acende pelo partido; o empate tem caixa própria.
      chave: c.lideres.length > 1 ? 'empate' : c.lideres[0],
    })),
    lideres: partidos.map((p) => ({ ...p, ...corDe(p.sigla), nome: partido(p.sigla)?.nome ?? p.sigla })),
    empates: empates.map((c) => ({ id: c.id, partidos: c.lideres })),
    fatiaMediana: mediana(cs.map((c) => c.fatia)),
    menorFatia: Math.min(...cs.map((c) => c.fatia)),
    maiorFatia: Math.max(...cs.map((c) => c.fatia)),
    eleitores: cs.reduce((t, c) => t + c.eleitores, 0),
  };
}

export { DEGRAUS_DA_FATIA };

/** O que o cartão de cada célula mostra, para o JSON que a página busca ao abrir o mapa. */
export function cartoesDe(id: string) {
  const m = mapaDe(id);
  const top = maisVotadosPorCelula(m.votos, m.celulas.length, 5);
  return m.celulas.map((c, i) => ({
    locais: c.locais.map(nomeProprio),
    bairro: nomeProprio(c.bairro),
    eleitores: c.eleitores,
    validos: c.validos,
    brancos: c.brancos,
    nulos: c.nulos,
    lideres: c.lideres,
    fatia: c.fatia,
    mais: top[i].map(([sq, votos]) => {
      const x = m.votos.candidatos[sq];
      return { nome: nomeProprio(x.nome), partido: x.partido, eleito: x.situacao === 'eleito', genero: x.genero, votos };
    }),
  }));
}

/** As cores de todos os partidos que aparecem no cartão, para o script não depender do radar. */
export function coresDe(id: string) {
  const m = mapaDe(id);
  const siglas = new Set(Object.values(m.votos.candidatos).map((c) => c.partido));
  return Object.fromEntries([...siglas].map((s) => [s, corDe(s).cor]));
}

/**
 * O modo Candidato: todos os candidatos e partidos, com os votos de cada célula, para a página
 * buscar quando alguém escolhe um nome. Vem junto a referência dos eleitos: quanto da votação
 * deles saiu dos 10% de células mais fortes (a mediana).
 */
export function candidatosDe(id: string) {
  const m = mapaDe(id);
  const n = m.celulas.length;
  const candidatos: Votavel[] = Object.values(m.votos.candidatos).map((c) => ({
    id: c.numero,
    tipo: 'candidato',
    nome: nomeProprio(c.nome),
    partido: c.partido,
    situacao: c.situacao,
    genero: c.genero,
    total: c.votos.reduce((t, [, q]) => t + q, 0),
    v: compactar(c.votos),
  }));
  const partidos: Votavel[] = Object.entries(m.votos.partidos).map(([sigla, votos]) => ({
    id: sigla,
    tipo: 'partido',
    nome: partido(sigla)?.nome ?? sigla,
    partido: sigla,
    total: votos.reduce((t, [, q]) => t + q, 0),
    v: compactar(votos),
  }));
  const eleitos = candidatos.filter((c) => c.situacao === 'eleito');
  return {
    validos: m.votos.validos,
    lista: [...partidos, ...candidatos].sort((a, b) => b.total - a.total),
    eleitos: {
      n: eleitos.length,
      concentracao: mediana(eleitos.map((c) => concentracao(porCelula(c.v, n)).fatia)),
    },
  };
}
