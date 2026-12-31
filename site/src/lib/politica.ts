// As pistas da faixa de Política: o que cada gaveta fechada conta antes de alguém abrir.
// Tudo é calculado na montagem do site, a partir do radar.json; nada aqui usa IA. As pistas das
// casas (plenário e comissões) ficam em parlamentos.ts, que serve às quatro.
import { porcento, radar, type Lei } from './dados';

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

/**
 * O que a casa produziu: quantas leis e quantos projetos, quanto disso muda alguma regra e a lei
 * mais recente. Os decretos ficam de fora: são do Executivo, não da casa.
 */
export function pistaDaCasa(onde: Lugar) {
  const daqui = radar.leis.filter((l) => l.lugar === onde && l.especie !== 'decreto');
  const partes = naturezas.map((n) => ({ ...n, n: daqui.filter((l) => l.natureza === n.id).length }));
  const regras = daqui.filter((l) => l.natureza === 'regra');
  const contagem = new Map<string, number>();
  for (const l of regras) for (const t of l.temas) contagem.set(t, (contagem.get(t) ?? 0) + 1);
  const [tema] = [...contagem].sort((a, b) => b[1] - a[1]);
  const leis = daqui.filter((l) => l.especie === 'lei');
  const projetos = daqui.filter((l) => l.especie === 'projeto');
  const recentes = [...leis].sort((a, b) => b.data.localeCompare(a.data)) as Lei[];
  const porTema = (lista: Lei[], t: (typeof TEMAS)[number]) => lista.filter((l) => l.temas.some((x) => t.re.test(x))).length;
  return {
    total: daqui.length,
    partes,
    regras: regras.length,
    leis: leis.length,
    projetos: projetos.length,
    tema: tema ? { nome: tema[0], n: tema[1] } : null,
    temas: TEMAS.map((t) => ({ nome: t.nome, leis: porTema(leis, t), projetos: porTema(projetos, t) })),
    ultimas: recentes.slice(0, 2),
  };
}

/**
 * Dez temas, em palavras curtas, para a pista: cada casa escreve os seus de um jeito ("Saúde",
 * "Saúde Pública"), e aqui eles se juntam. O que não cai em nenhum fica de fora da pista.
 */
export const TEMAS = [
  { nome: 'Educação', re: /Educação/ },
  { nome: 'Saúde', re: /Saúde/ },
  { nome: 'Arte', re: /Arte|Cultura/ },
  { nome: 'Transporte', re: /Transporte|Viação|Trânsito/ },
  { nome: 'Trabalho', re: /Trabalho/ },
  { nome: 'Direitos humanos', re: /Direitos Humanos/ },
  { nome: 'Desenvolvimento urbano', re: /Cidades|Desenvolvimento Urbano/ },
  { nome: 'Administração pública', re: /Administração Pública/ },
  { nome: 'Meio ambiente', re: /Meio Ambiente/ },
  { nome: 'Previdência', re: /Previdência|Assistência Social/ },
] as const;

// Prefeitura -------------------------------------------------------------------------------------

export function pistaDaPrefeitura() {
  const obras = radar.executivo.filter((a) => a.tipo === 'obra');
  const diario = radar.executivo.filter((a) => a.tipo === 'diario');
  const comEtapa = obras.filter((a) => a.etapa);
  const decreto = diario.find((a) => a.categoria === 'Decreto');
  const destaque = comEtapa[0] ?? obras[0] ?? decreto ?? radar.executivo[0];
  return {
    obras: obras.length,
    governo: radar.executivo.filter((a) => a.tipo === 'governo').length,
    diario: diario.length,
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
