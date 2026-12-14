// Os assuntos da semana de cada eixo: o nível do meio entre a gaveta de notícias e a manchete.
// Vêm do Em alta de 7 dias (pipeline/em_alta.py); nada aqui usa IA.
import { daSemana, eixos, radar, recolhidos, type Eixo, type Instancia, type Noticia } from './dados';

export interface AssuntoDaSemana {
  termo: string;
  noticias: Noticia[];
  /** As posições de todas as notícias do assunto, para o filtro do Em alta. */
  posicoes: number[];
}

/** Um nome próprio ou uma expressão diz mais que uma palavra solta, como "eleito". */
const forte = (termo: string) => /^\p{Lu}/u.test(termo) || termo.includes(' ');

/**
 * Os assuntos mais citados nas notícias da semana de um eixo, do Em alta de 7 dias.
 * Um assunto cujas notícias já estão quase todas num escolhido antes fica de fora ("China" e
 * "Chinese"). Por enquanto, a contagem decide; mais adiante, os votos de quem lê.
 */
export function assuntosDaSemana(eixo: Eixo, onde: Instancia, quantos = 4): AssuntoDaSemana[] {
  const posicao = eixos.findIndex((e) => e.id === eixo);
  const termos = radar.em_alta?.['7d']?.[onde]?.termos ?? [];
  const daqui = new Set(daSemanaNo(eixo, onde));
  const candidatos = termos
    .filter((t) => (t.eixos[posicao] ?? 0) >= 2)
    .map((t) => ({
      termo: t.termo,
      posicoes: t.noticias,
      noticias: t.noticias
        .map((i) => radar.noticias[i])
        .filter((n) => daqui.has(n))
        .sort((a, b) => b.data.localeCompare(a.data)),
    }))
    .filter((c) => c.noticias.length >= 2)
    .sort((a, b) => Number(forte(b.termo)) - Number(forte(a.termo)) || b.noticias.length - a.noticias.length);

  // Primeiro, só os que têm ao menos três notícias; se não der três assuntos, valem os de duas.
  const comTres = escolher(candidatos.filter((c) => c.noticias.length >= 3), quantos);
  return comTres.length >= 3 ? comTres : escolher(candidatos, quantos);
}

/** "China" e "Chinese": o mesmo assunto com outra terminação. "Bolsa" e "Bolsonaro", não. */
const simples = (termo: string) => termo.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLowerCase();
function mesmoAssunto(a: string, b: string) {
  const [curto, longo] = [simples(a), simples(b)].sort((x, y) => x.length - y.length);
  return curto.length >= 5 && longo.length - curto.length <= 3 && longo.startsWith(curto.slice(0, -1));
}

function escolher(candidatos: AssuntoDaSemana[], quantos: number) {
  const escolhidos: AssuntoDaSemana[] = [];
  const usadas = new Set<Noticia>();
  for (const c of candidatos) {
    const repetidas = c.noticias.filter((n) => usadas.has(n)).length;
    if (repetidas / c.noticias.length > 0.6) continue;
    if (escolhidos.some((e) => mesmoAssunto(e.termo, c.termo))) continue;
    escolhidos.push(c);
    for (const n of c.noticias) usadas.add(n);
    if (escolhidos.length === quantos) break;
  }
  return escolhidos;
}

/** As notícias da semana de um eixo, no lugar, sem crimes nem famosos. */
export const daSemanaNo = (eixo: Eixo, onde: Instancia) =>
  daSemana.filter((n) => n.eixo === eixo && n.lugar === onde && !recolhidos.includes(n.tema));
