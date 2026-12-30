// O que o plenário, as fichas e os cartões da Câmara de BH precisam, calculado na montagem.
import { diaEAno, radar, type Vereador } from './dados';
import { campoDe, nomeDoCampo, notaDe } from './ideologia';
import { corDe } from './partidos';

export const vereadores: Vereador[] = radar.vereadores ?? [];
export const composicao = radar.composicao?.cmbh;
export const CADEIRAS = composicao?.cadeiras ?? 41;
export const MAIORIA = composicao?.maioria ?? 21;
export const DOIS_TERCOS = composicao?.dois_tercos ?? 28;

export const SEM_BLOCO = 'Sem bloco';

/** A miniatura baixada na montagem, ou nada (aí entram as iniciais). */
export const fotoDe = (v: Vereador) =>
  v.foto && /^[0-9a-f]{16}$/.test(v.foto) ? `/fotos/itens/${v.foto}.webp` : null;

export const idDoCartao = (v: Vereador) => `cartao-ver-${v.id}`;

const vereadorA = (v: Vereador) => (v.genero === 'feminino' ? 'Vereadora' : 'Vereador');

/** "Vereadora · titular", "Vereador · suplente em exercício". */
export function cargoDe(v: Vereador) {
  if (v.condicao === 'suplente') return `${vereadorA(v)} · suplente em exercício`;
  if (v.condicao === 'titular') return `${vereadorA(v)} · titular`;
  return vereadorA(v);
}

/** Desde quando, dito do jeito que a fonte permite. */
export function desdeQuando(v: Vereador) {
  if (!v.desde) return null;
  if (v.desde_origem === 'posse') return `No mandato desde a posse, em ${diaEAno(v.desde)}.`;
  if (v.desde_origem === 'radar')
    return `Em exercício pelo menos desde ${diaEAno(v.desde)}, quando o Radar começou a ler a Câmara.`;
  return `Em exercício desde ${diaEAno(v.desde)}.`;
}

/** Quantos em cada grupo, do maior para o menor; "Sem bloco" sempre por último. */
export function contar(chave: (v: Vereador) => string) {
  const n = new Map<string, number>();
  for (const v of vereadores) n.set(chave(v), (n.get(chave(v)) ?? 0) + 1);
  return [...n]
    .sort((a, b) => Number(a[0] === SEM_BLOCO) - Number(b[0] === SEM_BLOCO) || b[1] - a[1] || a[0].localeCompare(b[0], 'pt-BR'))
    .map(([id, quantos]) => ({ id, n: quantos }));
}

export const partidoDe = (v: Vereador) => v.partido ?? 'Sem partido';
export const blocoDe = (v: Vereador) => v.bloco ?? SEM_BLOCO;

export const partidos = contar(partidoDe).map((p) => ({ ...p, rotulo: p.id, ...corDe(p.id) }));

/** As cores dos blocos não são de partido: tons neutros, do mais escuro ao mais claro. */
const TONS_DE_BLOCO = ['#3b4a6b', '#5b6b8c', '#7d8bab', '#9eaac6', '#bfc8dc'];
export const blocos = contar(blocoDe).map((b, i) => ({
  ...b,
  rotulo: b.id,
  cor: b.id === SEM_BLOCO ? '#e3e7ef' : TONS_DE_BLOCO[Math.min(i, TONS_DE_BLOCO.length - 1)],
  cor_texto: b.id === SEM_BLOCO || i >= 3 ? '#1f1f1f' : '#ffffff',
}));

/** O campo do partido do vereador (Esquerda, Centro-direita, Direita), pela tabela de ideologia. */
export const SEM_CAMPO = 'Sem classificação';
const siglasNaCasa = vereadores.map((v) => v.partido ?? '');
export function campoDoVereador(v: Vereador) {
  const c = campoDe(v.partido);
  return c ? nomeDoCampo(c, siglasNaCasa) : SEM_CAMPO;
}

/** Da esquerda para a direita pela nota do partido; no mesmo partido, as mulheres primeiro e,
 * entre elas e entre eles, quem teve mais votos em 2024. */
export const mulherPrimeiro = (v: Vereador) => (v.genero === 'feminino' ? 0 : 1);
export const porVotos = (a: Vereador, b: Vereador) =>
  (b.votos_2024 ?? 0) - (a.votos_2024 ?? 0) || a.nome.localeCompare(b.nome, 'pt-BR');
export const porEspectro = (a: Vereador, b: Vereador) =>
  notaDe(a.partido) - notaDe(b.partido) ||
  partidoDe(a).localeCompare(partidoDe(b)) ||
  mulherPrimeiro(a) - mulherPrimeiro(b) ||
  porVotos(a, b);
