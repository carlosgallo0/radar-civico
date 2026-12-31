// O que o plenário, as fichas e as comissões das quatro casas precisam: Câmara de BH, Assembleia,
// Câmara dos Deputados e Senado (ADR 0022). Tudo recebe a casa, nada lê uma lista fixa. A Câmara
// de BH chega no mesmo formato por lib/cmbh.ts; o que só ela tem (votos de 2024, pautas, épicos)
// é opcional, e cada regra daqui usa quando há.
import { montarCmbh } from './cmbh';
import { diaEAno, radar, type ComissaoDaCasa, type MembroDaComissao, type Parlamentar, type Parlamento } from './dados';
import { CAMPOS, NOMES_DOS_CAMPOS, TINTA_DO_CAMPO, campoDe, notaDe, type Campo } from './ideologia';

export const cmbh = montarCmbh(radar);
export const parlamentos: Partial<Record<Parlamento['id'], Parlamento>> = {
  ...(cmbh ? { cmbh } : {}),
  ...radar.parlamentos,
};

export const SEM_BLOCO = 'Sem bloco';
export const SEM_CAMPO = 'sem';
export type CampoOuSem = Campo | typeof SEM_CAMPO;

/** A miniatura baixada na montagem, ou nada (aí entram as iniciais). */
export const fotoDe = (p: Pick<Parlamentar, 'foto'>) =>
  p.foto && /^[0-9a-f]{16}$/.test(p.foto) ? `/fotos/itens/${p.foto}.webp` : null;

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

export const idDoCartao = (p: Parlamentar) => `cartao-${p.id}`;
export const idDaFicha = (p: Parlamentar) => `ficha-${p.id}`;
export const idDaComissao = (casa: Parlamento, c: { id: string }) => `com-${casa.id}-${c.id}`;
/** O membro de uma comissão é `${casa}-${id}` na lista de quem está em exercício. */
export const idDoMembro = (casa: Parlamento, id: string | null) => (id ? `${casa.id}-${id}` : null);

/** "da Assembleia", "do Senado". */
export const daCasa = (casa: Parlamento) => `${casa.id === 'senado' ? 'do' : 'da'} ${casa.nome}`;

/**
 * O nome do filtro na URL (?partido=PT). A Câmara de BH, a casa da capa, fica com os nomes curtos,
 * os mesmos de antes; as outras levam o id da casa (?partido-senado=PT), porque dividem a página.
 */
export const paramDe = (casa: Parlamento, nome: string) => (casa.lugar === 'bh' ? nome : `${nome}-${casa.id}`);
const CARTAO_NA_URL: Record<Parlamento['id'], string> = {
  cmbh: 'vereador',
  almg: 'deputado-estadual',
  camara: 'deputado',
  senado: 'senador',
};
export const paramDoCartao = (casa: Parlamento) => CARTAO_NA_URL[casa.id];

export const partidoDe = (p: { partido: string | null }) => p.partido ?? 'Sem partido';
export const blocoDe = (p: Parlamentar) => p.bloco ?? SEM_BLOCO;
export const generoDe = (p: Parlamentar) => (p.genero === 'feminino' ? 'mulher' : 'homem');
export const campoOuSem = (sigla: string | null | undefined): CampoOuSem => campoDe(sigla) ?? SEM_CAMPO;
export const nomeDoCampo = (c: CampoOuSem) => (c === SEM_CAMPO ? 'Sem classificação' : NOMES_DOS_CAMPOS[c]);
export const tintaDoCampo = (c: CampoOuSem) => (c === SEM_CAMPO ? 'var(--fraca)' : TINTA_DO_CAMPO[c]);
export const CAMPOS_E_SEM: CampoOuSem[] = [...CAMPOS, SEM_CAMPO];

const memo = <T>(f: (casa: Parlamento) => T) => {
  const guardado = new WeakMap<Parlamento, T>();
  return (casa: Parlamento) => {
    if (!guardado.has(casa)) guardado.set(casa, f(casa));
    return guardado.get(casa)!;
  };
};
/** A casa publica os blocos? (Senado e Câmara de BH, sim.) Aí quem não está em nenhum aparece como "Sem bloco". */
export const temBlocos = memo((casa) => casa.membros.some((p) => p.bloco));
/** A casa tem os votos da última eleição? (Só a de BH, pelo TSE.) */
export const temVotos = memo((casa) => casa.membros.some((p) => p.votos_2024 != null));
/** O parlamentar pelo id do membro de uma comissão. */
export const membroPorId = memo((casa) => new Map(casa.membros.map((p) => [p.id, p])));

/** "Deputada estadual", "Senador · RJ", "Vereadora · titular": o cargo no gênero de quem ocupa. */
export function cargoDe(casa: Parlamento, p: Parlamentar) {
  const [um] = casa.membro;
  const dela =
    p.genero === 'feminino'
      ? um.replace(/^deputado/, 'deputada').replace(/^senador$/, 'senadora').replace(/^vereador$/, 'vereadora')
      : um;
  const cargo = dela[0].toUpperCase() + dela.slice(1);
  // Em BH a condição vem do TSE para todos, então "titular" também diz alguma coisa; nas outras
  // casas ela é parcial, e só a suplência aparece.
  const condicao =
    p.condicao === 'suplente' ? 'suplente em exercício' : p.condicao === 'titular' && casa.lugar === 'bh' ? 'titular' : null;
  const partes = [cargo, casa.lugar === 'br' && p.uf, condicao];
  return partes.filter(Boolean).join(' · ');
}

/** Desde quando, dito do jeito que a fonte permite. */
export function desdeQuando(p: Parlamentar) {
  if (!p.desde) return null;
  if (p.desde_origem === 'posse') return `No mandato desde a posse, em ${diaEAno(p.desde)}.`;
  if (p.desde_origem === 'radar')
    return `Em exercício pelo menos desde ${diaEAno(p.desde)}, quando o Radar começou a ler a casa.`;
  return `Em exercício desde ${diaEAno(p.desde)}.`;
}

const votos = (p: Parlamentar) => p.votos_2024 ?? 0;
/** Nas fichas: quem assina mais projetos no alto (e, empatados, quem teve mais votos). */
export const porProjetos = (a: Parlamentar, b: Parlamentar) =>
  b.conta.projetos - a.conta.projetos || votos(b) - votos(a) || a.nome.localeCompare(b.nome, 'pt-BR');
/** No plenário: quem teve mais votos, onde a casa tem a eleição (BH); nas outras, quem assina mais projetos. */
export const porPeso = (a: Parlamentar, b: Parlamentar) => votos(b) - votos(a) || porProjetos(a, b);
/** Da esquerda para a direita pela nota do partido; no partido, as mulheres primeiro e, entre
 * elas e entre eles, pelo peso (votos ou projetos). */
export const porEspectro = (a: Parlamentar, b: Parlamentar) =>
  notaDe(a.partido) - notaDe(b.partido) ||
  partidoDe(a).localeCompare(partidoDe(b)) ||
  Number(a.genero !== 'feminino') - Number(b.genero !== 'feminino') ||
  porPeso(a, b);

/** Quantos em cada grupo, do maior para o menor; "Sem bloco" sempre por último. */
export function contar<T>(lista: T[], chave: (x: T) => string) {
  const n = new Map<string, number>();
  for (const x of lista) n.set(chave(x), (n.get(chave(x)) ?? 0) + 1);
  return [...n]
    .sort((a, b) => Number(a[0] === SEM_BLOCO) - Number(b[0] === SEM_BLOCO) || b[1] - a[1] || a[0].localeCompare(b[0], 'pt-BR'))
    .map(([id, quantos]) => ({ id, n: quantos }));
}

/** As cores dos blocos não são de partido: tons neutros, do mais escuro ao mais claro. */
const TONS_DE_BLOCO = ['#3b4a6b', '#5b6b8c', '#7d8bab', '#9eaac6', '#bfc8dc'];
export function blocosDe(membros: Parlamentar[]) {
  return contar(membros, blocoDe).map((b, i) => ({
    ...b,
    rotulo: b.id,
    cor: b.id === SEM_BLOCO ? '#e3e7ef' : TONS_DE_BLOCO[Math.min(i, TONS_DE_BLOCO.length - 1)],
    cor_texto: b.id === SEM_BLOCO || i >= 3 ? '#1f1f1f' : '#ffffff',
  }));
}

/** Quantos em cada campo, na ordem esquerda, centro, direita (e os sem classificação no fim). */
export function porCampo<T extends { partido: string | null }>(lista: T[]) {
  return CAMPOS_E_SEM.map((c) => ({
    campo: c,
    nome: nomeDoCampo(c),
    tinta: tintaDoCampo(c),
    deles: lista.filter((x) => campoOuSem(x.partido) === c),
  })).filter((c) => c.deles.length > 0);
}

/** A segunda marca do placar: dois terços em BH (emenda à Lei Orgânica), três quintos nas outras
 * (emenda à Constituição). */
export function quorumEspecial(casa: Parlamento) {
  if (casa.dois_tercos) return { n: casa.dois_tercos, rotulo: 'dois terços', frase: `dois terços, ${casa.dois_tercos}` };
  if (casa.tres_quintos)
    return {
      n: casa.tres_quintos,
      rotulo: 'três quintos',
      frase: `uma emenda à Constituição pede três quintos, ${casa.tres_quintos}`,
    };
  return null;
}

/** O que a gaveta fechada conta: os campos, as mulheres e, no Congresso, a bancada de Minas. */
export function pistaDaBancada(casa: Parlamento) {
  const mulheres = casa.membros.filter((p) => p.genero === 'feminino').length;
  const deMinas = casa.lugar === 'br' ? casa.membros.filter((p) => p.uf === 'MG').length : null;
  return {
    campos: porCampo(casa.membros).map((c) => ({ ...c, n: c.deles.length })),
    mulheres,
    deMinas,
    total: casa.membros.length,
  };
}

/** Os membros em três campos, da esquerda para a direita, na ordem do plenário (assim cada
 * bolinha da pista voa para perto do lugar dela), com os partidos de cada campo. */
export function pistaDosMembros(casa: Parlamento) {
  const campos = CAMPOS.map((campo) => {
    const membros = casa.membros.filter((p) => campoDe(p.partido) === campo).sort(porEspectro);
    return { campo, nome: NOMES_DOS_CAMPOS[campo], membros, partidos: contar(membros, partidoDe).map(({ id, n }) => ({ sigla: id, n })) };
  }).filter((c) => c.membros.length > 0);
  return { campos, semCampo: casa.membros.filter((p) => campoDe(p.partido) === null) };
}

const presidentes = (c: ComissaoDaCasa) => c.membros.filter((m) => m.presidente);

/** Quem preside as comissões, por campo: quem manda na pauta de cada uma. */
export function pistaDasComissoes(casa: Parlamento) {
  const presididas = casa.comissoes.flatMap(presidentes);
  return {
    n: casa.comissoes.length,
    campos: porCampo(presididas).map((c) => ({ ...c, n: c.deles.length })),
    semPresidente: casa.comissoes.filter((c) => presidentes(c).length === 0).length,
  };
}

export const NOME_DO_TIPO: Record<string, string> = {
  permanente: 'Permanente',
  extraordinaria: 'Extraordinária',
  cpi: 'CPI',
  estudo: 'Estudo',
};
export const ehPermanente = (c: ComissaoDaCasa) => c.tipo === 'permanente';

/** A ordem dos épicos no site, para ordenar as comissões pelo principal. */
export const ORDEM_DOS_EPICOS = ['direito_a_cidade', 'saneamento_clima', 'ia_trabalho', 'orcamento_gestao', 'redes_humanas'];

const daEsquerda = <T extends { partido: string | null }>(a: T, b: T) =>
  notaDe(a.partido) - notaDe(b.partido) || partidoDe(a).localeCompare(partidoDe(b));

/**
 * As comissões que têm membros, em ordem: onde há épicos (BH), as fixas pelo épico principal e as
 * temporárias no fim, na ordem da casa; nas outras, as permanentes primeiro, pelo nome. Cada uma
 * com os titulares da esquerda para a direita (quem preside primeiro) e os suplentes.
 */
export const comissoesEmOrdem = memo((casa) => {
  const ordemDaCasa = new Map(casa.comissoes.map((c, i) => [c.id, i]));
  const comEpicos = casa.comissoes.some((c) => c.epicos?.length);
  const lugar = (c: ComissaoDaCasa) => {
    if (!ehPermanente(c)) return 1000 + ordemDaCasa.get(c.id)!;
    const i = ORDEM_DOS_EPICOS.indexOf(c.epicos?.[0] ?? '');
    return (i < 0 ? 50 : i) * 100 + ordemDaCasa.get(c.id)!;
  };
  const ordem = comEpicos
    ? (a: ComissaoDaCasa, b: ComissaoDaCasa) => lugar(a) - lugar(b)
    : (a: ComissaoDaCasa, b: ComissaoDaCasa) =>
        Number(!ehPermanente(a)) - Number(!ehPermanente(b)) || a.curto.localeCompare(b.curto, 'pt-BR');
  return casa.comissoes
    .filter((c) => c.membros.length > 0)
    .sort(ordem)
    .map((c) => {
      const titulares = c.membros.filter((m) => !m.suplente);
      return {
        ...c,
        titulares,
        pontos: [...titulares].sort(
          (a, b) => Number(b.presidente) - Number(a.presidente) || daEsquerda(a, b) || a.nome.localeCompare(b.nome, 'pt-BR'),
        ),
        suplentes: c.membros.filter((m) => m.suplente),
        presidente: c.membros.find((m) => m.presidente) ?? null,
      };
    });
});

/** Presidente, vices pela ordem, relator; o resto depois. */
export function lugarDoCargo(cargo: string) {
  if (/^president/i.test(cargo)) return 0;
  const vice = cargo.match(/^(\d)?º?\s*vice/i);
  if (vice) return 1 + Number(vice[1] ?? 0);
  if (/^relator/i.test(cargo)) return 8;
  return 9;
}
/** Quem tem cargo na comissão, na ordem dos cargos. */
export const comCargo = (membros: MembroDaComissao[]) =>
  membros.filter((m) => !m.suplente && m.cargo).sort((a, b) => lugarDoCargo(a.cargo!) - lugarDoCargo(b.cargo!));
/** "Vice-Presidente" → "Vice-presidente", "Presidenta" fica. */
export const nomeDoCargo = (cargo: string) => cargo.replace(/Vice-P/, 'Vice-p');
