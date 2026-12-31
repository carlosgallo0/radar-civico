// O que o plenário, as fichas e as comissões da Assembleia, da Câmara dos Deputados e do Senado
// precisam (ADR 0022). As mesmas regras da Câmara de BH (lib/camara.ts), mas para qualquer casa:
// tudo recebe a casa, nada lê uma lista fixa.
import { diaEAno, radar, type ComissaoDaCasa, type Parlamentar, type Parlamento } from './dados';
import { CAMPOS, NOMES_DOS_CAMPOS, TINTA_DO_CAMPO, campoDe, notaDe, type Campo } from './ideologia';

export const parlamentos = radar.parlamentos ?? {};

export const SEM_BLOCO = 'Sem bloco';
export const SEM_CAMPO = 'sem';
export type CampoOuSem = Campo | typeof SEM_CAMPO;

/** A miniatura baixada na montagem, ou nada (aí entram as iniciais). */
export const fotoDe = (p: Parlamentar) =>
  p.foto && /^[0-9a-f]{16}$/.test(p.foto) ? `/fotos/itens/${p.foto}.webp` : null;

export const idDoCartao = (p: Parlamentar) => `cartao-${p.id}`;
export const idDaFicha = (p: Parlamentar) => `ficha-${p.id}`;
export const idDaComissao = (casa: Parlamento, c: { id: string }) => `com-${casa.id}-${c.id}`;

export const partidoDe = (p: { partido: string | null }) => p.partido ?? 'Sem partido';
export const blocoDe = (p: Parlamentar) => p.bloco ?? SEM_BLOCO;
export const generoDe = (p: Parlamentar) => (p.genero === 'feminino' ? 'mulher' : 'homem');
export const campoOuSem = (sigla: string | null | undefined): CampoOuSem => campoDe(sigla) ?? SEM_CAMPO;
export const nomeDoCampo = (c: CampoOuSem) => (c === SEM_CAMPO ? 'Sem classificação' : NOMES_DOS_CAMPOS[c]);
export const tintaDoCampo = (c: CampoOuSem) => (c === SEM_CAMPO ? 'var(--fraca)' : TINTA_DO_CAMPO[c]);
export const CAMPOS_E_SEM: CampoOuSem[] = [...CAMPOS, SEM_CAMPO];

/** "deputada estadual", "senador": o cargo no gênero de quem ocupa. */
export function cargoDe(casa: Parlamento, p: Parlamentar) {
  const [um] = casa.membro;
  const dela = p.genero === 'feminino' ? um.replace(/^deputado/, 'deputada').replace(/^senador$/, 'senadora') : um;
  const cargo = dela[0].toUpperCase() + dela.slice(1);
  const partes = [cargo, casa.id !== 'almg' && p.uf, p.condicao === 'suplente' && 'suplente em exercício'];
  return partes.filter(Boolean).join(' · ');
}

export function desdeQuando(p: Parlamentar) {
  return p.desde ? `Em exercício desde ${diaEAno(p.desde)}.` : null;
}

/** Da esquerda para a direita pela nota do partido; no partido, as mulheres primeiro e, entre
 * elas e entre eles, quem assina mais projetos. */
export const porProjetos = (a: Parlamentar, b: Parlamentar) =>
  b.conta.projetos - a.conta.projetos || a.nome.localeCompare(b.nome, 'pt-BR');
export const porEspectro = (a: Parlamentar, b: Parlamentar) =>
  notaDe(a.partido) - notaDe(b.partido) ||
  partidoDe(a).localeCompare(partidoDe(b)) ||
  Number(a.genero !== 'feminino') - Number(b.genero !== 'feminino') ||
  porProjetos(a, b);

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
};
