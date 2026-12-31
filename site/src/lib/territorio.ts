// "Meu território": os números que existem para cada um dos 40 territórios de BH (e o
// Hipercentro), por épico. Os dados vêm de pipeline/territorios.py; aqui ficam o texto, a ponta
// boa de cada número e o cuidado que ele pede.
import dados from './territorios.json';
import { epicos } from './dados';
import type { Numero, Obras } from './noTerritorio';

export interface NumeroComTexto extends Numero {
  nome: string;
  /** Vem depois do valor, sem dizer o lugar. */
  diz: string;
  quando: string;
  fonte: string;
  url: string;
  cuidado?: string;
}
type Serie = { anos: number[]; bh: (number | null)[]; territorios: Record<string, (number | null)[]> };
const series = dados.indicadores as Record<string, Serie>;
const PBH = { fonte: 'Prefeitura de BH, indicadores ODS', url: dados.url };

/** A média de `anos` de `de` a `ate` (um ano só é ele mesmo); sem um deles, o território fica fora. */
function recorte(id: string, de: number, ate = de, escala = 1) {
  const s = series[id];
  const quais = s.anos.flatMap((a, i) => (a >= de && a <= ate ? [i] : []));
  const media = (linha: (number | null)[]) => {
    const v = quais.map((i) => linha[i]);
    if (!v.length || v.some((x) => x == null)) return undefined;
    return (v as number[]).reduce((a, b) => a + b, 0) / v.length / escala;
  };
  const valores: Record<string, number> = {};
  for (const [t, linha] of Object.entries(s.territorios)) {
    const v = media(linha);
    if (v !== undefined) valores[t] = v;
  }
  return { bh: media(s.bh)!, valores };
}
const ultimo = (id: string) => series[id].anos.at(-1)!;
const doUltimo = (id: string) => ({ quando: String(ultimo(id)), ...recorte(id, ultimo(id)) });
/** Os cinco anos mais novos: em território pequeno, poucos casos fazem a taxa de um ano pular. */
const cincoAnos = (id: string) => ({
  quando: `média de ${ultimo(id) - 4} a ${ultimo(id)}`,
  ...recorte(id, ultimo(id) - 4, ultimo(id)),
});
const antes = (id: string, de: number, ate = de) => ({
  quando: ate === de ? `Em ${de}` : `De ${de} a ${ate}`,
  ...recorte(id, de, ate),
});
const PASSOS = 'Em 2023, a conta passou a supor um passo mais lento: não dá para comparar com os anos anteriores.';

const risco = doUltimo('risco');
// Onde não há vila nem favela, "zero em risco" enganaria: o número só olha para elas.
const semFavela = recorte('favelas', 2022).valores;
for (const t of Object.keys(risco.valores)) if (!semFavela[t]) delete risco.valores[t];

const porEpico: Record<string, Omit<NumeroComTexto, 'epico'>[]> = {
  direito_a_cidade: [
    {
      id: 'a_pe',
      nome: 'Tudo a 10 minutos a pé',
      diz: 'das moradias têm posto de saúde, creche, escola e esporte a até 10 minutos a pé',
      casas: 0,
      antesDo: '',
      depoisDo: '%',
      melhor: 'alto',
      cuidado: PASSOS,
      ...PBH,
      ...doUltimo('a_pe'),
    },
    {
      id: 'comercio',
      nome: 'Comércio a 10 minutos a pé',
      diz: 'das moradias têm padaria, farmácia, mercado e outros comércios do dia a dia a até 10 minutos a pé',
      casas: 0,
      antesDo: '',
      depoisDo: '%',
      melhor: 'alto',
      cuidado: 'Conta quem tem por perto pelo menos 7 de 11 tipos de comércio. A lista vem do cadastro de empresas.',
      ...PBH,
      ...doUltimo('comercio'),
    },
    {
      id: 'favelas',
      nome: 'Vilas, favelas e loteamentos',
      diz: 'dos moradores vivem em vilas, favelas, ocupações ou loteamentos populares',
      casas: 0,
      antesDo: '',
      depoisDo: '%',
      cuidado:
        'A conta da Prefeitura é mais larga que a do IBGE (13,3% em BH), porque inclui loteamentos e ocupações. Favela não é sinônimo de moradia ruim.',
      ...PBH,
      ...doUltimo('favelas'),
      antes: antes('favelas', 2010),
    },
    {
      id: 'homicidio_jovens',
      nome: 'Homens jovens assassinados',
      diz: 'por ano a cada 100 mil homens de 15 a 29 anos',
      casas: 0,
      antesDo: '',
      depoisDo: '',
      melhor: 'baixo',
      cuidado: 'Em território pequeno, poucos casos mudam muito a taxa. O último ano é preliminar.',
      ...PBH,
      ...cincoAnos('homicidio_jovens'),
      antes: antes('homicidio_jovens', 2010, 2014),
    },
  ],
  saneamento_clima: [
    {
      id: 'esgoto',
      nome: 'Esgoto coletado e tratado',
      diz: 'dos moradores têm o esgoto coletado e tratado',
      casas: 0,
      antesDo: '',
      depoisDo: '%',
      melhor: 'alto',
      cuidado: 'Estimativa da Prefeitura, feita por bacia de córrego e depois dividida por território.',
      ...PBH,
      ...doUltimo('esgoto'),
      antes: antes('esgoto', 2012),
    },
    {
      id: 'risco',
      nome: 'Risco de deslizamento',
      diz: 'das construções de vilas e favelas estão em risco alto ou muito alto',
      casas: 1,
      antesDo: '',
      depoisDo: '%',
      melhor: 'baixo',
      cuidado: 'Só olha para vilas e favelas. Onde não há nenhuma, fica sem dado.',
      ...PBH,
      ...risco,
      antes: antes('risco', 2010),
    },
    {
      id: 'dengue',
      nome: 'Dengue na epidemia de 2024',
      diz: 'casos a cada 100 moradores em 2024, o pior ano em BH desde 2000',
      casas: 1,
      antesDo: '',
      depoisDo: '',
      melhor: 'baixo',
      cuidado: 'Em ano sem epidemia é muito menos: em 2025, foram 68 casos a cada 100 mil moradores na cidade.',
      ...PBH,
      quando: '2024',
      ...recorte('dengue', 2024, 2024, 1000),
    },
  ],
  ia_trabalho: [
    {
      id: 'renda',
      nome: 'Renda de quem responde pela casa',
      diz: 'por mês, em média, para quem responde pela casa e tem renda',
      casas: 0,
      antesDo: 'R$ ',
      depoisDo: '',
      cuidado:
        'Valor de 2022, sem corrigir a inflação. Soma trabalho, aposentadoria e outras rendas. A média sobe com poucos muito ricos: em BH, metade ganhava até R$ 2.500.',
      fonte: 'IBGE, Censo 2022',
      url: 'https://ftp.ibge.gov.br/Censos/Censo_Demografico_2022/Agregados_por_Setores_Censitarios_Rendimento_do_Responsavel/',
      ...doUltimo('renda'),
      quando: '2022; a soma por território é conta do Democa',
    },
  ],
  redes_humanas: [
    {
      id: 'bebes',
      nome: 'Mortes de bebês',
      diz: 'mortes antes de 1 ano a cada mil nascidos vivos',
      casas: 1,
      antesDo: '',
      depoisDo: '',
      melhor: 'baixo',
      cuidado: 'São poucos nascimentos por território. O último ano é preliminar.',
      ...PBH,
      ...cincoAnos('bebes'),
      antes: antes('bebes', 2002, 2006),
    },
    {
      id: 'ideb',
      nome: 'Nota das escolas, até o 5º ano',
      diz: 'de 0 a 10, no Ideb das escolas municipais',
      casas: 1,
      antesDo: '',
      depoisDo: '',
      melhor: 'alto',
      cuidado: 'Conta onde fica a escola, e não onde mora o aluno. O Ideb de 2025 ainda não saiu por território.',
      ...PBH,
      ...doUltimo('ideb'),
      antes: antes('ideb', 2013),
    },
    {
      id: 'matematica',
      nome: 'Matemática no 9º ano',
      diz: 'dos alunos do 9º ano da rede pública sabem o recomendado em matemática',
      casas: 0,
      antesDo: '',
      depoisDo: '%',
      melhor: 'alto',
      cuidado: 'Conta onde fica a escola, e não onde mora o aluno. Prova do estado (Simave).',
      ...PBH,
      ...doUltimo('matematica'),
      antes: antes('matematica', 2016),
    },
    {
      id: 'cultura',
      nome: 'Cultura a 10 minutos a pé',
      diz: 'das moradias têm biblioteca, centro cultural ou outro espaço de graça a até 10 minutos a pé',
      casas: 0,
      antesDo: '',
      depoisDo: '%',
      melhor: 'alto',
      cuidado: PASSOS,
      ...PBH,
      ...doUltimo('cultura'),
    },
  ],
};

export const numerosDe = (epico: string): NumeroComTexto[] => (porEpico[epico] ?? []).map((n) => ({ ...n, epico }));
export const numeros = epicos.flatMap((e) => numerosDe(e.id));
export const obras = {
  ...(dados.obras as Obras),
  epico: 'orcamento_gestao',
  fonte: 'Prefeitura de BH, BHMap',
  url: 'https://bhmap.pbh.gov.br',
  quando: dados.extraido_em,
};
export const territorios = dados.territorios;
export const nomes = Object.fromEntries(territorios.map((t) => [t.id, t.nome]));
export const comBairros = (id: string) => {
  const t = territorios.find((x) => x.id === id)!;
  return `${t.nome} (${t.bairros[0]})`;
};
export const desenho = { largura: dados.largura, altura: dados.altura };

const curto = (v: number) => Math.round(v * 100) / 100;
const enxugar = (valores: Record<string, number>) =>
  Object.fromEntries(Object.entries(valores).map(([t, v]) => [t, curto(v)]));
/** O que o navegador precisa para trocar de território (components/territorio/Escolha.astro). */
export const paraONavegador = {
  territorios: Object.fromEntries(
    territorios.map((t) => [t.id, { nome: t.nome, bairros: t.bairros, moradores: t.moradores }]),
  ),
  bairros: dados.bairros as Record<string, string[]>,
  numeros: numeros.map(({ id, epico, casas, antesDo, depoisDo, melhor, bh, valores, antes: a, nome, diz }) => ({
    id,
    epico,
    casas,
    antesDo,
    depoisDo,
    melhor,
    bh: curto(bh),
    valores: enxugar(valores),
    antes: a && { quando: a.quando, bh: curto(a.bh), valores: enxugar(a.valores) },
    nome,
    diz,
  })),
  obras: { bh: obras.bh, territorios: obras.territorios },
};
