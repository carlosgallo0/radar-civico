// "BH em um minuto": a contagem dos sinais, o número que abre cada épico e o que mudou. O número
// é o que piorou ou preocupa, tirado de uma fila curta; quando melhora, outro toma o lugar. A
// regra está em juizo.ts e em docs/decisoes/0024-placar-da-cidade.md.
import { radar, type Numero } from './dados';
import { fimDoPeriodo, maisGrave, maisNovas, mudou, type Bom, type Tom } from './juizo';
import { lerNumero, perdaMinima } from './leitura';
import { br, contasBH, numero, obraAntes, painel, type Indicador } from './painel';

/** O mesmo fato com outra conta: não conta duas vezes no placar. */
const REPETIDOS = new Set(['divida-receita']);
export type Situacao = Extract<Tom, 'ruim' | 'alerta' | 'bom'>;
export const SITUACOES: { tom: Situacao; desenho: string; um: string; varios: string }[] = [
  { tom: 'ruim', desenho: '×', um: 'piorou', varios: 'pioraram' },
  { tom: 'alerta', desenho: '!', um: 'pede atenção', varios: 'pedem atenção' },
  { tom: 'bom', desenho: '✓', um: 'vai bem', varios: 'vão bem' },
];
export const dizer = (s: (typeof SITUACOES)[number], n: number) => (n === 1 ? s.um : s.varios);

interface NaCapa {
  id: string;
  diz: string;
  valor?: () => string;
  nota?: string;
}
/** A fila de cada épico, na ordem de desempate. Crime só abre se piorar. */
const filas: Record<string, NaCapa[]> = {
  direito_a_cidade: [
    { id: 'rua', diz: 'pessoas no cadastro de rua' },
    { id: 'aluguel', diz: 'de alta do aluguel em um ano' },
    { id: 'uma-hora', diz: 'levam mais de 1 hora até o trabalho' },
    { id: 'roubos', diz: 'roubos em um ano' },
    { id: 'assassinatos', diz: 'assassinatos em um ano' },
  ],
  saneamento_clima: [
    { id: 'agua-perdida', diz: 'da água, no mínimo, se perde no caminho', valor: () => `${perdaMinima()}%` },
    { id: 'reciclagem', diz: 'do lixo das casas é reciclado' },
    { id: 'esgoto', diz: 'das casas têm o esgoto tratado' },
  ],
  ia_trabalho: [
    { id: 'desemprego', diz: 'de desemprego' },
    { id: 'informal', diz: 'trabalham sem carteira ou por conta própria' },
  ],
  orcamento_gestao: [
    { id: 'cesta', diz: 'custa a cesta básica', nota: '26% em um ano' },
    { id: 'resultado', diz: 'faltaram na conta de 2025' },
    { id: 'obra', diz: 'de cada R$ 100 viram obra' },
    { id: 'divida', diz: 'é a dívida por morador' },
  ],
  redes_humanas: [
    { id: 'espera', diz: 'conseguem especialista em até 60 dias' },
    { id: 'bebes', diz: 'bebês morrem a cada mil que nascem' },
    { id: 'leitura', diz: 'das crianças leem bem no fim do 2º ano' },
    { id: 'cedo', diz: 'mortes antes da hora por 100 mil pessoas' },
  ],
};

const tomDe = (i?: Indicador) => (i ? lerNumero(i).juizo?.tom : undefined);
const contar = (lista: Indicador[]) =>
  Object.fromEntries(SITUACOES.map(({ tom }) => [tom, lista.filter((i) => tomDe(i) === tom).length])) as Record<Situacao, number>;

export const placar = painel.flatMap((p) => {
  const todos = new Map(p.subtemas.flatMap((s) => s.indicadores).map((i) => [i.id, i]));
  const fila = (filas[p.epico] ?? []).filter((c) => todos.has(c.id));
  const capa = maisGrave(fila, (c) => tomDe(todos.get(c.id)));
  if (!capa) return [];
  const i = todos.get(capa.id)!;
  const { juizo } = lerNumero(i);
  return [
    {
      epico: p.epico,
      nome: p.nome,
      id: i.id,
      valor: capa.valor?.() ?? i.valor,
      diz: capa.diz,
      juizo,
      nota: capa.nota ?? juizo?.nota,
      conta: contar([...todos.values()].filter((x) => !REPETIDOS.has(x.id))),
    },
  ];
});
export const total = Object.fromEntries(
  SITUACOES.map(({ tom }) => [tom, placar.reduce((n, p) => n + p.conta[tom], 0)]),
) as Record<Situacao, number>;

// O que mudou --------------------------------------------------------------------------------

export interface Mudanca {
  id: string;
  epico: string;
  nome: string;
  valor: string;
  /** Contra o quê: "era 47,7% há um ano". */
  era: string;
  quando: string;
  /** O último dia do dado, para pôr em ordem. */
  dia: string;
  tom: Tom;
  seta: '↑' | '↓';
}
/** Mais velho que isto não é novidade. */
const VALE_POR = 240 * 24 * 3600 * 1000;
const QUANTAS = 5;

const epicoDe = new Map(painel.flatMap((p) => p.subtemas.flatMap((s) => s.indicadores.map((i) => [i.id, p.epico]))));
type Bruta = Omit<Mudanca, 'epico' | 'tom' | 'seta' | 'dia'> & { agora: number; antes: number; bom?: Bom; dia: string | null };

function doNumero(id: Numero['indicador'], lugar: Numero['lugar'], nome: string, ha: string, bom?: Bom): Bruta[] {
  const n = numero(id, lugar);
  if (!n?.antes) return [];
  const escrever = (v: number) => (id === 'dolar' ? `R$ ${br(v, 2)}` : `${br(v, id === 'selic' ? 2 : 1)}%`);
  const dia = fimDoPeriodo(n.referencia);
  return [
    {
      id,
      nome,
      valor: escrever(n.valor),
      era: `era ${escrever(n.antes.valor)} ${ha}`,
      quando: n.referencia === dia ? diaCurto(dia) : n.referencia.replace(/ 20\d\d$/, ''),
      dia,
      agora: n.valor,
      antes: n.antes.valor,
      bom,
    },
  ];
}
const diaCurto = (dia: string) =>
  new Date(`${dia}T12:00`).toLocaleDateString('pt-BR', { day: 'numeric', month: 'long' });
const MES = (m: number) => new Date(2026, m - 1, 15).toLocaleDateString('pt-BR', { month: 'long' });

function crimes(id: 'roubos' | 'assassinatos', nome: string): Bruta[] {
  const p = radar.painel?.[id]?.parcial;
  if (!p) return [];
  const mes = MES(p.ate_mes);
  return [
    {
      id,
      nome,
      valor: br(p.total),
      era: `eram ${br(p.antes)} no mesmo período de ${p.ano - 1}`,
      quando: `até ${mes}`,
      dia: fimDoPeriodo(`${mes} ${p.ano}`),
      agora: p.total,
      antes: p.antes,
      bom: 'menos',
    },
  ];
}
function agua(): Bruta[] {
  const r = radar.painel?.reservatorios;
  if (!r?.ha_um_ano) return [];
  return [
    {
      id: 'agua-guardada',
      nome: 'Água nos reservatórios',
      valor: `${br(r.sistema, 1)}%`,
      era: `era ${br(r.ha_um_ano.sistema, 1)}% há um ano`,
      quando: diaCurto(r.dia),
      dia: r.dia,
      agora: r.sistema,
      antes: r.ha_um_ano.sistema,
      bom: 'mais',
    },
  ];
}
function calor(): Bruta[] {
  const p = radar.painel?.calor?.parcial;
  if (!p) return [];
  return [
    {
      id: 'calor',
      nome: 'Dias de calor forte no ano',
      valor: br(p.total),
      era: `eram ${br(p.antes)} no mesmo período de ${p.ano - 1}`,
      quando: `até ${diaCurto(p.ate)}`,
      dia: p.ate,
      agora: p.total,
      antes: p.antes,
    },
  ];
}
function obra(): Bruta[] {
  const o = contasBH?.orcamento;
  const antes = obraAntes();
  const gasto = (nome: string) => o?.linhas.find((l) => l.nome === nome)?.realizado;
  const [gastou, investiu] = [gasto('Gastou'), gasto('Investiu')];
  if (!o || !antes || !gastou || !investiu) return [];
  const agora = (100 * investiu) / gastou;
  return [
    {
      id: 'obra',
      nome: 'De cada R$ 100, viram obra',
      valor: `R$ ${br(agora, 2)}`,
      era: `eram R$ ${br(antes, 2)} no mesmo período de ${o.ano - 1}`,
      quando: `até ${o.mes}`,
      dia: fimDoPeriodo(`${o.mes} ${o.ano}`),
      agora,
      antes,
      bom: 'mais',
    },
  ];
}
/** Conferido à mão, em painel.ts: a fonte só publica a variação. */
const empresas: Bruta = {
  id: 'empresas-abertas',
  nome: 'Empresas abertas no ano',
  valor: '29.173',
  era: '8,9% a mais que no mesmo período de 2025',
  quando: 'até outubro',
  dia: '2026-10-31',
  agora: 1.089,
  antes: 1,
  bom: 'mais',
};

const naCapa = new Set(placar.map((p) => p.id));
const brutas: Bruta[] = [
  ...agua(),
  ...doNumero('selic', 'br', 'Juros ao ano', 'há um mês'),
  ...doNumero('dolar', 'br', 'Dólar', 'há um mês'),
  ...doNumero('inflacao', 'bh', 'Inflação em 12 meses', 'no mês anterior', 'menos'),
  ...doNumero('aluguel', 'bh', 'Alta do aluguel em 12 meses', 'no mês anterior', 'menos'),
  ...doNumero('desemprego', 'bh', 'Desemprego', 'há um ano', 'menos'),
  ...crimes('roubos', 'Roubos no ano'),
  ...crimes('assassinatos', 'Assassinatos no ano'),
  ...calor(),
  ...obra(),
  empresas,
];
/** O que mudou 5% ou mais e ainda não está no placar, do mais novo para o mais velho. */
export const mudancas: Mudanca[] = maisNovas(
  brutas.flatMap(({ agora, antes, bom, dia, ...m }) => {
    const epico = epicoDe.get(m.id);
    const j = mudou(agora, antes, bom);
    if (!epico || !j || !dia || naCapa.has(m.id) || Date.now() - Date.parse(dia) > VALE_POR) return [];
    return [{ ...m, ...j, epico, dia }];
  }),
  QUANTAS,
);
