// Os quadros "Para ver melhor" de cada épico: desenhos que pedem espaço e respondem ao clique
// (docs/ideias/visualizacoes-adicionais.md). Os números do painel continuam nos cartões; aqui
// fica o que um número só não mostra. O desenho de cada um está em components/quadros.
import base from './calor.json';
import mapa from './territorios.json';
import { deCada10 } from './contaDeMetas';
import { diaEAno, radar } from './dados';
import * as plano from './metas';
import { da } from './contaDeOnibus';
import { emDez, mesPorExtenso, SAUDE } from './contaDeReclamacoes';
import * as empregos from './empregos';
import * as escolas from './escolas';
import * as onibus from './onibus';

export interface Quadro {
  id: 'onibus' | 'contagens' | 'calor' | 'divida' | 'cesta' | 'metas' | 'reclamacoes' | 'bebes' | 'escolas' | 'empregos';
  epico: string;
  titulo: string;
  /** O que olhar, em uma ou duas frases. */
  texto: string;
  fontes: { nome: string; url?: string }[];
  /** De quando é o dado, por extenso. */
  quando: string;
  metodo?: string;
}

// Dívida --------------------------------------------------------------------------------------

interface Divida {
  bruta: number;
  liquida: number;
  por_habitante: number;
  partes: { nome: string; valor: number }[];
  ano: number;
  mes: string;
}
export interface ParteDaDivida {
  id: 'bh' | 'mg' | 'br';
  quem: string;
  bruta: number;
  liquida: number;
  /** Na bruta, o pedaço que é dívida com a União e já está na conta dela. */
  repetida: number;
}
const dividas = (['bh', 'mg', 'br'] as const).map(
  (id) => [id, (radar.contas as Record<string, { divida?: Divida }> | undefined)?.[id]?.divida] as const,
);
const QUEM = { bh: 'Prefeitura de BH', mg: 'Governo de Minas', br: 'Governo federal' };

/** A dívida de cada governo por morador; vazio se faltar algum, porque a soma ficaria errada. */
export const divida: ParteDaDivida[] = dividas.every(([, d]) => d)
  ? dividas.map(([id, d]) => {
      const gente = d!.bruta / d!.por_habitante;
      const comAUniao = d!.partes.find((p) => p.nome === 'Dívida renegociada com a União')?.valor ?? 0;
      return {
        id,
        quem: QUEM[id],
        bruta: d!.por_habitante,
        liquida: d!.liquida / gente,
        repetida: comAUniao / gente,
      };
    })
  : [];
const soma = (f: (p: ParteDaDivida) => number) => divida.reduce((s, p) => s + f(p), 0);
/** Sem contar duas vezes. A líquida da União já desconta o que estados e cidades lhe devem. */
export const dividaTotal = { bruta: soma((p) => p.bruta - p.repetida), liquida: soma((p) => p.liquida) };
const dividaDe = dividas[0][1];

// Cesta ---------------------------------------------------------------------------------------

export const cesta = {
  preco: 898.12,
  minimo: 1621,
  /** As horas de um mês cheio com carteira assinada, a conta do Dieese. */
  mes: 220,
  /** Quantas cestas o Dieese conta para dois adultos e duas crianças. */
  familia: 3,
};
/** 121,89 → "121h53": minuto começado não conta, como no Dieese. */
export const horas = (h: number) => {
  const minutos = Math.floor(h * 60);
  return `${Math.floor(minutos / 60)}h${String(minutos % 60).padStart(2, '0')}`;
};
export const rendaMedia = Math.round(
  (radar.numeros ?? []).find((n) => n.indicador === 'renda' && n.lugar === 'bh')?.valor ?? 5537,
);

// Calor ---------------------------------------------------------------------------------------

type Dias = Record<string, Record<string, Record<string, number>>>;
export const diasDeCalor: Dias = { ...(base.dias as Dias), ...(radar.painel?.calor?.dias ?? {}) };
export const anosDeCalor = Object.keys(diasDeCalor).sort().slice(-3);

// Territórios ---------------------------------------------------------------------------------

/** Quantos anos entram em cada média: um território tem poucas centenas de nascimentos por ano. */
export const JANELA = 5;
export const territorios = mapa;
const { anos, bh, territorios: porTerritorio } = mapa.indicadores.bebes as {
  anos: number[];
  bh: (number | null)[];
  territorios: Record<string, (number | null)[]>;
};
const medias = (serie: (number | null)[]) =>
  anos.slice(JANELA - 1).map((_, i) => {
    const pedaco = serie.slice(i, i + JANELA);
    if (pedaco.some((v) => v === null)) return null;
    return Math.round((10 * (pedaco as number[]).reduce((a, b) => a + b, 0)) / JANELA) / 10;
  });
export const bebes = {
  /** [primeiro ano, último ano] de cada média. */
  janelas: anos.slice(JANELA - 1).map((fim, i) => [anos[i], fim] as const),
  bh: medias(bh),
  territorios: Object.fromEntries(Object.entries(porTerritorio).map(([t, s]) => [t, medias(s)])),
  ano: anos.at(-1)!,
  bhNoAno: bh.at(-1)!,
};

// A lista -------------------------------------------------------------------------------------

const br = (v: number, casas = 0) =>
  v.toLocaleString('pt-BR', { minimumFractionDigits: casas, maximumFractionDigits: casas });
const ultimas = Object.values(bebes.territorios)
  .map((s) => s.at(-1))
  .filter((v): v is number => v != null);
const vezes = Math.round(Math.max(...ultimas) / Math.min(...ultimas));

export const reclamacoes = radar.painel?.reclamacoes;

const todos: (Quadro | null)[] = [
  {
    id: 'onibus',
    epico: 'direito_a_cidade',
    titulo: 'Para onde BH vai quando acorda?',
    texto: `Às ${onibus.horaDoPico}, o Centro, a Savassi e o Lourdes têm ${Math.round(onibus.noPico / 1000)} mil pessoas a mais do que de madrugada, só com quem veio de ônibus. Quem sai ${da(onibus.longe.nome)} anda ${onibus.vezes} vezes mais que quem sai ${da(onibus.perto.nome)}.`,
    fontes: [{ nome: 'Prefeitura de BH, matriz de origem e destino', url: onibus.url }],
    quando: diaEAno(onibus.dia),
    metodo:
      'Hexágono cheio ganhou gente desde as 3h; vazado, perdeu. A área é quanta gente. Só viagens com cartão. Conta do Democa.',
  },
  {
    id: 'empregos',
    epico: 'direito_a_cidade',
    titulo: 'Quantos empregos cabem em uma hora?',
    texto: `De transporte público, quem está entre os 10% mais pobres alcança ${Math.round(empregos.maisPobres[0])}% dos empregos de BH em uma hora. Entre os 10% mais ricos, ${Math.round(empregos.maisRicos[0])}%. De carro, todos alcançam praticamente todos.`,
    fontes: [{ nome: 'Ipea, Projeto Acesso a Oportunidades', url: empregos.url }],
    quando: `${empregos.ano}, com moradores e renda do Censo de 2010`,
    metodo:
      'Empregos com carteira assinada dentro de BH, sem o serviço público. Viagem de manhã, com caminhada, espera e baldeação. O preço não entra.',
  },
  {
    id: 'contagens',
    epico: 'direito_a_cidade',
    titulo: 'Quantas pessoas foram assassinadas em BH?',
    texto:
      'Depende de quem conta. Cada ponto é uma morte de 2024, e nenhuma das contas está errada: elas medem coisas diferentes.',
    fontes: [
      { nome: 'Sejusp', url: 'https://www.seguranca.mg.gov.br/index.php/transparencia/dados-abertos' },
      {
        nome: 'Atlas da Violência 2026',
        url: 'https://repositorio.ipea.gov.br/bitstreams/6e855a6f-1a5d-494d-90aa-753862e10369/download',
      },
      {
        nome: 'pesquisa de vitimização da UFMG e da Sejusp',
        url: 'https://www.seguranca.mg.gov.br/images/0_planilhas-e-pdfs/diagnostico%20de%20segurana%20publica/CRISP_pesquisa_vitimizacao_diagnostico_digital.pdf',
      },
    ],
    quando: 'dados de 2024',
    metodo:
      'O Atlas diz que a diferença costuma vir de falha na troca de dados entre saúde e polícia, sem intenção de esconder.',
  },
  {
    id: 'calor',
    epico: 'saneamento_clima',
    titulo: 'Quanto calor faz no seu lado da cidade?',
    texto:
      'Cada quadradinho é um dia, e a cor é a temperatura mais alta dele. A estação do Cercadinho fica quase 350 metros acima da estação da Pampulha.',
    fontes: [{ nome: 'Inmet', url: base.url }],
    quando: `de ${anosDeCalor[0]} a ${anosDeCalor.at(-1)}`,
    metodo: 'O dia só entra se a estação mediu pelo menos 16 horas dele; os que faltam ficam vazios.',
  },
  divida.length === 0
    ? null
    : {
        id: 'divida',
        epico: 'orcamento_gestao',
        titulo: 'Qual é a sua parte da dívida pública?',
        texto:
          'Quem mora em BH divide três dívidas: a da cidade, a do estado e a do país. Cada quadradinho vale R$ 1.000 por pessoa.',
        fontes: [{ nome: 'Siconfi, do Tesouro Nacional', url: 'https://siconfi.tesouro.gov.br' }],
        quando: `${dividaDe!.mes} de ${dividaDe!.ano}`,
        metodo:
          'Bruta é tudo o que se deve; líquida desconta o dinheiro em caixa e o que há a receber. A bruta da União inclui os títulos guardados no Banco Central. Conta do Democa, com a população estimada pelo IBGE.',
      },
  {
    id: 'cesta',
    epico: 'orcamento_gestao',
    titulo: 'Quantas horas de trabalho custa comer?',
    texto: `Cada quadradinho é uma hora de um mês cheio de trabalho. Os pintados pagam a cesta básica de BH, que custa R$ ${br(cesta.preco, 2)}.`,
    fontes: [
      { nome: 'Dieese', url: 'https://www.coreconpr.gov.br/wp-content/uploads/2026/12/nacional.pdf' },
    ],
    quando: 'novembro de 2026',
    metodo:
      'Conta do Dieese: 220 horas por mês, com o salário bruto. Para dois adultos e duas crianças, ele conta três cestas.',
  },
  {
    id: 'metas',
    epico: 'orcamento_gestao',
    titulo: `O que a Prefeitura prometeu para ${plano.ano}, ela entregou?`,
    texto: `De cada 10 metas, ${deCada10(plano.ultimo.placar)} foram cumpridas. Em ${plano.primeiro.ano}, eram ${deCada10(plano.primeiro.placar)}.`,
    fontes: [{ nome: 'Prefeitura de BH, metas do plano plurianual', url: plano.url }],
    quando: `balanços de ${plano.primeiro.ano} a ${plano.ano}`,
    metodo: 'Cumprida é a meta que chegou a pelo menos 95% do previsto. Conta do Democa.',
  },
  !reclamacoes
    ? null
    : {
        id: 'reclamacoes',
        epico: 'orcamento_gestao',
        titulo: 'Do que BH mais reclama?',
        texto: `De cada 10 reclamações à Ouvidoria da Prefeitura, ${emDez(reclamacoes, SAUDE)} são de saúde. Clique num assunto para ver os serviços e os meses. O quadro mostra quem reclama, não o tamanho do problema.`,
        fontes: [{ nome: 'Ouvidoria da Prefeitura de BH, dados abertos', url: reclamacoes.url }],
        quando: `de ${mesPorExtenso(reclamacoes.de)} a ${mesPorExtenso(reclamacoes.ate)}`,
        metodo: `São ${br(reclamacoes.total)} reclamações, sem contar denúncias, elogios e pedidos de orientação. A Prefeitura separa por serviço; os assuntos são do Democa, por palavras no nome do serviço. Consultas, exames e cirurgias ficam juntos porque a Prefeitura mudou a separação em abril de 2026. ${br((100 * reclamacoes.sem_regional) / reclamacoes.total)}% não dizem a regional, e as de ônibus, trânsito e impostos são as que menos dizem: por isso cada regional é comparada só com as que dizem. O Hipercentro entra na Centro-Sul.`,
      },
  {
    id: 'bebes',
    epico: 'redes_humanas',
    titulo: 'Onde um bebê nasce muda a chance de ele viver?',
    texto: `Muda: entre os territórios de BH, a taxa mais alta é ${vezes} vezes a mais baixa. E a da cidade parou de cair há mais de dez anos: em ${bebes.ano}, foi de ${br(bebes.bhNoAno, 1)} por mil. Clique num território para ver a história dele.`,
    fontes: [{ nome: 'Prefeitura de BH, indicadores ODS', url: mapa.url }],
    quando: `de ${anos[0]} a ${bebes.ano}; o último ano é preliminar`,
    metodo: `Mortes antes de 1 ano a cada mil nascidos vivos. Cada valor é a média simples de ${JANELA} anos, em conta do Democa: um território tem poucos nascimentos, e a taxa de um ano só pula demais.`,
  },
  {
    id: 'escolas',
    epico: 'redes_humanas',
    titulo: 'Que escola vai além da renda dos seus alunos?',
    texto: `Entre as estaduais, a renda acompanha cerca de metade da diferença de nota no Enem. Mas ${escolas.surpresas('publica').length} estaduais e ${escolas.surpresas('particular').length} particulares vão bem além do que se espera. Não é um ranking: toque num ponto para ver a escola.`,
    fontes: [{ nome: 'Inep: Enem, nível socioeconômico, Censo Escolar e Saeb', url: escolas.url }],
    quando: `notas de ${escolas.anos.join(' e ')}; renda das estaduais em ${escolas.REDES.publica.renda} e das particulares em ${escolas.REDES.particular.renda}, a última medida`,
    metodo: 'O Enem não foi feito para avaliar escolas, e o Inep desaconselha esse uso. A conta é do Democa e está explicada na página.',
  },
];
export const quadros = todos.filter((q): q is Quadro => q !== null);
export const quadrosDe = (epico: string) => quadros.filter((q) => q.epico === epico);
