// A frase da capa: troca à meia-noite e ao meio-dia de Brasília, em ordem sorteada.
// Nas datas marcadas (13/5, 21/4…), a frase do dia passa na frente.
// O sorteio usa o número do bloco como semente: todo mundo vê a mesma frase, sem rede e sem IA.
// Cada volta passa por todas as frases antes de repetir. As frases ficam em citacoes.json, feito à mão,
// e só entram depois de conferidas na fonte (ver docs/banco-de-citacoes.md).
import lista from './citacoes.json';

export interface Citacao {
  texto: string;
  autor: string;
  obra: string;
  original: string;
  url?: string;
  /** Dias do ano ("DD/MM") em que a frase passa na frente do sorteio. */
  datas?: string[];
}

const citacoes: Citacao[] = lista;
const HORA = 3600e3;

/** Gerador simples com semente (mulberry32): o mesmo bloco dá sempre o mesmo sorteio. */
function sorteador(semente: number) {
  let a = semente >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** A ordem das frases numa volta. */
function ordem(volta: number) {
  const n = citacoes.length;
  const sortear = sorteador(volta * 2654435761);
  const fila = Array.from({ length: n }, (_, i) => i);
  for (let i = n - 1; i > 0; i--) {
    const j = Math.floor(sortear() * (i + 1));
    [fila[i], fila[j]] = [fila[j], fila[i]];
  }
  return fila;
}

export function citacaoDaVez(agora = new Date()): Citacao {
  const n = citacoes.length;
  // Hora de Brasília (UTC−3): os blocos começam à meia-noite e ao meio-dia.
  const local = new Date(agora.getTime() - 3 * HORA);
  const bloco = Math.floor(local.getTime() / (12 * HORA));
  // Frase com data: no dia dela, passa na frente do sorteio. Se houver mais de uma, revezam por bloco.
  const hoje = `${String(local.getUTCDate()).padStart(2, '0')}/${String(local.getUTCMonth() + 1).padStart(2, '0')}`;
  const doDia = citacoes.filter((c) => c.datas?.includes(hoje));
  if (doDia.length > 0) return doDia[bloco % doDia.length];
  const volta = Math.floor(bloco / n);
  const fila = ordem(volta);
  // Na virada da volta, a primeira não pode repetir a última da volta anterior.
  if (n > 1 && fila[0] === ordem(volta - 1)[n - 1]) [fila[0], fila[1]] = [fila[1], fila[0]];
  return citacoes[fila[bloco - volta * n]];
}
