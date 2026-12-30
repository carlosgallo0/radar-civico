// As pistas da faixa de Política: o que cada gaveta fechada conta antes de alguém abrir.
// Tudo é calculado na montagem do site, a partir do radar.json; nada aqui usa IA.
import {
  porcento, radar, type Lei, type Vereador,
} from './dados';
import { CAMPOS, campoDe, nomeDoCampo, notaDe, type Campo } from './ideologia';

export type Lugar = 'bh' | 'mg' | 'br';
export const lugares: Lugar[] = ['bh', 'mg', 'br'];

// Legislativo ------------------------------------------------------------------------------------

export const casaDe: Record<Lugar, { nome: string; faz: string }> = {
  bh: { nome: 'Câmara de BH', faz: 'O que os vereadores aprovam' },
  mg: { nome: 'Assembleia de Minas', faz: 'O que os deputados estaduais propõem e aprovam' },
  br: { nome: 'Congresso', faz: 'O que deputados e senadores propõem e aprovam' },
};

const naturezas = [
  { id: 'regra', nome: 'mudam regras' },
  { id: 'homenagem', nome: 'homenagens' },
  { id: 'rotina', nome: 'rotina' },
] as const;

/**
 * O que a casa produziu: quantas leis e quantos projetos, quanto disso muda alguma regra e a lei
 * mais recente. Os decretos ficam de fora: são do Executivo, não da casa.
 */
export function pistaDaCasa(onde: Lugar) {
  const daqui = radar.leis.filter((l) => l.lugar === onde && l.especie !== 'decreto');
  const partes = naturezas.map((n) => ({ ...n, n: daqui.filter((l) => l.natureza === n.id).length }));
  const regras = daqui.filter((l) => l.natureza === 'regra');
  const contagem = new Map<string, number>();
  for (const l of regras) for (const t of l.temas) contagem.set(t, (contagem.get(t) ?? 0) + 1);
  const [tema] = [...contagem].sort((a, b) => b[1] - a[1]);
  const leis = daqui.filter((l) => l.especie === 'lei');
  const projetos = daqui.filter((l) => l.especie === 'projeto');
  const recentes = [...leis].sort((a, b) => b.data.localeCompare(a.data)) as Lei[];
  const porTema = (lista: Lei[], t: (typeof TEMAS)[number]) => lista.filter((l) => l.temas.some((x) => t.re.test(x))).length;
  return {
    total: daqui.length,
    partes,
    regras: regras.length,
    leis: leis.length,
    projetos: projetos.length,
    tema: tema ? { nome: tema[0], n: tema[1] } : null,
    temas: TEMAS.map((t) => ({ nome: t.nome, leis: porTema(leis, t), projetos: porTema(projetos, t) })),
    ultimas: recentes.slice(0, 2),
  };
}

/**
 * Dez temas, em palavras curtas, para a pista: cada casa escreve os seus de um jeito ("Saúde",
 * "Saúde Pública"), e aqui eles se juntam. O que não cai em nenhum fica de fora da pista.
 */
export const TEMAS = [
  { nome: 'Educação', re: /Educação/ },
  { nome: 'Saúde', re: /Saúde/ },
  { nome: 'Arte', re: /Arte|Cultura/ },
  { nome: 'Transporte', re: /Transporte|Viação|Trânsito/ },
  { nome: 'Trabalho', re: /Trabalho/ },
  { nome: 'Direitos humanos', re: /Direitos Humanos/ },
  { nome: 'Desenvolvimento urbano', re: /Cidades|Desenvolvimento Urbano/ },
  { nome: 'Administração pública', re: /Administração Pública/ },
  { nome: 'Meio ambiente', re: /Meio Ambiente/ },
  { nome: 'Previdência', re: /Previdência|Assistência Social/ },
] as const;

// Vereadores e comissões (só BH) -----------------------------------------------------------------

const vereadores: Vereador[] = radar.vereadores ?? [];
const partidoDoVereador = new Map(vereadores.map((v) => [v.id, v.partido]));
// A mesma ordem do plenário: da esquerda para a direita pela nota do partido e, no partido, as
// mulheres primeiro e quem teve mais votos. Assim cada bolinha da pista voa para perto do lugar dela.
const daEsquerdaParaDireita = (a: Vereador, b: Vereador) =>
  notaDe(a.partido) - notaDe(b.partido) ||
  (a.partido ?? '').localeCompare(b.partido ?? '') ||
  Number(a.genero !== 'feminino') - Number(b.genero !== 'feminino') ||
  (b.votos_2024 ?? 0) - (a.votos_2024 ?? 0) ||
  a.nome.localeCompare(b.nome, 'pt-BR');

/** Os vereadores em três campos, da esquerda para a direita, e quem passa da maioria sozinho. */
export function pistaDosVereadores(maioria = radar.composicao?.cmbh?.maioria ?? 21) {
  const siglas = vereadores.map((v) => v.partido ?? '');
  const campos = CAMPOS.map((campo) => {
    const membros = vereadores.filter((v) => campoDe(v.partido) === campo).sort(daEsquerdaParaDireita);
    const n = new Map<string, number>();
    for (const v of membros) n.set(v.partido!, (n.get(v.partido!) ?? 0) + 1);
    return {
      campo,
      nome: nomeDoCampo(campo, siglas),
      membros,
      partidos: [...n].map(([sigla, quantos]) => ({ sigla, n: quantos })),
    };
  }).filter((c) => c.membros.length > 0);
  const semCampo = vereadores.filter((v) => campoDe(v.partido) === null);
  const maior = [...campos].sort((a, b) => b.membros.length - a.membros.length)[0];
  return {
    total: vereadores.length,
    maioria,
    campos,
    semCampo,
    comMaioria: maior && maior.membros.length >= maioria ? maior : null,
  };
}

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
export const nomeCurto = (id: string, nome: string) =>
  NOMES_CURTOS[id] ?? nome.split(',')[0];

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
/** A ordem dos épicos no site, para ordenar as comissões pelo principal. */
export const ORDEM_DOS_EPICOS = ['direito_a_cidade', 'saneamento_clima', 'ia_trabalho', 'orcamento_gestao', 'redes_humanas'];
export function epicosDaComissao(c: { id: string; nome: string; tipo: string }): string[] {
  if (EPICOS_DA_COMISSAO[c.id]) return EPICOS_DA_COMISSAO[c.id];
  const pelo = EPICO_PELO_NOME.find(([re]) => re.test(c.nome))?.[1];
  const lista = c.tipo === 'CPI' ? ['orcamento_gestao', pelo] : [pelo];
  return [...new Set(lista.filter((e): e is string => !!e))].slice(0, 2);
}

/**
 * As comissões em miniatura: os titulares de cada uma, da esquerda para a direita, com o
 * presidente marcado, e quantas cada campo preside.
 */
export function pistaDasComissoes() {
  const camara = radar.camara;
  if (!camara || camara.comissoes.length === 0) return null;
  const comissoes = camara.comissoes.map((c) => {
    const titulares = c.membros
      .filter((m) => !m.suplente)
      .map((m) => ({ ...m, partido: partidoDoVereador.get(m.id) ?? null, presidente: m.cargo === 'Presidente' }))
      .sort(
        (a, b) =>
          Number(b.presidente) - Number(a.presidente) ||
          notaDe(a.partido) - notaDe(b.partido) ||
          a.nome.localeCompare(b.nome, 'pt-BR'),
      );
    return {
      id: c.id,
      nome: c.nome,
      curto: nomeCurto(c.id, c.nome),
      tipo: c.tipo,
      epicos: epicosDaComissao(c),
      permanente: c.permanente,
      prazo: c.prazo,
      titulares,
      presidente: titulares.find((m) => m.presidente) ?? null,
    };
  });
  // As fixas primeiro, pelo épico principal; as temporárias no fim, na ordem da Câmara.
  const ordemDaCamara = new Map(comissoes.map((c, i) => [c.id, i]));
  const lugar = (c: (typeof comissoes)[number]) => {
    if (!c.permanente) return 1000 + ordemDaCamara.get(c.id)!;
    const i = ORDEM_DOS_EPICOS.indexOf(c.epicos[0] ?? '');
    return (i < 0 ? 50 : i) * 100 + ordemDaCamara.get(c.id)!;
  };
  comissoes.sort((a, b) => lugar(a) - lugar(b));
  const comPresidente = comissoes.filter((c) => c.presidente);
  const presidem = new Map<Campo, number>();
  for (const c of comPresidente) {
    const campo = campoDe(c.presidente!.partido);
    if (campo) presidem.set(campo, (presidem.get(campo) ?? 0) + 1);
  }
  return {
    ...camara.resumo,
    comissoes,
    comPresidente: comPresidente.length,
    presidem: CAMPOS.map((campo) => ({ campo, n: presidem.get(campo) ?? 0 })),
  };
}

/** "Iza Lourença" → "IL", para quem ainda não tem foto. */
export const iniciais = (nome: string) =>
  nome
    .replace(/^(?:Dra?\.|Professora?|Sargento)\s+/, '')
    .split(/\s+/)
    .filter((p) => p.length > 2 || /^[A-ZÁÉÍÓÚ]/.test(p))
    .slice(0, 2)
    .map((p) => p[0])
    .join('')
    .toUpperCase();

// Prefeitura -------------------------------------------------------------------------------------

export function pistaDaPrefeitura() {
  const obras = radar.executivo.filter((a) => a.tipo === 'obra');
  const diario = radar.executivo.filter((a) => a.tipo === 'diario');
  const comEtapa = obras.filter((a) => a.etapa);
  const decreto = diario.find((a) => a.categoria === 'Decreto');
  const destaque = comEtapa[0] ?? obras[0] ?? decreto ?? radar.executivo[0];
  return {
    obras: obras.length,
    governo: radar.executivo.filter((a) => a.tipo === 'governo').length,
    diario: diario.length,
    concluidas: obras.filter((a) => a.etapa === 'Concluída').length,
    destaque,
  };
}

// Dinheiro público -------------------------------------------------------------------------------

const governo: Record<Lugar, string> = { bh: 'A Prefeitura', mg: 'O governo de Minas', br: 'O governo federal' };
const verbo: Record<string, string> = { Arrecadou: 'arrecadou', Gastou: 'gastou', Investiu: 'investiu' };

/** Três medidores e a frase que eles contam: o que está mais atrasado em relação ao calendário. */
export function pistaDoDinheiro(onde: Lugar) {
  const contas = radar.contas[onde];
  if (!contas) return null;
  const { orcamento, folha } = contas;
  const linhas = orcamento.linhas.map((l) => ({ nome: l.nome, fatia: l.realizado / l.previsto }));
  const atrasada = [...linhas].sort((a, b) => a.fatia - b.fatia)[0];
  const ano = porcento(orcamento.corrido * 100);
  const frase =
    atrasada.fatia < orcamento.corrido - 0.15
      ? `${governo[onde]} ${verbo[atrasada.nome] ?? atrasada.nome.toLowerCase()} só ${porcento(atrasada.fatia * 100)} do previsto para ${orcamento.ano}, com ${ano} do ano já passado.`
      : `${governo[onde]} segue o calendário: ${ano} do ano passou, e as contas andam no mesmo passo.`;
  const pix = radar.emendas[onde];
  return {
    linhas,
    corrido: orcamento.corrido,
    frase,
    folha: { percentual: folha.percentual, maximo: folha.maximo },
    emendas: pix ? { total: pix.total, ano: pix.ano, maior: pix.quem[0] } : null,
  };
}
