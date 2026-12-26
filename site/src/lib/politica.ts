// As pistas da faixa de Política: o que cada gaveta fechada conta antes de alguém abrir.
// Tudo é calculado na montagem do site, a partir do radar.json; nada aqui usa IA.
import {
  porcento, radar, type Lei,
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

// Vereadores e comissões (só BH) -----------------------------------------------------------------

/** Quantos vereadores, de quantos partidos, e as maiores bancadas. */
export function pistaDosVereadores() {
  const vereadores = radar.vereadores ?? [];
  const partidos = radar.camara?.resumo.partidos ?? [];
  const governo = vereadores.find((v) => v.liderancas.some((l) => l === 'Líder de Governo'));
  return {
    total: vereadores.length,
    partidos: partidos.length,
    maiores: partidos.slice(0, 4),
    governo,
  };
}

/** Quantas comissões, e o que elas fizeram no último mês. */
export function pistaDasComissoes() {
  const camara = radar.camara;
  if (!camara || camara.comissoes.length === 0) return null;
  const comPauta = camara.comissoes
    .filter((c) => c.pauta?.itens.length)
    .sort((a, b) => b.pauta!.dia.localeCompare(a.pauta!.dia));
  return { ...camara.resumo, ultima: comPauta[0] ?? null };
}

/** "Iza Lourença" → "IL", para quem ainda não tem foto. */
export const iniciais = (nome: string) =>
  nome
    .replace(/^(?:Dra?\.|Professora?|Sargento)\s+/, '')
    .split(/\s+/)
    .filter((p) => p.length > 2 || /^[A-ZÁÉÍÓÚ]/.test(p))
    .slice(0, 2)
    .map((p) => p[0])
    .join('')
    .toUpperCase();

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
