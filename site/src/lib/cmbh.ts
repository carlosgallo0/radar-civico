// A Câmara de BH no formato das outras casas (Parlamento; ADR 0022): os vereadores, as comissões e
// a composição que o pipeline exporta à parte (pipeline/camara.py e pipeline/composicao.py), juntos
// aqui para o plenário, as fichas e as comissões serem os mesmos componentes nas quatro casas.
// O que só BH tem (votos de 2024, pautas, assinaturas, épicos das comissões) entra nos campos
// opcionais do formato.
// Só tipos daqui: o teste (tests/cmbh.test.mjs) monta a casa de uma fixture, sem o radar.json.
import type { Camara, Comissao, ComissaoDaCasa, Composicao, Parlamentar, Parlamento, Vereador } from './dados';

/** "Educação, Ciência, Tecnologia, Cultura…" → "Educação": cabe numa célula pequena. */
const NOMES_CURTOS: Record<string, string> = {
  'administracao-publica': 'Administração e Segurança',
  'direitos-humanos-e-defesa-do-consumidor': 'Direitos Humanos',
  'educacao-ciencia-tecnologia-cultura-desporto-lazer-e-turismo': 'Educação e Cultura',
  'legislacao-e-justica': 'Legislação e Justiça',
  'meio-ambiente-e-politica-urbana': 'Meio Ambiente',
  'mobilidade-urbana-indústria-comércio-e-serviços': 'Mobilidade e Comércio',
  'orcamento-e-financas-publicas': 'Orçamento',
  'saude-e-saneamento': 'Saúde',
};

/**
 * Os épicos de cada comissão, até dois, o principal primeiro. É uma aproximação, decidida com o
 * dono do projeto em 30/12/2026: as CPIs têm Orçamento e gestão como principal, seja qual for o
 * assunto; o assunto, se houver, entra como segundo.
 */
const EPICOS_DA_COMISSAO: Record<string, string[]> = {
  'administracao-publica': ['direito_a_cidade', 'orcamento_gestao'],
  'direitos-humanos-e-defesa-do-consumidor': ['redes_humanas', 'direito_a_cidade'],
  'educacao-ciencia-tecnologia-cultura-desporto-lazer-e-turismo': ['redes_humanas'],
  'legislacao-e-justica': ['orcamento_gestao'],
  'meio-ambiente-e-politica-urbana': ['saneamento_clima', 'direito_a_cidade'],
  'mobilidade-urbana-indústria-comércio-e-serviços': ['direito_a_cidade', 'ia_trabalho'],
  mulheres: ['redes_humanas'],
  'orcamento-e-financas-publicas': ['orcamento_gestao'],
  'saude-e-saneamento': ['redes_humanas', 'saneamento_clima'],
};
const EPICO_PELO_NOME: [RegExp, string][] = [
  [/Gastronomia|Turismo|Moda|Emprego|Trabalho/, 'ia_trabalho'],
  [/Educação|Saúde|Cultura|Mulher|Direitos/, 'redes_humanas'],
  [/Ambiente|Água|Clima|Saneamento/, 'saneamento_clima'],
  [/Mobilidade|Habitação|Segurança/, 'direito_a_cidade'],
];
export function epicosDaComissao(c: { id: string; nome: string; tipo: string }): string[] {
  if (EPICOS_DA_COMISSAO[c.id]) return EPICOS_DA_COMISSAO[c.id];
  const pelo = EPICO_PELO_NOME.find(([re]) => re.test(c.nome))?.[1];
  const lista = c.tipo === 'CPI' ? ['orcamento_gestao', pelo] : [pelo];
  return [...new Set(lista.filter((e): e is string => !!e))].slice(0, 2);
}

/** "CPI: Educação" → "Educação": o tipo já vai no selo. */
const semTipo = (nome: string, tipo: string) => nome.replace(new RegExp(`^${tipo}:\\s*`), '');
/** Os tipos da Câmara no vocabulário das outras casas: permanente, cpi, estudo. */
const tipoDe = (c: Comissao) => (c.permanente ? 'permanente' : c.tipo.toLowerCase());

const ID = 'cmbh';
const doVereador = (id: string) => `${ID}-${id}`;

function parlamentar(v: Vereador): Parlamentar {
  return {
    id: doVereador(v.id),
    nome: v.nome,
    url: v.url,
    partido: v.partido,
    uf: null,
    genero: v.genero === 'feminino' || v.genero === 'masculino' ? v.genero : null,
    foto: v.foto,
    credito: v.credito,
    condicao: v.condicao,
    desde: v.desde,
    desde_origem: v.desde_origem,
    bloco: v.bloco,
    liderancas: v.liderancas,
    comissoes: v.comissoes,
    conta: v.conta,
    votos_2024: v.votos_2024,
    partido_eleicao: v.partido_eleicao,
    mudou_de_partido: v.mudou_de_partido,
    recentes: v.recentes,
  };
}

function comissao(c: Comissao, partidoDe: Map<string, string | null>): ComissaoDaCasa {
  return {
    id: c.id,
    sigla: null,
    nome: c.nome,
    curto: semTipo(c.nome, c.tipo),
    tipo: tipoDe(c),
    url: c.url,
    membros: c.membros.map((m) => ({
      id: m.id,
      nome: m.nome,
      partido: partidoDe.get(m.id) ?? null,
      cargo: m.cargo,
      suplente: m.suplente,
      presidente: !m.suplente && /^president/i.test(m.cargo ?? ''),
    })),
    mini: semTipo(NOMES_CURTOS[c.id] ?? c.nome.split(',')[0], c.tipo),
    epicos: epicosDaComissao(c),
    assuntos: c.assuntos,
    reuniao_fixa: c.reuniao_fixa,
    prazo: c.prazo,
    proximas: c.proximas,
    ultimas: c.ultimas,
    pauta: c.pauta,
  };
}

/** A Câmara de BH montada, ou nada quando a montagem não tem os vereadores. */
interface DaCamara {
  vereadores?: Vereador[];
  camara?: Camara;
  composicao?: { cmbh?: Composicao };
  atualizado_em: string;
}
export function montarCmbh(r: DaCamara): Parlamento | null {
  const vereadores = r.vereadores ?? [];
  if (vereadores.length === 0) return null;
  const composicao = r.composicao?.cmbh;
  const camara = r.camara;
  const partidoDe = new Map(vereadores.map((v) => [v.id, v.partido]));
  return {
    id: ID,
    nome: 'Câmara de BH',
    lugar: 'bh',
    membro: ['vereador', 'vereadores'],
    cadeiras: composicao?.cadeiras ?? 41,
    maioria: composicao?.maioria ?? 21,
    dois_tercos: composicao?.dois_tercos ?? 28,
    lido_em: r.atualizado_em.slice(0, 10),
    url: 'https://www.cmbh.mg.gov.br/vereadores/bancadasblocos',
    em_exercicio: vereadores.length,
    membros: vereadores.map(parlamentar),
    comissoes: (camara?.comissoes ?? []).map((c) => comissao(c, partidoDe)),
    outras_comissoes: camara?.outras_comissoes ?? [],
    pautas_desde: camara?.pautas_desde ?? null,
    proxima: camara?.resumo.proxima ?? null,
    saidas: composicao?.saidas ?? [],
  };
}
