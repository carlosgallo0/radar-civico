// "Meu território": os números que existem para cada um dos 40 territórios de BH (e o
// Hipercentro), por épico. Os dados vêm de pipeline/territorios.py; aqui ficam o texto, a ponta
// boa de cada número e o cuidado que ele pede.
import dados from './territorios.json';
import { epicos } from './dados';
import type { Numero, Obras } from './noTerritorio';

export interface NumeroComTexto extends Numero {
  nome: string;
  /** De que é o número, em poucas palavras: vai embaixo do nome. */
  unidade: string;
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
const PASSOS = 'A conta mudou em 2023: não dá para comparar com os anos anteriores.';

const risco = doUltimo('risco');
// Onde não há vila nem favela, "zero em risco" enganaria: o número só olha para elas.
const semFavela = recorte('favelas', 2022).valores;
for (const t of Object.keys(risco.valores)) if (!semFavela[t]) delete risco.valores[t];

const porEpico: Record<string, Omit<NumeroComTexto, 'epico'>[]> = {
  direito_a_cidade: [
    {
      id: 'a_pe',
      nome: 'Serviços públicos a pé',
      unidade: 'das casas, em até 10 minutos',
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
      nome: 'Comércio a pé',
      unidade: 'das casas, em até 10 minutos',
      diz: 'das moradias têm padaria, farmácia, mercado e outros comércios do dia a dia a até 10 minutos a pé',
      casas: 0,
      antesDo: '',
      depoisDo: '%',
      melhor: 'alto',
      cuidado: 'Conta quem tem por perto pelo menos 7 de 11 tipos de comércio.',
      ...PBH,
      ...doUltimo('comercio'),
    },
    {
      id: 'favelas',
      nome: 'Vilas e favelas',
      unidade: 'dos moradores',
      diz: 'dos moradores vivem em vilas, favelas, ocupações ou loteamentos populares',
      casas: 0,
      antesDo: '',
      depoisDo: '%',
      cuidado:
        'O IBGE, que não conta loteamentos e ocupações, chega a 13,3% em BH.',
      ...PBH,
      ...doUltimo('favelas'),
      antes: antes('favelas', 2010),
    },
    {
      id: 'homicidio_jovens',
      nome: 'Jovens assassinados',
      unidade: 'por 100 mil homens, por ano',
      diz: 'por ano a cada 100 mil homens de 15 a 29 anos',
      casas: 0,
      antesDo: '',
      depoisDo: '',
      melhor: 'baixo',
      cuidado: 'Em lugar pequeno, poucos casos mudam muito a taxa. O último ano é preliminar.',
      ...PBH,
      ...cincoAnos('homicidio_jovens'),
      antes: antes('homicidio_jovens', 2010, 2014),
    },
  ],
  saneamento_clima: [
    {
      id: 'esgoto',
      nome: 'Esgoto coletado e tratado',
      unidade: 'dos moradores',
      diz: 'dos moradores têm o esgoto coletado e tratado',
      casas: 0,
      antesDo: '',
      depoisDo: '%',
      melhor: 'alto',
      cuidado: 'É uma estimativa da Prefeitura, a partir das bacias dos córregos.',
      ...PBH,
      ...doUltimo('esgoto'),
      antes: antes('esgoto', 2012),
    },
    {
      id: 'risco',
      nome: 'Risco de deslizamento',
      unidade: 'das construções de vilas',
      diz: 'das construções de vilas e favelas estão em risco alto ou muito alto',
      casas: 1,
      antesDo: '',
      depoisDo: '%',
      melhor: 'baixo',
      cuidado: 'Só olha para vilas e favelas.',
      ...PBH,
      ...risco,
      antes: antes('risco', 2010),
    },
    {
      id: 'dengue',
      nome: 'Dengue em 2024',
      unidade: 'casos por 100 moradores',
      diz: 'casos a cada 100 moradores em 2024, o pior ano em BH desde 2000',
      casas: 1,
      antesDo: '',
      depoisDo: '',
      melhor: 'baixo',
      cuidado: 'Em ano sem epidemia é muito menos: em 2025, foram 68 casos a cada 100 mil moradores em BH.',
      ...PBH,
      quando: '2024',
      ...recorte('dengue', 2024, 2024, 1000),
    },
  ],
  ia_trabalho: [
    {
      id: 'renda',
      nome: 'Renda',
      unidade: 'de quem responde pela casa',
      diz: 'por mês, em média, para quem responde pela casa e tem renda',
      casas: 0,
      antesDo: 'R$ ',
      depoisDo: '',
      cuidado:
        'É de 2022 e soma trabalho, aposentadoria e outras rendas. Poucos muito ricos puxam a média: em BH, metade ganhava até R$ 2.500.',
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
      unidade: 'por mil nascidos',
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
      nome: 'Nota das escolas',
      unidade: 'até o 5º ano, de 0 a 10',
      diz: 'de 0 a 10, no Ideb das escolas municipais',
      casas: 1,
      antesDo: '',
      depoisDo: '',
      melhor: 'alto',
      cuidado: 'Vale onde fica a escola, não onde mora o aluno.',
      ...PBH,
      ...doUltimo('ideb'),
      antes: antes('ideb', 2013),
    },
    {
      id: 'matematica',
      nome: 'Matemática no 9º ano',
      unidade: 'sabem o recomendado',
      diz: 'dos alunos do 9º ano da rede pública sabem o recomendado em matemática',
      casas: 0,
      antesDo: '',
      depoisDo: '%',
      melhor: 'alto',
      cuidado: 'Vale onde fica a escola, não onde mora o aluno.',
      ...PBH,
      ...doUltimo('matematica'),
      antes: antes('matematica', 2016),
    },
    {
      id: 'cultura',
      nome: 'Cultura a pé',
      unidade: 'das casas, em até 10 minutos',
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
/** "Santo Antônio, Santa Lúcia e Luxemburgo": o nome que diz algo a quem mora lá. */
const lista = new Intl.ListFormat('pt-BR');
export const osBairros = (id: string) => lista.format(territorios.find((t) => t.id === id)!.bairros);

const bairros = dados.bairros as Record<string, string[]>;
/** "Centro-Sul 4" é da região Centro-Sul; o Hipercentro também. */
const regiaoDe = (t: { id: string; nome: string }) => (t.id === 'HC1' ? 'Centro-Sul' : t.nome.replace(/ \d$/, ''));
/** A escolha em dois passos: as nove regiões e, em cada uma, os bairros em ordem alfabética. Bairro
    dividido leva ao território onde mora mais gente dele. */
export const regioes = [...new Set(territorios.map(regiaoDe))]
  .sort((a, b) => a.localeCompare(b, 'pt-BR'))
  .map((nome) => {
    const daqui = territorios.filter((t) => regiaoDe(t) === nome).map((t) => t.id);
    return {
      nome,
      territorios: daqui,
      bairros: Object.entries(bairros)
        .flatMap(([b, ids]) => {
          const aqui = ids.filter((t) => daqui.includes(t));
          return aqui.length ? [{ nome: b, territorio: aqui[0] }] : [];
        })
        .sort((a, b) => a.nome.localeCompare(b.nome, 'pt-BR')),
    };
  });
export const desenho = { largura: dados.largura, altura: dados.altura };

const curto = (v: number) => Math.round(v * 100) / 100;
const enxugar = (valores: Record<string, number>) =>
  Object.fromEntries(Object.entries(valores).map(([t, v]) => [t, curto(v)]));
/** O que o navegador precisa para trocar de território (pages/meu-territorio.astro). */
export const paraONavegador = {
  territorios: Object.fromEntries(
    territorios.map((t) => [t.id, { nome: t.nome, bairros: t.bairros, moradores: t.moradores }]),
  ),
  /** Só os bairros divididos: o site oferece o outro pedaço. */
  divididos: Object.fromEntries(Object.entries(bairros).filter(([, ids]) => ids.length > 1)),
  regioes,
  numeros: numeros.map(({ id, epico, casas, antesDo, depoisDo, melhor, bh, valores, antes: a, nome }) => ({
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
  })),
  obras: { bh: obras.bh, territorios: obras.territorios },
};
