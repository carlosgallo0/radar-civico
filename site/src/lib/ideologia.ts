// Onde cada partido fica entre a esquerda e a direita, segundo quem estuda partidos, e não
// segundo o Radar (ADR 0021). As notas são a média de 641 cientistas políticos em 2026, numa
// escala de 0 (extrema-esquerda) a 10 (extrema-direita): Bolognesi, Ribeiro e Codato, tabela 1.
// O texto ainda é preprint. Quando sair a versão revisada, ou a rodada de 2030, troca-se aqui.
//
// Arquivo sem importação de propósito: os testes leem este .ts direto com o Node.

export const FONTE_DA_IDEOLOGIA = {
  nome: 'Bolognesi, Ribeiro e Codato, “A Ideologia dos Partidos Políticos Brasileiros no Século XXI” (SciELO Preprints, 2026)',
  url: 'https://doi.org/10.1590/SciELOPreprints.19329',
  ano: 2026,
  especialistas: 641,
};

/** A nota de 2026 de cada partido, com a sigla do jeito que o site escreve (docs/partidos.yaml). */
export const NOTAS: Record<string, number> = {
  PSTU: 0.62,
  PCB: 0.74,
  UP: 0.78,
  PCO: 0.93,
  PSOL: 1.34,
  PCdoB: 1.74,
  PT: 2.78,
  Rede: 3.61,
  PSB: 3.67,
  PDT: 3.95,
  PV: 4.0,
  Cidadania: 6.38,
  Solidariedade: 6.47,
  MDB: 6.61,
  Avante: 6.62,
  PSDB: 6.87,
  PSD: 6.97,
  Mobiliza: 7.09,
  Agir: 7.35,
  Podemos: 7.48,
  Democrata: 7.7,
  PRTB: 7.85,
  PP: 8.1,
  DC: 8.29,
  União: 8.29,
  PRD: 8.34,
  Republicanos: 8.42,
  Novo: 8.95,
  Missão: 8.97,
  PL: 9.57,
};

/**
 * Partidos que estão em docs/partidos.yaml mas não na tabela dos autores: ficam sem campo, e o
 * Radar não inventa nota. O PMB entrou pelo mapa de votos de 2024 e não tem vereador.
 */
export const SEM_NOTA = ['PMB'];

/** As sete categorias dos autores, com os cortes deles. */
export type Categoria =
  | 'extrema-esquerda'
  | 'esquerda'
  | 'centro-esquerda'
  | 'centro'
  | 'centro-direita'
  | 'direita'
  | 'extrema-direita';

export function categoriaDe(nota: number): Categoria {
  if (nota <= 1.5) return 'extrema-esquerda';
  if (nota <= 3) return 'esquerda';
  if (nota < 4.5) return 'centro-esquerda';
  if (nota <= 5.5) return 'centro';
  if (nota <= 7) return 'centro-direita';
  if (nota <= 8.5) return 'direita';
  return 'extrema-direita';
}

/**
 * Três campos, para ler de relance: a esquerda vai até a centro-esquerda (nota abaixo de 4,5);
 * o meio junta centro e centro-direita (até 7); a direita inclui a extrema-direita.
 */
export type Campo = 'esquerda' | 'centro' | 'direita';
export const CAMPOS: Campo[] = ['esquerda', 'centro', 'direita'];

export function campoDe(sigla: string | null | undefined): Campo | null {
  const nota = sigla ? NOTAS[sigla] : undefined;
  if (nota === undefined) return null;
  return nota < 4.5 ? 'esquerda' : nota <= 7 ? 'centro' : 'direita';
}

/** O nome do campo. O do meio é "Centro", mesmo quando todos os partidos dele são de centro-direita. */
export const NOMES_DOS_CAMPOS: Record<Campo, string> = { esquerda: 'Esquerda', centro: 'Centro', direita: 'Direita' };
export function nomeDoCampo(campo: Campo, _siglas?: Iterable<string>): string {
  return NOMES_DOS_CAMPOS[campo];
}

/** Cores dos campos, escolhidas pelo dono do projeto (30/12/2026): esquerda em vermelho, centro
 * em amarelo escuro, direita em verde. Não são cores de partido. */
export const COR_DO_CAMPO: Record<Campo, { cor: string; cor_texto: string }> = {
  esquerda: { cor: '#b3261e', cor_texto: '#ffffff' },
  centro: { cor: '#b8860b', cor_texto: '#1f1f1f' },
  direita: { cor: '#2e7d32', cor_texto: '#ffffff' },
};

/** As mesmas cores para texto sobre o papel, no claro e no escuro. */
export const TINTA_DO_CAMPO: Record<Campo, string> = {
  esquerda: 'light-dark(#b3261e, #ff8a80)',
  centro: 'light-dark(#7a5a00, #e0b84a)',
  direita: 'light-dark(#2e7d32, #81c784)',
};

/** Para ordenar da esquerda para a direita; quem não tem nota vai para o fim. */
export const notaDe = (sigla: string | null | undefined) => (sigla && NOTAS[sigla] !== undefined ? NOTAS[sigla] : 99);
