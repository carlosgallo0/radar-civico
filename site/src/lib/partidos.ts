// As cores dos partidos vêm do radar.json (docs/partidos.yaml → tabela partido). Nenhum
// componente tem cor de partido própria: todos perguntam aqui.
import { radar, type Partido } from './dados';

const SEM = { cor: '#c4c4c4', cor_texto: '#1f1f1f' };
const lista = radar.partidos?.lista ?? [];
const porSigla = new Map(lista.map((p) => [p.sigla, p]));

/** A cor do partido e a do texto em cima dela; cinza quando não há partido ou dado. */
export function corDe(sigla: string | null | undefined) {
  const p = sigla ? porSigla.get(sigla) : undefined;
  return p ? { cor: p.cor, cor_texto: p.cor_texto } : (radar.partidos?.sem_partido ?? SEM);
}

export const partido = (sigla: string | null | undefined): Partido | undefined =>
  sigla ? porSigla.get(sigla) : undefined;

/** O estilo de um elemento pintado com a cor do partido: `--cor` e `--cor-texto`. */
export const estiloDe = (sigla: string | null | undefined) => {
  const { cor, cor_texto } = corDe(sigla);
  return `--cor:${cor};--cor-texto:${cor_texto}`;
};
