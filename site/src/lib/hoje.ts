// O resumo do dia, no cabeçalho: o que dá para saber na montagem, dia por dia. Quem escolhe o dia é
// scripts/hoje.ts, no aparelho de quem lê: a página pode ter sido montada ontem.

interface Projeto {
  especie: string;
  lugar: string;
  data: string;
  situacao: string | null;
}

/**
 * Quantos projetos o plenário da Câmara de BH vota (ou votou) em cada dia: { "2026-12-14": 9 }.
 * De BH, os projetos só vêm do plenário: a pauta no dia da reunião e, depois, o resultado
 * (connectors/cmbh_plenario.py). O que foi adiado ou retirado não chegou a ser votado.
 */
export function votacoesPorDia(leis: Projeto[]): Record<string, number> {
  const dias: Record<string, number> = {};
  for (const { especie, lugar, data, situacao } of leis) {
    if (especie !== 'projeto' || lugar !== 'bh' || /^(Adiad|Retirad)/.test(situacao ?? '')) continue;
    dias[data] = (dias[data] ?? 0) + 1;
  }
  return dias;
}
