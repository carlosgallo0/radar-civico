// O que os números do painel querem dizer: o título que conclui, o sinal (melhorou, piorou…), o
// aviso que muda a conclusão e o caso de outra cidade que já enfrentou o problema. Tudo o que
// depende de número ao vivo é calculado: o título muda junto com o dado. A regra está em juizo.ts
// e em docs/decisoes/0023-vereditos-com-regra.md.
import * as agua from './bacias';
import { casos, epicos, radar, type Caso, type Lei } from './dados';
import {
  daDistancia,
  daMeta,
  doBrasil,
  doPreco,
  noTempo,
  semNumeroDeBH,
  type Juizo,
  type Tom,
} from './juizo';
import { br, contasBH, daCidade, firme, numero, obraAntes, painel, type Indicador } from './painel';
import * as rios from './qualidadeDaAgua';
import * as sinisa from './sinisa';

export const ADR_DO_VEREDITO =
  'https://github.com/carlosgallo0/radar-civico/blob/main/docs/decisoes/0023-vereditos-com-regra.md';

export interface Leitura {
  /** A conclusão, em poucas palavras. Sem ela, vale o nome do número. */
  titulo: string;
  juizo: Juizo | null;
  /** A ressalva que muda a conclusão: fica à vista. As outras vão para o "?". */
  aviso?: string;
  casos: Caso[];
}
interface Regra {
  titulo: string | ((i: Indicador, j: Juizo | null) => string);
  juizo?: (i: Indicador) => Juizo | null;
  aviso?: string;
  casos?: string[];
}

const pct = (v: number) => `${br(v, v % 1 ? 1 : 0)}%`;
const int = (v: number) => br(v);
const um = (v: number) => br(v, 1);
/** A série até o último ano que a fonte não chama de preliminar. */
const anosFirmes = (i: Indicador) =>
  i.serie ? (i.serie.preliminar ? i.serie.anos.slice(0, -1) : i.serie.anos) : [];
const ultimo = (i: Indicador) => anosFirmes(i).at(-1);
const mudouDesde2019 = (i: Indicador) => {
  const anos = anosFirmes(i);
  const antes = anos.find((a) => a.ano === 2019);
  const agora = anos.at(-1);
  return antes && agora ? (agora.valor - antes.valor) / antes.valor : null;
};
/** "caíram 70% desde 2019", "subiram 12% desde 2019", "estão iguais a 2019". */
const desde2019 = (i: Indicador, [caiu, subiu, igual]: [string, string, string]) => {
  const m = mudouDesde2019(i);
  if (m === null) return null;
  const p = Math.round(100 * Math.abs(m));
  return p < 5 ? igual : `${m < 0 ? caiu : subiu} ${p}% desde 2019`;
};
const rotulo = (i: Indicador, nome: string) => i.barras?.find((b) => b.rotulo === nome)?.valor;
const inflacaoBH = () => numero('inflacao', 'bh')?.valor;

const regras: Record<string, Regra> = {
  // Direito à cidade
  'uma-hora': {
    titulo: '18,2% levam mais de 1 hora até o trabalho',
    juizo: () => doBrasil(18.2, 12.2, 'menos', pct),
    casos: ['medellin_metrocable', 'curitiba_rit'],
  },
  aluguel: {
    titulo: (_, j) =>
      j?.tom === 'ruim' ? 'O aluguel sobe mais que os outros preços' : 'O aluguel não sobe mais que os outros preços',
    juizo: (i) => {
      const [alta, inflacao] = [rotulo(i, 'Aluguel, Grande BH'), rotulo(i, 'Inflação, Grande BH')];
      return alta !== undefined && inflacao !== undefined ? doPreco(alta, inflacao, (v) => pct(Number(v.toFixed(1)))) : null;
    },
    casos: ['viena_gemeindebau'],
  },
  'mora-de-aluguel': {
    titulo: '29,6% das casas são alugadas; em 2016, eram 19,5%',
    casos: ['viena_gemeindebau'],
  },
  favelas: { titulo: '307 mil pessoas moram em favelas' },
  rua: {
    titulo: (i) => {
      const m = mudouDesde2019(i);
      if (m === null) return 'O cadastro de pessoas em situação de rua cresce';
      if (m >= 0.85 && m < 1) return 'O cadastro de pessoas em situação de rua quase dobrou desde 2019';
      if (m >= 1 && m < 1.2) return 'O cadastro de pessoas em situação de rua dobrou desde 2019';
      return `O cadastro de pessoas em situação de rua ${desde2019(i, ['caiu', 'cresceu', 'está igual a 2019'])}`;
    },
    juizo: (i) => noTempo(anosFirmes(i), 'menos', int),
    aviso: 'É o cadastro. O censo, que conta quem está de fato na rua, achou 5.344 em 2022.',
    casos: ['houston_moradia'],
  },
  alcance: {
    titulo: 'Os mais pobres alcançam 19% dos empregos em 1 hora; os mais ricos, 67%',
    juizo: () => daDistancia(19, 67, pct),
    casos: ['medellin_metrocable', 'curitiba_rit'],
  },
  'a-pe': {
    titulo: (i) => `Só ${i.valor} das casas têm o básico a 10 minutos a pé`,
    // O passo da conta mudou em 2023: antes disso, não se compara.
    juizo: () => noTempo((daCidade('a_pe')?.anos ?? []).filter((a) => a.ano >= 2023), 'mais', (v) => `${br(v)}%`),
    casos: ['paris_15_minutos'],
  },
  onibus: { titulo: 'A prefeitura pôs R$ 680 milhões nos ônibus em 2025', casos: ['curitiba_rit'] },
  assassinatos: {
    titulo: (i) => `Assassinatos ${desde2019(i, ['caíram', 'subiram', 'estão iguais a 2019']) ?? 'em BH'}`,
    juizo: (i) => noTempo(anosFirmes(i), 'menos', int),
    casos: ['medellin_metrocable', 'recife_compaz'],
  },
  roubos: {
    titulo: (i) => `Roubos ${desde2019(i, ['caíram', 'subiram', 'estão iguais a 2019']) ?? 'em BH'}`,
    juizo: (i) => noTempo(anosFirmes(i), 'menos', int),
  },
  mulher: {
    titulo: 'A violência contra a mulher subiu 7,6% em um ano',
    juizo: (i) => noTempo(anosFirmes(i), 'menos', (v) => `${br(v)} por 100 mil mulheres`),
  },
  feminicidio: { titulo: (i) => `${i.valor} mulheres foram mortas por serem mulheres em ${i.quando}` },

  // Saneamento e clima
  esgoto: {
    titulo: (i, j) =>
      j?.tom === 'bom' ? `${i.valor} das casas têm o esgoto tratado, e a meta é 90%` : `Só ${i.valor} das casas têm o esgoto tratado`,
    juizo: () => daMeta(Math.round(sinisa.bh.esgoto as number), 90, 'mais', pct),
  },
  capitais: { titulo: 'BH cumpre 1 das 3 metas de saneamento de 2033' },
  'caminho-da-agua': {
    titulo: () =>
      `De cada 100 litros de água tratada, ${br((100 * sinisa.caminho.perdida) / sinisa.caminho.entra)} se perdem no caminho`,
    casos: ['campinas_perdas'],
  },
  'agua-perdida': {
    titulo: () => `Pelo menos ${perdaMinima()}% da água tratada se perde no caminho`,
    juizo: () => daMeta(perdaMinima(), 25, 'menos', (v) => `${v}%`),
    aviso: 'São duas contas: a oficial e a da Copasa, que diz ter preenchido um campo errado. As duas passam da meta.',
    casos: ['campinas_perdas'],
  },
  'esgoto-bacia': { titulo: () => `O esgoto de ${agua.mil(agua.totais.foraDaEstacao)} moradores ainda cai nos córregos` },
  estacoes: { titulo: 'O esgoto de BH vai para o Arrudas e o Onça' },
  'esgoto-nos-rios': {
    titulo: (i) => `Desde ${rios.resumo.de}, Arrudas e Onça passaram do limite da lei em ${i.valor} coletas`,
    juizo: () => {
      const [arrudas, onca] = rios.RIOS.map((r) => r.periodos.at(-1)!.meio);
      const limite = rios.RIOS[0]!.limite;
      return {
        ...daMeta(Math.max(arrudas!, onca!), limite, 'menos', rios.escrever, true),
        porque: `o limite da lei é ${limite} mg/L; o valor do meio das coletas é ${rios.escrever(arrudas!)} no Arrudas e ${rios.escrever(onca!)} no Onça.`,
      };
    },
  },
  reciclagem: {
    titulo: (i, j) =>
      j?.tom === 'alerta' ? `A reciclagem não sai do ${br(Number(ultimo(i)?.valor ?? 1))}%` : `${i.valor} do lixo das casas é reciclado`,
    juizo: (i) => noTempo(anosFirmes(i), 'mais', pct1),
    casos: ['liubliana_lixo'],
  },
  'agua-guardada': {
    titulo: (i) => `Os reservatórios da Grande BH ${i.vivo ? 'estão' : 'estavam'} com ${i.valor} da água`,
    casos: ['singapura_newater'],
  },
  'rios-nas-noticias': {
    titulo: (i) => (i.valor === '1' ? '1 rio de BH virou notícia neste mês' : `${i.valor} rios de BH viraram notícia neste mês`),
  },
  inundacao: {
    titulo: (i) => `${i.valor} moradores vivem onde o córrego pode transbordar`,
    aviso: 'A conta subiu em 2024, mas a Prefeitura não diz se é gente nova ou mapa mais completo.',
    casos: ['seul_cheonggyecheon'],
  },
  risco: { titulo: '3,6 mil pessoas moram em área de risco alto' },
  'rios-escondidos': {
    titulo: (i) => `${i.valor} dos rios e córregos correm debaixo do asfalto`,
    casos: ['seul_cheonggyecheon'],
  },
  nascentes: {
    titulo: () =>
      `${Math.round((100 * agua.nascentes.nota.abaixo) / agua.nascentes.avaliadas)}% das nascentes avaliadas estão abaixo do esperado`,
  },
  arvores: {
    titulo: '20,2% das casas ficam em rua sem árvore',
    juizo: () => doBrasil(20.2, 27.3, 'menos', pct),
  },
  calor: { titulo: (i) => `BH teve ${i.valor} dias de calor forte em ${i.quando}` },

  // IA e trabalho
  desemprego: {
    titulo: (_, j) =>
      j?.tom === 'bom'
        ? 'O desemprego em BH é menor que no Brasil'
        : j?.tom === 'alerta'
          ? 'O desemprego em BH é maior que no Brasil'
          : 'O desemprego em BH é parecido com o do Brasil',
    juizo: () => {
      const bh = numero('desemprego', 'bh');
      return bh && bh.brasil !== null ? doBrasil(bh.valor, bh.brasil, 'menos', pct) : null;
    },
  },
  jovens: {
    titulo: (_, j) =>
      j?.tom === 'bom' ? 'O desemprego dos jovens caiu' : j?.tom === 'ruim' ? 'O desemprego dos jovens subiu' : 'Jovens sem trabalho',
    juizo: (i) => noTempo(anosFirmes(i), 'menos', pct1),
  },
  'empresas-ia': { titulo: '17% das empresas do Brasil já usam IA', juizo: () => semNumeroDeBH },
  'exposto-ia': { titulo: 'A IA pode mudar o trabalho de 29,6% dos trabalhadores do Brasil', juizo: () => semNumeroDeBH },
  vagas: { titulo: 'BH criou 17.648 vagas com carteira em 2026' },
  renda: {
    titulo: (i) => {
      const [h, m] = [rotulo(i, 'Homens, BH'), rotulo(i, 'Mulheres, BH')];
      return h && m ? `Mulheres ganham ${Math.round((100 * m) / h)}% do que ganham os homens` : i.nome;
    },
    juizo: (i) => {
      const [h, m] = [rotulo(i, 'Homens, BH'), rotulo(i, 'Mulheres, BH')];
      return h && m ? daDistancia(m, h, (v) => `R$ ${br(v)}`) : null;
    },
    casos: ['bogota_cuidado', 'marica_mumbuca'],
  },
  informal: {
    titulo: (i) => `${i.valor} trabalham sem carteira ou por conta própria`,
    juizo: (i) => noTempo(anosFirmes(i), 'menos', (v) => `${br(v)}%`),
    casos: ['marica_mumbuca'],
  },
  'empresas-abertas': { titulo: 'BH abriu 29 mil empresas em 2026, até outubro' },
  'abrir-empresa': { titulo: 'Abrir uma empresa leva 8 horas' },
  pib: {
    titulo: 'BH pesa menos na economia do país',
    juizo: () =>
      noTempo([{ ano: 2018, valor: 1.32 }, { ano: 2023, valor: 1.19 }], 'mais', (v) => `${br(v, 2)}% do que o Brasil produz`),
  },

  // Orçamento e gestão
  divida: {
    titulo: (i, j) => (j?.tom === 'bom' ? `BH deve pouco: ${i.valor} por morador` : `BH deve ${i.valor} por morador`),
    juizo: () => {
      const d = contasBH?.divida;
      return d ? daMeta(d.percentual, Math.round(d.limite), 'menos', (v) => `${pct(v)} da receita`, true) : null;
    },
  },
  resultado: {
    titulo: 'Faltaram R$ 108 mi na conta de 2025',
    // A meta aceitava faltar uns R$ 78 milhões, sem juros e previdência; faltaram 273.
    juizo: () => ({ tom: 'alerta', sinal: '!', palavra: 'Fora da meta', porque: 'sem contar juros e previdência, faltaram 3,5 vezes o que a meta aceitava.', nota: '3,5 vezes o aceito' }),
  },
  folha: {
    titulo: () => `De cada R$ 100 que entram, R$ ${br(contasBH?.folha?.percentual ?? 0)} pagam o pessoal`,
    juizo: () => {
      const f = contasBH?.folha;
      return f ? daMeta(f.percentual, f.maximo, 'menos', pct1, true) : null;
    },
  },
  'divida-receita': {
    titulo: 'A dívida cabe com folga na receita',
    juizo: () => {
      const d = contasBH?.divida;
      return d ? daMeta(d.percentual, Math.round(d.limite), 'menos', pct1, true) : null;
    },
  },
  capag: { titulo: 'O Tesouro dá nota B+ para as contas de BH' },
  inflacao: {
    titulo: (i) => `Os preços subiram ${i.valor} em um ano`,
    juizo: () => {
      const n = numero('inflacao', 'bh');
      return n && n.brasil !== null ? doBrasil(n.valor, n.brasil, 'menos', pct1) : null;
    },
  },
  cesta: {
    titulo: 'A cesta básica subiu 26% em um ano',
    juizo: () => {
      const inflacao = inflacaoBH();
      return inflacao ? doPreco(26, inflacao, (v) => pct(Number(v.toFixed(1)))) : null;
    },
    casos: ['bh_seguranca_alimentar'],
  },
  fome: {
    titulo: (i) => `Falta comida na casa de ${i.valor} dos moradores`,
    // Só há dois anos medidos, com amostra pequena: o sinal vem do Brasil, não da mudança.
    juizo: (i) => {
      const [bh, brasil] = [rotulo(i, 'BH'), rotulo(i, 'Brasil')];
      return bh !== undefined && brasil !== undefined ? doBrasil(bh, brasil, 'menos', pct1) : null;
    },
    casos: ['bh_seguranca_alimentar'],
  },
  atraso: { titulo: '61,3% das famílias têm conta atrasada' },
  obra: {
    titulo: (i) => `De cada R$ 100 da prefeitura, só ${i.valor} viram obra`,
    juizo: (i) => {
      const antes = obraAntes();
      const agora = Number(i.valor.replace(/[^\d,]/g, '').replace(',', '.'));
      const ano = contasBH?.orcamento?.ano;
      if (!antes || !ano) return null;
      const j = noTempo([{ ano: ano - 1, valor: antes }, { ano, valor: agora }], 'mais', (v) => `R$ ${br(v, 2)}`);
      return j && { ...j, porque: `até ${contasBH!.orcamento!.mes}, ${j.porque}` };
    },
    casos: ['porto_alegre_op'],
  },
  ranking: {
    titulo: 'BH subiu de 33ª para 14ª no ranking de gestão',
    juizo: () => ({ tom: 'bom', sinal: '↑', palavra: 'Melhorou', porque: 'era a 33ª cidade em 2025 e foi a 14ª em 2026.', nota: 'Em 2025: 33ª' }),
    casos: ['estonia_x_road'],
  },
  selic: { titulo: (i) => `Os juros estão em ${i.valor} ao ano` },
  dolar: { titulo: (i) => `O dólar custa ${i.valor}` },

  // Redes humanas
  telas: { titulo: '28,0% dos adultos passam 3 horas ou mais nas telas' },
  leitura: {
    titulo: '68,6% das crianças leem bem no fim do 2º ano',
    juizo: () => daMeta(68.6, 61.3, 'mais', pct),
    casos: ['sobral_alfabetizacao'],
  },
  ideb: {
    titulo: (_, j) => (j?.tom === 'bom' ? 'A nota das escolas subiu do 6º ao 9º ano' : 'A nota das escolas do 6º ao 9º ano não melhora'),
    juizo: () => {
      const s = daCidade('ideb_finais');
      return s ? noTempo(s.anos.filter((a) => a.ano <= firme(s).ano), 'mais', um) : null;
    },
    casos: ['sobral_alfabetizacao'],
  },
  bebes: {
    titulo: (_, j) =>
      j?.tom === 'bom' ? 'Morrem menos bebês em BH' : j?.tom === 'ruim' ? 'A morte de bebês voltou a subir' : 'A morte de bebês parou de cair',
    juizo: (i) => noTempo(anosFirmes(i), 'menos', (v) => `${um(v)} por mil`),
  },
  cedo: {
    titulo: (_, j) =>
      j?.tom === 'bom' ? 'Menos gente morre antes da hora' : j?.tom === 'ruim' ? 'Mais gente morre antes da hora' : 'As mortes antes da hora pararam de cair',
    juizo: (i) => noTempo(anosFirmes(i), 'menos', (v) => `${br(v)} por 100 mil`),
  },
  espera: {
    titulo: 'Só 59,9% conseguem especialista em até 60 dias',
    juizo: () => daMeta(59.9, 65, 'mais', pct),
  },
  idosos: { titulo: '20,0% dos moradores têm 60 anos ou mais' },
  cultura: { titulo: 'Só 13% foram a um evento no próprio bairro', casos: ['bogota_ciclovia'] },
  'cultura-a-pe': {
    titulo: (i) => {
      const b = i.barras;
      return b?.length
        ? `Cultura perto de casa: ${br(b[0].valor)}% ${na(b[0].rotulo)}, ${br(b[b.length - 1].valor)}% ${na(b[b.length - 1].rotulo)}`
        : i.nome;
    },
    juizo: (i) => (i.barras?.length ? daDistancia(i.barras[i.barras.length - 1].valor, i.barras[0].valor, (v) => `${br(v)}%`) : null),
    casos: ['bogota_ciclovia'],
  },
  sozinho: { titulo: '23,0% das casas têm um morador só', casos: ['bogota_ciclovia'] },
  solidao: { titulo: '36,5% dos brasileiros se sentiram sós', juizo: () => semNumeroDeBH },
  abstencao: { titulo: '23,6% dos eleitores não foram votar' },
};

/** "no Barreiro", "na Pampulha", "em Venda Nova". */
function na(regional: string) {
  if (regional === 'Venda Nova') return `em ${regional}`;
  return `${/^(Barreiro|Hipercentro)$/.test(regional) ? 'no' : 'na'} ${regional}`;
}
function pct1(v: number) {
  return `${br(v, 1)}%`;
}
export function perdaMinima() {
  return Math.round(Math.min(sinisa.bh.perdas as number, sinisa.bh.perdas_sem_importada));
}

const porId = new Map(casos.map((c) => [c.id, c]));
const feitas = new Map<string, Leitura>();
export function lerNumero(i: Indicador): Leitura {
  const pronta = feitas.get(i.id);
  if (pronta) return pronta;
  const r = regras[i.id];
  const juizo = r?.juizo?.(i) ?? null;
  const leitura: Leitura = {
    titulo: (typeof r?.titulo === 'function' ? r.titulo(i, juizo) : r?.titulo) ?? i.nome,
    juizo,
    aviso: r?.aviso,
    casos: (r?.casos ?? []).flatMap((id) => porId.get(id) ?? []),
  };
  feitas.set(i.id, leitura);
  return leitura;
}

/** De quando é o número, em poucas letras; a data completa fica no "?". */
export function dataCurta(quando: string): string {
  if (/sem data/.test(quando)) return 'sem data na fonte';
  if (quando.length <= 26) return quando;
  return quando.match(/\b20\d\d\b/)?.[0] ?? quando;
}

// O veredito de cada épico -------------------------------------------------------------------

/** O tom que cada número precisa ter para a frase valer. */
type Condicao = Record<string, Tom>;
interface Veredito {
  texto: string;
  vale: Condicao;
}
/** Os 5 números que abrem cada épico, e a frase, que só vai ao ar se todos os sinais dela valerem. */
const aberturas: Record<string, { essenciais: string[]; veredito: Veredito }> = {
  direito_a_cidade: {
    essenciais: ['roubos', 'rua', 'uma-hora', 'aluguel', 'mulher'],
    veredito: {
      texto: 'Roubos e assassinatos caíram, mas morar ficou mais caro e há mais gente em situação de rua.',
      vale: { roubos: 'bom', assassinatos: 'bom', aluguel: 'ruim', rua: 'ruim' },
    },
  },
  saneamento_clima: {
    essenciais: ['esgoto', 'agua-perdida', 'reciclagem', 'inundacao', 'esgoto-bacia'],
    veredito: {
      texto: 'O esgoto passou da meta, mas a água se perde no caminho e a reciclagem não sai do lugar.',
      vale: { esgoto: 'bom', 'agua-perdida': 'alerta', reciclagem: 'alerta' },
    },
  },
  ia_trabalho: {
    essenciais: ['desemprego', 'pib', 'renda', 'jovens', 'exposto-ia'],
    veredito: {
      texto: 'O desemprego é menor que no Brasil, mas o que a IA muda em BH ainda não tem número.',
      vale: { desemprego: 'bom', 'exposto-ia': 'neutro' },
    },
  },
  orcamento_gestao: {
    essenciais: ['divida', 'cesta', 'resultado', 'obra', 'atraso'],
    veredito: {
      texto: 'BH deve pouco, mas a conta de 2025 fechou no vermelho e sobra pouco para obra.',
      vale: { divida: 'bom', resultado: 'alerta' },
    },
  },
  redes_humanas: {
    essenciais: ['cedo', 'bebes', 'espera', 'leitura', 'telas'],
    veredito: {
      texto: 'Menos gente morre antes da hora, mas a morte de bebês parou de cair e a fila do especialista é longa.',
      vale: { cedo: 'bom', bebes: 'alerta', espera: 'alerta' },
    },
  },
};

export interface Abertura {
  epico: string;
  nome: string;
  pergunta: string;
  veredito: string;
  /** Os três que resumem: um que vai bem, um que piora e um que preocupa, se houver. */
  sinais: Indicador[];
  essenciais: Indicador[];
  outros: { id: string; nome: string; indicadores: Indicador[] }[];
}

const GRAVIDADE: Tom[] = ['bom', 'ruim', 'alerta'];
export const aberturasDoPainel: Abertura[] = painel.flatMap((p) => {
  const a = aberturas[p.epico];
  if (!a) return [];
  const todos = new Map(p.subtemas.flatMap((s) => s.indicadores).map((i) => [i.id, i]));
  const escolhidos = a.essenciais.flatMap((id) => todos.get(id) ?? []);
  const tom = (id: string) => {
    const i = todos.get(id);
    return i && lerNumero(i).juizo?.tom;
  };
  const sinais: Indicador[] = [];
  for (const t of GRAVIDADE) {
    const i = escolhidos.find((x) => tom(x.id) === t);
    if (i) sinais.push(i);
  }
  // Sem nada piorando (ou melhorando), a vaga fica com o que preocupa.
  for (const i of escolhidos) if (sinais.length < 3 && !sinais.includes(i) && tom(i.id) === 'alerta') sinais.push(i);
  const vale = Object.entries(a.veredito.vale).every(([id, t]) => tom(id) === t);
  const essenciais = [...sinais, ...escolhidos.filter((i) => !sinais.includes(i))];
  return [
    {
      epico: p.epico,
      nome: p.nome,
      pergunta: p.pergunta,
      veredito: vale ? a.veredito.texto : `${sinais.map((i) => lerNumero(i).titulo).join('. ')}.`,
      sinais,
      essenciais,
      outros: p.subtemas
        .map((s) => ({ ...s, indicadores: s.indicadores.filter((i) => !essenciais.includes(i)) }))
        .filter((s) => s.indicadores.length > 0),
    },
  ];
});
export const aberturaDe = (epico: string) => aberturasDoPainel.find((a) => a.epico === epico);

// O que BH está fazendo ----------------------------------------------------------------------

export interface LeiDoSubtema {
  subtema: string;
  lei: Lei;
}
const PAROU = /rejeitad|retirad|vetad|arquivad/i;
/** As leis e projetos de BH mais novos do épico, um por subtema até dar a conta. */
export function leisDeBH(epico: string, quantas = 3, soSubtema?: string): LeiDoSubtema[] {
  const subtemas = epicos.find((e) => e.id === epico)?.subtemas ?? [];
  const leis = radar.leis
    .filter((l) => l.lugar === 'bh' && l.natureza === 'regra' && !PAROU.test(l.situacao ?? ''))
    .sort((a, b) => b.data.localeCompare(a.data));
  const pares = subtemas
    .filter((s) => !soSubtema || s.id === soSubtema)
    .flatMap((s) =>
      leis
        .filter((l) => l.epicos?.some((m) => m.epico === epico && m.subtemas[s.id] !== undefined))
        .map((lei, vez) => ({ subtema: s.nome, lei, vez })),
    )
    .sort((a, b) => a.vez - b.vez || b.lei.data.localeCompare(a.lei.data));
  const vistas = new Set<string>();
  return pares.filter(({ lei }) => !vistas.has(lei.url) && vistas.add(lei.url)).slice(0, quantas);
}
