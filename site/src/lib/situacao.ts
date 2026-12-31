// O que aconteceu com um texto na pauta, curto o bastante para caber numa pílula. A Câmara às
// vezes escreve o motivo junto ("Retirado de pauta devido à apresentação do Requerimento…"):
// a pílula fica só com o que aconteceu, e o texto inteiro vai para o title.

/** Até aqui cabe: "Transferida para a reunião seguinte" tem cinco. */
const MAXIMO = 5;
/** Passou do máximo, ficam as quatro primeiras. */
const CORTE = 4;
/** Onde começa o motivo: o que vem depois não entra na pílula. */
const MOTIVO = /\s*(?:[,;:(–—]|\s-\s|\b(?:devido|por|pois|porque|que|conforme|em razão|em virtude|após|tendo em vista)\b)/i;

export function situacaoCurta(resultado: string) {
  const inteiro = resultado.trim().replace(/\s+/g, ' ');
  const m = MOTIVO.exec(inteiro);
  const antes = m && m.index > 0 ? inteiro.slice(0, m.index) : inteiro;
  const palavras = antes.split(' ');
  return palavras.length > MAXIMO ? palavras.slice(0, CORTE).join(' ') : antes;
}
