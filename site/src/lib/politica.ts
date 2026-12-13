// As pistas da faixa de Política: o que cada gaveta fechada conta antes de alguém abrir.
// Tudo é calculado na montagem do site, a partir do radar.json; nada aqui usa IA.
import {
  daSemana, eixos, porcento, radar, recolhidos, type Instancia, type Lei, type Noticia,
} from './dados';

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

/** Quanto do que a casa produziu muda alguma regra, e o que mudou por último. */
export function pistaDaCasa(onde: Lugar) {
  const daqui = radar.leis.filter((l) => l.lugar === onde);
  const partes = naturezas.map((n) => ({ ...n, n: daqui.filter((l) => l.natureza === n.id).length }));
  const regras = daqui.filter((l) => l.natureza === 'regra');
  const contagem = new Map<string, number>();
  for (const l of regras) for (const t of l.temas) contagem.set(t, (contagem.get(t) ?? 0) + 1);
  const [tema] = [...contagem].sort((a, b) => b[1] - a[1]);
  const ultima = [...regras].sort((a, b) => b.data.localeCompare(a.data))[0] as Lei | undefined;
  return {
    total: daqui.length,
    partes,
    regras: regras.length,
    projetos: regras.filter((l) => l.especie === 'projeto').length,
    tema: tema ? { nome: tema[0], n: tema[1] } : null,
    ultima,
  };
}

// Prefeitura -------------------------------------------------------------------------------------

export function pistaDaPrefeitura() {
  const obras = radar.executivo.filter((a) => a.tipo === 'obra');
  const comEtapa = obras.filter((a) => a.etapa);
  const destaque = comEtapa[0] ?? obras[0] ?? radar.executivo[0];
  return {
    obras: obras.length,
    governo: radar.executivo.length - obras.length,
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

// Notícias: os assuntos da semana ----------------------------------------------------------------

const POLITICA = eixos.findIndex((e) => e.id === 'politica');

export interface AssuntoDaPolitica {
  termo: string;
  noticias: Noticia[];
  /** As posições de todas as notícias do assunto, para o filtro do Em alta. */
  posicoes: number[];
}

/** Um nome próprio ou uma expressão diz mais que uma palavra solta, como "eleito". */
const forte = (termo: string) => /^\p{Lu}/u.test(termo) || termo.includes(' ');

/**
 * Os assuntos mais citados nas notícias de política da semana, do Em alta de 7 dias.
 * Um assunto cujas notícias já estão quase todas num escolhido antes fica de fora ("China" e
 * "Chinese"). Por enquanto, a contagem decide; mais adiante, os votos de quem lê.
 */
export function assuntosDaPolitica(onde: Instancia, quantos = 4): AssuntoDaPolitica[] {
  const termos = radar.em_alta?.['7d']?.[onde]?.termos ?? [];
  const daqui = new Set(
    daSemana.filter((n) => n.eixo === 'politica' && n.lugar === onde && !recolhidos.includes(n.tema)),
  );
  const candidatos = termos
    .filter((t) => (t.eixos[POLITICA] ?? 0) >= 2)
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

function escolher(candidatos: AssuntoDaPolitica[], quantos: number) {
  const escolhidos: AssuntoDaPolitica[] = [];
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

/** Quantas notícias de política há na semana, no lugar. */
export const noticiasDaSemana = (onde: Instancia) =>
  daSemana.filter((n) => n.eixo === 'politica' && n.lugar === onde && !recolhidos.includes(n.tema)).length;
