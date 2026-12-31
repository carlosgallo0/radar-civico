// Filtros da página: quase tudo já vem pronto no HTML; aqui se esconde ou se mostra.
import {
  acender, daquiA, diaDe, diasDoCalendario, diasEntre, montarCalendario, pintarCalendario, semanaDe,
} from './calendario';
import type { Imagem } from '../lib/fotos';
import { comTransicao, escala, marcar, naPagina, pegar, todos } from './dom';
import { agruparLeis } from './leis';

const normalizar = (texto: string) =>
  texto
    .normalize('NFD')
    .replace(/\p{Diacritic}/gu, '')
    .toLowerCase();

const busca = pegar<HTMLInputElement>('#busca');
const fonte = pegar<HTMLSelectElement>('#fonte');
const periodo = pegar<HTMLSelectElement>('#periodo');
const casaLegislativa = pegar<HTMLSelectElement>('#casa-legislativa');
const autores = todos<HTMLSelectElement>('[data-autor]');
const gratis = pegar<HTMLInputElement>('#gratis');
/** O mesmo "Só grátis", na tira que acompanha a rolagem. */
const copiasDoGratis = todos<HTMLInputElement>('[data-gratis-copia]');
const soPortugues = pegar<HTMLInputElement>('#so-portugues');
const soBrasileiros = document.querySelector<HTMLInputElement>('#so-brasileiros');
const deLimpar = pegar<HTMLButtonElement>('[data-limpar]');
/** Quantos filtros há agora. */
let quantosFiltros = 0;
const caixaDosTemas = pegar('#temas');
const deNatureza = todos<HTMLElement>('button[data-natureza]');
const SEMANA = 168;
/** Quanto há em cada faixa e lugar, sem filtro nenhum. */
const matriz: Record<string, Record<string, number>> = JSON.parse(pegar('.faixas').dataset.matriz!);
/** "Últimas 24 horas" contam da hora em que as notícias foram lidas, como no Em alta. */
const lidasEm = Number(pegar('.faixas').dataset.atualizado);

/** Onde o mapa das casas começa: as regiões de perto da maior parte das casas. */
const CENTRO = ['Hipercentro', 'Centro-Sul'];

/** O que está escolhido, fora o que já mora nos campos da página. */
const escolha = {
  onde: 'bh',
  natureza: 'regra',
  temaDaLei: '',
  categoria: '',
  grupo: '',
  casa: '',
  /** As regionais da prefeitura no mapa das casas, somadas: "Pampulha", "Centro-Sul"… Vazio é a BH toda. */
  regioes: CENTRO,
  /** De início elas só aproximam o mapa; escolhidas pela pessoa, filtram também a agenda. */
  regioesFiltram: false,
  /** Gênero dos filmes, com o tipo Cinema escolhido: "Drama", "Documentário"… */
  genero: '',
  /** '', 'hoje', 'amanha', 'fds', '7' ou um dia, como "2026-12-11". */
  quando: '',
  /** '', 'manha', 'tarde' ou 'noite'. */
  periodo: '',
  temaDaNoticia: {} as Record<string, string>,
  /** O épico do chapéu, que vale para a página toda, e o subtema dentro dele. */
  epico: '',
  subtema: '',
  /** Na faixa filtrada por épico: '' (o que tem épico) ou um grupo recolhido, como "_outros". */
  recolhido: {} as Record<string, string>,
  /** Assuntos do Em alta (com Ctrl, mais de um): as notícias em que algum deles foi contado,
   * pela posição (data-n). O filtro soma: passa o que tem um ou outro. */
  assunto: null as { termos: string[]; onde: string; noticias: Set<string> } | null,
};

const criarEntrada = (el: HTMLElement) => ({
  el,
  // A legenda da foto não entra na busca: a foto muda de notícia.
  texto: normalizar([...el.children].filter((f) => !f.matches('.foto')).map((f) => f.textContent).join(' ')),
  temas: (el.dataset.temas ?? '').split('|').filter(Boolean),
});
type Entrada = ReturnType<typeof criarEntrada>;

const listas = todos('[data-lista]').map((el) => ({
  el,
  passo: Number(el.dataset.mostrar),
  limite: Number(el.dataset.mostrar),
  itens: todos('[data-item]', el).map(criarEntrada),
  foto: el.querySelector<HTMLElement>('.foto'),
}));
/** Com espaço, a agenda rola dentro da própria coluna e dispensa os botões. */
const cabeRolagem = matchMedia('(min-width: 700px)');
const recolhidos = new Set(todos('[data-tema-botao][data-recolhido]').map((b) => b.dataset.temaBotao));

/** Primeiro e último dia escolhidos na agenda. */
function intervalo(quando = escolha.quando): [string, string] {
  const hoje = diaDe(new Date());
  if (quando === 'hoje') return [hoje, hoje];
  if (quando === 'amanha') return [daquiA(1), daquiA(1)];
  if (quando === '7') return [hoje, daquiA(6)];
  if (quando === 'fds') {
    // De sexta a domingo; se já é fim de semana, do dia de hoje em diante.
    const domingo = (7 - semanaDe(hoje)) % 7;
    return [daquiA(Math.max(0, domingo - 2)), daquiA(domingo)];
  }
  return quando ? [quando, quando] : [hoje, '9999'];
}

const tipos: Record<string, (el: HTMLElement) => boolean> = {
  lei: ({ dataset: d }) =>
    passaLei(d) && passaEpico(d) && (!escolha.natureza || d.natureza === escolha.natureza),

  filme: (el) => passaFilmeEm(el),

  evento: (el) => passaEvento(el) && noIntervalo(el.dataset, intervalo(), !!escolha.quando),

  noticia: (el) => {
    const { dataset: d } = el;
    if (!passaNoticia(el) || !passaEpico(d)) return false;
    // Com um épico escolhido, o recolhido que o cita também entra: o alerta de chuva é Clima.
    if (d.grupo) {
      const recolhido = escolha.recolhido[d.eixo!] ?? '';
      if (recolhido) return d.grupo === recolhido.slice(1);
      return !!escolha.epico || d.grupo === 'epico';
    }
    const tema = escolha.temaDaNoticia[d.eixo!] ?? '';
    return tema ? d.tema === tema : !!escolha.epico || !recolhidos.has(d.tema);
  },
};

const deAutor = () => autores.find((s) => s.dataset.onde === escolha.onde)?.value ?? '';

const passaLei = (d: DOMStringMap) =>
  d.lugar === escolha.onde &&
  // As leis passam pelas duas casas: só os projetos têm uma.
  (!casaLegislativa.value || !d.casaLegislativa || d.casaLegislativa === casaLegislativa.value) &&
  (!deAutor() || d.autores!.split('|').includes(deAutor()));

/** Uma temporada de quinta a segunda não acontece na terça. */
const aconteceEm = ({ inicio, fim, dias }: DOMStringMap, dia: string) =>
  inicio! <= dia && fim! >= dia && (!dias || dias.includes(String(semanaDe(dia))));

/** Sem data conhecida, só aparece quando não se escolhe um dia. */
function noIntervalo(d: DOMStringMap, [de, ate]: [string, string], diaEscolhido: boolean) {
  if (!d.fim) return !diaEscolhido;
  if (d.fim < de || d.inicio! > ate) return false;
  return !diaEscolhido || !d.dias || diasEntre(de, ate).some((dia) => aconteceEm(d, dia));
}

/** A regional de cada casa vem do mapa das casas (gaveta Casas). */
const regiaoDaCasa = new Map(
  todos('.mapa-casas .casa').map((c) => [c.dataset.casa!, c.dataset.regional ?? ''] as const),
);
/** O "a pé de" é uma região feita de casas: as que ficam a 15 minutos a pé do ponto escolhido
 * (scripts/mapa-casas.ts). Entra no lugar das regiões e segue o mesmo caminho: o chip, a agenda, as
 * contas e o mapa. */
export const PERTO = 'perto:';
let casasPerto = new Set<string>();
const nasRegioes = (casa = '', regioes: string[]) =>
  regioes.length === 0 ||
  regioes.some((r) => (r.startsWith(PERTO) ? casasPerto.has(casa) : r === regiaoDaCasa.get(casa)));
/** As regiões que filtram a agenda: as que a pessoa escolheu. */
const regioesDaAgenda = () => (escolha.regioesFiltram ? escolha.regioes : []);

/** O mapa das casas pergunta sem a casa e as regiões escolhidas: as outras não apagam por isso. */
const passaEvento = ({ dataset: d }: HTMLElement, casa = escolha.casa, regioes = regioesDaAgenda()) =>
  (!escolha.categoria || d.categoria === escolha.categoria) &&
  (!escolha.grupo || d.grupo === escolha.grupo) &&
  (!casa || d.casa === casa) &&
  nasRegioes(d.casa, regioes) &&
  (!escolha.periodo || d.periodo === escolha.periodo) &&
  (!gratis.checked || !!d.gratis) &&
  (d.categoria !== 'cinema' || passaFilme(d));

const passaFilmeEm = ({ dataset: d }: HTMLElement, casa = escolha.casa, regioes = regioesDaAgenda()) =>
  (!escolha.categoria || escolha.categoria === 'cinema') &&
  !gratis.checked &&
  (!escolha.grupo || escolha.grupo === 'cinemas') &&
  (!casa || d.casas!.split('|').includes(casa)) &&
  (regioes.length === 0 || d.casas!.split('|').some((c) => nasRegioes(c, regioes))) &&
  passaFilme(d) &&
  d.estreia! <= intervalo()[1];

/** Gênero e origem valem para os filmes e para as sessões de cinema. */
const passaFilme = (d: DOMStringMap) =>
  (!escolha.genero || (d.generos ?? '').split('|').includes(escolha.genero)) &&
  (!soBrasileiros?.checked || !!d.brasileiro);

const passaNoticia = ({ dataset: d }: HTMLElement) =>
  d.lugar === escolha.onde &&
  (!soPortugues.checked || d.idioma === 'pt') &&
  // Um grupo de fontes vem como "uma|outra"; a notícia repetida traz os veículos como "uma outra".
  (!fonte.value || fonte.value.split('|').some((f) => d.fonte!.split(' ').includes(f))) &&
  Number(d.ms) > lidasEm - Number(periodo.value) * 3_600_000;

/** Quantos itens cada lista achou na última vez, pelo id: "lista-politica". */
export const achadosPorLista: Record<string, number> = {};
/** Quem quer saber quando o filtro muda; o Em alta, por exemplo. */
export const aoFiltrar: (() => void)[] = [];

/** Assuntos escolhidos no Em alta: nas notícias, as que eles contaram; no resto, algum termo no texto. */
function passaAssunto({ el, texto }: Entrada) {
  const { assunto } = escolha;
  if (!assunto) return true;
  if (el.dataset.item === 'noticia') return assunto.noticias.has(el.dataset.n!);
  return assunto.termos.some((t) => texto.includes(normalizar(t)));
}

/** Escolhe assuntos do Em alta, ou nenhum, e redesenha. */
export function escolherAssunto(assunto: typeof escolha.assunto) {
  escolha.assunto = assunto;
  recomecar({ animar: false });
}
export const assuntoEscolhido = () => escolha.assunto;

const tem = (lista: string | undefined, id: string) => (lista ?? '').split('|').includes(id);

/** O épico do chapéu, e o subtema dentro dele, valem para notícias e leis de todas as faixas. */
const passaEpico = (d: DOMStringMap) =>
  !escolha.epico ||
  (tem(d.epicos, escolha.epico) && (!escolha.subtema || tem(d.subtemas, escolha.subtema)));

// As cópias (os cartões da visão por épico repetem as leis) não contam duas vezes.
const doTipo = (tipo: string) =>
  listas
    .flatMap((l) => l.itens)
    .filter((i) => i.el.dataset.item === tipo && i.el.dataset.copia === undefined);

/** Evento de hoje que já começou: sai das listas e das contas. */
const comecou = ({ el }: Entrada) => el.classList.contains('comecou');

export function aplicar() {
  const termos = normalizar(busca.value).split(/\s+/).filter(Boolean);
  const temPalavras = (i: Entrada) => termos.every((t) => i.texto.includes(t)) && passaAssunto(i);

  for (const lista of listas) {
    const achados = lista.itens.filter(
      (i) =>
        temPalavras(i) &&
        tipos[i.el.dataset.item!](i.el) &&
        (!escolha.temaDaLei || i.el.dataset.item !== 'lei' || i.temas.includes(escolha.temaDaLei)),
    );
    // O que já começou hoje sai da lista.
    const visiveis = achados.filter((i) => !comecou(i));
    // "sempre": rola até no celular (as leis), em vez dos botões de mostrar mais.
    const rola =
      lista.el.dataset.rolagem === 'sempre' || (cabeRolagem.matches && lista.el.dataset.rolagem !== undefined);
    const limite = rola ? Infinity : lista.limite;
    const mostrados = new Set(visiveis.slice(0, limite));
    for (const i of lista.itens) {
      i.el.hidden = !mostrados.has(i);
      i.el.classList.toggle('primeira', i === visiveis[0]);
    }
    if (lista.foto) porFoto(lista.foto, visiveis[0]?.el);
    if (lista.el.dataset.agrupar !== undefined) rotular(visiveis.filter((i) => mostrados.has(i)));
    const vazio = pegar('[data-vazio]', lista.el);
    vazio.hidden = visiveis.length > 0;
    // Lista vazia com programas que já começaram não é falta de programa.
    vazio.textContent =
      achados.length > 0 ? 'O que havia para hoje já começou.' : 'Nada por aqui com esses filtros.';
    pegar('[data-mais]', lista.el).hidden = visiveis.length <= limite;
    pegar('[data-menos]', lista.el).hidden =
      rola || lista.limite <= lista.passo || visiveis.length <= lista.passo;
    for (const c of todos(`[data-conta="${lista.el.id}"]`)) c.textContent = String(visiveis.length);
    achadosPorLista[lista.el.id] = visiveis.length;
  }
  agruparLeis();
  const quantosGratis = String(
    doTipo('evento').filter((i) => i.el.dataset.gratis && !comecou(i) && temPalavras(i) && tipos.evento(i.el))
      .length,
  );
  for (const conta of todos('[data-conta-gratis]')) conta.textContent = quantosGratis;
  for (const copia of copiasDoGratis) copia.checked = gratis.checked;
  contarDias(temPalavras);
  // Só o tipo escolhido mostra a conta; o que se fecha guarda a dele enquanto encolhe.
  for (const contaDoTipo of todos('[data-categoria-botao][aria-pressed="true"] [data-categoria-conta]')) {
    contaDoTipo.textContent = String(
      listas
        .filter((l) => ['evento', 'filme'].includes(l.itens[0]?.el.dataset.item ?? ''))
        .reduce((soma, l) => soma + achadosPorLista[l.el.id], 0),
    );
  }
  for (const el of todos('[data-onde]')) {
    el.hidden = !el.dataset.onde!.split(' ').includes(escolha.onde);
  }

  desenharTemas(doTipo('lei').filter((i) => temPalavras(i) && tipos.lei(i.el)));
  contarNaturezas(doTipo('lei').filter((i) => temPalavras(i) && passaLei(i.el.dataset)));
  contarTemasDasNoticias(doTipo('noticia').filter((i) => temPalavras(i) && passaNoticia(i.el)));
  contarEpicos(
    doTipo('noticia').filter((i) => temPalavras(i) && passaNoticia(i.el)),
    doTipo('lei').filter(
      (i) => temPalavras(i) && passaLei(i.el.dataset) && i.el.dataset.natureza === 'regra',
    ),
  );
  desenharCalendario(doTipo('evento').filter((i) => temPalavras(i) && passaEvento(i.el)));
  pintarMapa(temPalavras, termos.length > 0);

  quantosFiltros = [
    busca.value, fonte.value, deAutor(), casaLegislativa.value, escolha.casa || escolha.grupo,
    regioesDaAgenda().length,
    gratis.checked, escolha.genero, soBrasileiros?.checked, soPortugues.checked, escolha.periodo,
    escolha.assunto, Number(periodo.value) !== SEMANA, escolha.temaDaLei, escolha.categoria,
    escolha.quando, escolha.natureza !== 'regra', escolha.epico, escolha.subtema,
    ...Object.values(escolha.temaDaNoticia), ...Object.values(escolha.recolhido),
  ].filter(Boolean).length;
  deLimpar.hidden = quantosFiltros === 0;
  deLimpar.title = quantosFiltros === 1 ? 'Tirar o filtro' : `Tirar os ${quantosFiltros} filtros`;
  pegar('[data-limpar-conta]', deLimpar).textContent = String(quantosFiltros);
  // O botão dos filtros das notícias diz o período; um ponto avisa que há fonte ou idioma escolhido.
  pegar('[data-periodo-nome]').textContent = periodo.selectedOptions[0].textContent;
  pegar('.mais-filtros').toggleAttribute('data-ativo', !!fonte.value || soPortugues.checked);
  // Com algum filtro, a lombada de cada faixa diz quanto ela mostra; sem filtro, o total dela.
  for (const secao of todos('.eixo')) {
    const filtrado = listas
      .filter((l) => secao.contains(l.el) && !l.el.closest('[data-onde][hidden]'))
      .reduce((soma, l) => soma + achadosPorLista[l.el.id], 0);
    pegar('[data-total]', secao).textContent = String(
      quantosFiltros === 0 ? matriz[secao.dataset.eixo!][escolha.onde] : filtrado,
    );
  }
  for (const avisar of aoFiltrar) avisar();
}

// Casas: o mapa -------------------------------------------------------------------

const marcasDoMapa = todos('.mapa-casas .casa');
const guiasDoMapa = new Map(todos('.mapa-casas [data-guia-de]').map((g) => [g.dataset.guiaDe!, g]));
/** O que cada casa tem com os filtros de agora, sem a casa e a região escolhidas, para o painel. */
const programasPorCasa = new Map<string, HTMLElement[]>();
export const programasDaCasa = (casa: string) => programasPorCasa.get(casa) ?? [];
export const casaDoMapa = () => escolha.casa;
export const regioesEscolhidas = () => escolha.regioes;
export const quandoEscolhido = () => escolha.quando;

/** Os sete dias da régua da semana embaixo do mapa, de hoje em diante. */
export const diasDaSemana = () => Array.from({ length: 7 }, (_, i) => daquiA(i));
/** O dia do anel: o escolhido na agenda, se for um dia só; senão, hoje. */
export function diaDoAnel() {
  const { quando } = escolha;
  return /^\d{4}-\d\d-\d\d$/.test(quando) ? quando : diaDe(new Date());
}
/** O anel e a régua contam o que tem dia: a exposição aberta todo dia só conta no dia em que abre,
 * e o que o calendário não pinta (em cartaz sem os dias) não conta. */
const temProgramaEm = (d: DOMStringMap, dia: string) =>
  !!d.inicio && (d.categoria !== 'exposicoes' || d.inicio === dia) && noIntervalo(d, [dia, dia], true);

/** Cada casa do mapa com quanto tem com os filtros de agora (fora a casa e as regiões escolhidas, que
 * não apagam as outras por si) e quanto disso tem dia marcado no dia do anel (hoje, ou o dia
 * escolhido). Sem nada, ou fora da região, a casa apaga; com algo no dia, ganha o anel. A régua da
 * semana conta cada um dos sete dias com os mesmos filtros, fora o do dia. As contas vão para o mapa
 * (data-*), que escreve o resto. */
function pintarMapa(temPalavras: (i: Entrada) => boolean, comBusca: boolean) {
  if (marcasDoMapa.length === 0) return;
  const anel = diaDoAnel();
  const semana = diasDaSemana();
  const hoje = semana[0];
  const passa = new Map<string, number>();
  const deHoje = new Map<string, number>();
  const gratisDaCasa = new Map<string, number>();
  const porDia = semana.map(() => new Map<string, number>());
  const somar = (conta: Map<string, number>, casa: string) => conta.set(casa, (conta.get(casa) ?? 0) + 1);
  programasPorCasa.clear();
  for (const i of doTipo('evento')) {
    const { casa } = i.el.dataset;
    if (!casa || !temPalavras(i) || !passaEvento(i.el, '', [])) continue;
    if (noIntervalo(i.el.dataset, intervalo(), !!escolha.quando)) {
      somar(passa, casa);
      if (i.el.dataset.gratis) somar(gratisDaCasa, casa);
      programasPorCasa.set(casa, [...(programasPorCasa.get(casa) ?? []), i.el]);
    }
    const d = i.el.dataset;
    // Hoje, o que já começou não conta para o anel nem para a régua.
    const jaComecou = comecou(i);
    if (temProgramaEm(d, anel) && !(anel === hoje && jaComecou)) somar(deHoje, casa);
    semana.forEach((dia, k) => temProgramaEm(d, dia) && !(k === 0 && jaComecou) && somar(porDia[k], casa));
  }
  // Os filmes das salas de rua contam para acender, não para o anel: em cartaz não diz o dia.
  for (const i of doTipo('filme')) {
    if (!temPalavras(i) || !passaFilmeEm(i.el, '', [])) continue;
    for (const casa of i.el.dataset.casas!.split('|')) somar(passa, casa);
  }
  // As que só têm o link da programação apagam com qualquer filtro que não seja o grupo delas.
  const agendaToda =
    !comBusca && !escolha.assunto && !escolha.categoria && !escolha.quando && !escolha.periodo &&
    !gratis.checked && !escolha.genero && !soBrasileiros?.checked;
  const porRegiao: Record<string, number> = {};
  // Para o calor: programas e grátis de cada regional, nestes filtros, com a cidade toda.
  const calor: Record<string, [number, number]> = {};
  let acesas = 0;
  let comHoje = 0;
  const casasPorDia = semana.map(() => 0);
  for (const marca of marcasDoMapa) {
    const casa = marca.dataset.casa!;
    const { regional = '' } = marca.dataset;
    const n = marca.dataset.n === '0'
      ? Number(agendaToda && (!escolha.grupo || marca.dataset.grupoId === escolha.grupo))
      : (passa.get(casa) ?? 0);
    const acesa = n > 0 && nasRegioes(casa, escolha.regioes);
    const temHoje = acesa && deHoje.has(casa);
    if (n > 0) porRegiao[regional] = (porRegiao[regional] ?? 0) + 1;
    const [programas, deGraca] = calor[regional] ?? [0, 0];
    calor[regional] = [programas + (passa.get(casa) ?? 0), deGraca + (gratisDaCasa.get(casa) ?? 0)];
    acesas += Number(acesa);
    comHoje += Number(temHoje);
    if (nasRegioes(casa, escolha.regioes)) porDia.forEach((conta, k) => (casasPorDia[k] += Number(conta.has(casa))));
    // Na régua, a casa acende nos dias em que tem programa, com os filtros de agora fora o do dia.
    marca.dataset.semana = porDia
      .map((conta) => (nasRegioes(casa, escolha.regioes) ? (conta.get(casa) ?? 0) : 0))
      .join(',');
    marca.dataset.passa = String(acesa ? n : 0);
    marca.dataset.hoje = String(acesa ? (deHoje.get(casa) ?? 0) : 0);
    marca.classList.toggle('apagada', !acesa);
    marca.classList.toggle('hoje', temHoje);
    guiasDoMapa.get(casa)?.classList.toggle('apagada', !acesa && escolha.casa !== casa);
  }
  const figura = marcasDoMapa[0].closest<HTMLElement>('.mapa-casas')!;
  figura.dataset.acesas = String(acesas);
  figura.dataset.hoje = String(comHoje);
  figura.dataset.anel = anel;
  figura.dataset.semana = casasPorDia.join(',');
  figura.dataset.dias = semana.join(',');
  figura.dataset.total = String(marcasDoMapa.length);
  figura.dataset.calor = JSON.stringify(calor);
  figura.dataset.filtrado = String(quantosFiltrosDaAgenda(comBusca) > 0);
  for (const conta of todos('[data-regiao-conta]', figura)) {
    conta.textContent = String(porRegiao[conta.dataset.regiaoConta!] ?? 0);
  }
}

/** Filtros que mudam o que a agenda mostra (fora a casa e a região, que o mapa mostra de outro jeito). */
function quantosFiltrosDaAgenda(comBusca: boolean) {
  return [comBusca, escolha.assunto, escolha.categoria, escolha.grupo, escolha.quando, escolha.periodo,
    gratis.checked, escolha.genero, soBrasileiros?.checked].filter(Boolean).length;
}

// Notícias: a foto da principal --------------------------------------------------------------

function porFoto(figura: HTMLElement, noticia: HTMLElement | undefined) {
  const { grande, credito } = noticia?.querySelector<HTMLElement>('.faixa')?.dataset ?? {};
  figura.hidden = !grande;
  if (!grande || !noticia) return;
  if (figura.parentElement !== noticia) noticia.prepend(figura);
  const imagem = pegar<HTMLImageElement>('img', figura);
  if (imagem.getAttribute('src') !== grande) imagem.src = grande;
  pegar('figcaption', figura).textContent = credito ?? '';
}

function porFaixa(faixa: HTMLElement, imagem: Imagem | null) {
  faixa.replaceChildren();
  delete faixa.dataset.grande;
  delete faixa.dataset.credito;
  if (!imagem) return;
  faixa.dataset.grande = imagem.grande;
  faixa.dataset.credito = imagem.credito;
  faixa.style.setProperty('--corte', String(imagem.corte));
  const img = new Image();
  img.loading = 'lazy';
  img.alt = '';
  img.src = imagem.mini;
  faixa.append(img);
}

// Leis: botões de tipo e barras por tema ---------------------------------------------------------------------

function contarNaturezas(leis: Entrada[]) {
  for (const botao of deNatureza) {
    const { natureza } = botao.dataset;
    const n = leis.filter((i) => !natureza || i.el.dataset.natureza === natureza).length;
    pegar('b', botao).textContent = String(n);
  }
}

/** As barras contam antes do filtro de tema, para dar para trocar de um tema para outro. */
function desenharTemas(leis: Entrada[]) {
  const contagem = new Map<string, { projeto: number; lei: number }>();
  for (const { el, temas } of leis) {
    for (const t of temas) {
      const n = contagem.get(t) ?? { projeto: 0, lei: 0 };
      n[el.dataset.especie as 'projeto' | 'lei'] += 1;
      contagem.set(t, n);
    }
  }
  const soma = (t: string) => (contagem.get(t)?.projeto ?? 0) + (contagem.get(t)?.lei ?? 0);
  const mais = [...contagem.keys()].sort((a, b) => soma(b) - soma(a)).slice(0, 10);
  if (escolha.temaDaLei && !mais.includes(escolha.temaDaLei)) mais.push(escolha.temaDaLei);
  const maior = Math.max(1, ...mais.map(soma));

  // Reaproveita as barras que já existem: assim a largura desliza em vez de piscar.
  const antigas = new Map(todos('button', caixaDosTemas).map((b) => [b.dataset.tema, b]));
  const barras = mais.map((nome) => {
    const barra = antigas.get(nome) ?? novaBarra(nome);
    const n = contagem.get(nome) ?? { projeto: 0, lei: 0 };
    barra.setAttribute('aria-pressed', String(nome === escolha.temaDaLei));
    barra.title = `${nome}: ${n.projeto} em projeto, ${n.lei} em lei ou decreto`;
    pegar('b', barra).textContent = String(soma(nome));
    requestAnimationFrame(() => {
      for (const parte of ['projeto', 'lei'] as const) {
        pegar(`.${parte}`, barra).style.width = `${(n[parte] / maior) * 100}%`;
      }
    });
    return barra;
  });
  caixaDosTemas.replaceChildren(...barras);
  // Com o painel fechado, os três maiores dizem o que ele guarda.
  pegar('#temas-pista').textContent = mais.length
    ? `Mais frequentes: ${mais
        .slice(0, 3)
        .map((t) => `${t} (${soma(t)})`)
        .join(', ')}.`
    : 'Nenhum tema com esses filtros.';
}

function novaBarra(nome: string): HTMLButtonElement {
  const barra = document.createElement('button');
  barra.type = 'button';
  barra.dataset.tema = nome;
  const rotulo = document.createElement('span');
  rotulo.textContent = nome;
  const trilho = document.createElement('div');
  for (const parte of ['projeto', 'lei']) {
    const pedaco = document.createElement('i');
    pedaco.className = parte;
    trilho.append(pedaco);
  }
  barra.append(rotulo, document.createElement('b'), trilho);
  barra.addEventListener('click', () => {
    escolha.temaDaLei = escolha.temaDaLei === nome ? '' : nome;
    recomecar();
  });
  return barra;
}

// Notícias: botões de tema ------------------------------------------------------------------

function contarTemasDasNoticias(noticias: Entrada[]) {
  for (const grupo of todos('[data-temas-de]')) {
    const eixo = grupo.dataset.temasDe!;
    const aqui = noticias.filter((i) => i.el.dataset.eixo === eixo);
    const botoes = todos('button', grupo);
    for (const botao of botoes) {
      const tema = botao.dataset.temaBotao;
      if (!tema) continue;
      const n = aqui.filter((i) => i.el.dataset.tema === tema).length;
      pegar('b', botao).textContent = String(n);
      botao.hidden = n === 0 && escolha.temaDaNoticia[eixo] !== tema;
    }
    grupo.hidden = botoes.filter((b) => !b.hidden).length < 3;
  }
}

// Épicos: o chapéu, os subtemas e os grupos da Economia ---------------------------------------

const chapeu = todos('[data-epico-botao]');
const linhasDeSubtemas = todos('[data-chapeu-subtemas]');
const deGrupos = todos('[data-grupos-de]');
const caixasDosEpicos = todos('[data-epico-caixa]');
const blocoDoChapeu = document.querySelector<HTMLElement>('[data-chapeu-bloco]');
const menosMovimento = matchMedia('(prefers-reduced-motion: reduce)');
/** Onde a linha dos épicos estava rolada, para voltar ao mesmo lugar (só no celular ela rola). */
let rolagemDosEpicos = 0;

/** O que se mexe na barra quando se escolhe um épico: os épicos e a etiqueta do assunto. */
const queSeMexe = [
  ...todos('[data-epico-botao=""]'),
  ...caixasDosEpicos,
  ...todos('[data-assunto-etiqueta]'),
];
const SUAVE = 'cubic-bezier(0.25, 0.8, 0.25, 1)';

/** Onde está cada um agora; no meio de um movimento, onde ele estiver. */
function lugaresNaBarra() {
  const z = escala();
  return queSeMexe.map((el) => ({
    ...naPagina(el.getBoundingClientRect(), z).toJSON() as { x: number; y: number; width: number },
    visivel: el.offsetParent !== null,
  }));
}

/** O épico vai para o fim da fila e abre a caixa com os subtemas, ou volta ao lugar dele.
 * `antes` e `ondeEstava` (os subtemas dentro da caixa) são medidos antes de qualquer botão mudar. */
function abrirParaDentro(
  epico: string,
  anterior: string,
  antes: ReturnType<typeof lugaresNaBarra>,
  ondeEstava: number,
) {
  const linha = blocoDoChapeu?.querySelector<HTMLElement>('.chapeu-linha');
  if (!blocoDoChapeu || !linha) return;
  const saindo = linhasDeSubtemas.find((l) => anterior !== '' && l.dataset.doEpico === anterior);
  for (const l of linhasDeSubtemas) l.classList.remove('saindo');
  if (epico && !anterior) rolagemDosEpicos = linha.scrollLeft;
  blocoDoChapeu.classList.toggle('dentro', epico !== '');
  for (const l of linhasDeSubtemas) l.hidden = l.dataset.doEpico !== epico;
  linha.scrollLeft = epico ? 0 : rolagemDosEpicos;
  if (menosMovimento.matches) return;
  // Depois do filtro, que muda as contas dos subtemas e, com elas, a largura final da caixa.
  queueMicrotask(() => {
    for (const el of queSeMexe) {
      for (const a of el.getAnimations()) if (a.id === 'barra') a.cancel();
      el.classList.remove('em-movimento');
    }
    const depois = lugaresNaBarra();
    const tempo = { id: 'barra', duration: 460, easing: SUAVE };
    queSeMexe.forEach((el, i) => {
      const de = antes[i];
      const para = depois[i];
      if (!para.visivel) return;
      if (!de.visivel) {
        el.animate({ opacity: [0, 1] }, tempo);
        return;
      }
      const sobra = para.width - de.width;
      if (Math.abs(sobra) < 0.5 && Math.abs(de.x - para.x) < 0.5 && Math.abs(de.y - para.y) < 0.5) return;
      // A largura muda de verdade, e a margem devolve a diferença: para os vizinhos, cada um já tem
      // o tamanho final, e as duas pontas correm em linha reta, sem um passar por cima do outro.
      const margem = parseFloat(getComputedStyle(el).marginRight) || 0;
      el.classList.add('em-movimento');
      const animacao = el.animate(
        {
          translate: [`${de.x - para.x}px ${de.y - para.y}px`, '0 0'],
          width: [`${de.width}px`, `${para.width}px`],
          marginRight: [`${margem + sobra}px`, `${margem}px`],
        },
        tempo,
      );
      animacao.finished.then(() => el.classList.remove('em-movimento'), () => {});
    });
    // Os subtemas de antes se apagam enquanto a caixa deles encolhe.
    if (saindo?.hidden) {
      saindo.style.left = `${ondeEstava}px`;
      saindo.classList.add('saindo');
      const fim = () => saindo.classList.remove('saindo');
      saindo.animate({ opacity: [1, 0] }, { duration: 180, easing: 'ease-out', fill: 'forwards' })
        .finished.then((a) => { fim(); a.cancel(); }, fim);
    }
  });
}

/** Trocado o épico, o que ele filtrou reaparece de leve; a barra se mexe sozinha. */
function clarearOFiltrado() {
  if (menosMovimento.matches) return;
  for (const el of todos('.em-alta ol, .eixo.aberto .miolo')) {
    if (el.offsetParent) el.animate({ opacity: [0.3, 1] }, { duration: 320, easing: 'ease-out' });
  }
}

/** O que cada épico tem agora, pelos outros filtros: a visão por épicos desenha com isto. */
export const porEpico: Record<
  string,
  { noticias: HTMLElement[]; leis: HTMLElement[]; porEixo: Record<string, number> }
> = {};

/** Notícias e leis que passam nos outros filtros, sem olhar o épico. */
function contarEpicos(noticias: Entrada[], leis: Entrada[]) {
  for (const botao of chapeu) {
    const id = botao.dataset.epicoBotao!;
    if (!id) continue;
    const ns = noticias.filter((i) => tem(i.el.dataset.epicos, id)).map((i) => i.el);
    const ls = leis.filter((i) => tem(i.el.dataset.epicos, id)).map((i) => i.el);
    const porEixo: Record<string, number> = { politica: ls.length, economia: 0, cultura: 0 };
    for (const n of ns) porEixo[n.dataset.eixo!] += 1;
    porEpico[id] = { noticias: ns, leis: ls, porEixo };
    pegar('b', botao).textContent = String(ns.length + ls.length);
  }
  const doEpico = [...noticias, ...leis].filter((i) => tem(i.el.dataset.epicos, escolha.epico));
  for (const linha of linhasDeSubtemas) {
    linha.hidden = linha.dataset.doEpico !== escolha.epico;
    if (linha.hidden) continue;
    for (const botao of todos('[data-subtema-botao]', linha)) {
      const id = botao.dataset.subtemaBotao!;
      const n = doEpico.filter((i) => tem(i.el.dataset.subtemas, id)).length;
      pegar('b', botao).textContent = String(n);
      botao.hidden = n === 0 && escolha.subtema !== id;
    }
  }
  for (const grupo of deGrupos) {
    const eixo = grupo.dataset.gruposDe!;
    const aqui = noticias.filter(({ el: { dataset: d } }) => d.eixo === eixo && passaEpico(d));
    for (const botao of todos('button', grupo)) {
      const id = botao.dataset.grupoBotao!;
      const n = aqui.filter(({ el: { dataset: d } }) =>
        id ? d.grupo === id.slice(1) : !!escolha.epico || d.grupo === 'epico',
      ).length;
      pegar('b', botao).textContent = String(n);
      botao.hidden = n === 0 && id !== '' && (escolha.recolhido[eixo] ?? '') !== id;
    }
    // Sem grupo recolhido para escolher, um "Tudo" sozinho não diz nada.
    grupo.hidden = todos('[data-grupo-botao]:not([data-grupo-botao=""])', grupo).every((b) => b.hidden);
  }
}

/** Escolhe o épico do chapéu (ou nenhum, com ''), e quem precisa saber fica sabendo. */
export function escolherEpico(epico: string, subtema = '') {
  const anterior = escolha.epico;
  const mudou = epico !== anterior;
  const antes = mudou ? lugaresNaBarra() : [];
  const ondeEstava = linhasDeSubtemas.find((l) => !l.hidden)?.offsetLeft ?? 0;
  escolha.epico = epico;
  escolha.subtema = subtema;
  marcar(chapeu, (b) => b.dataset.epicoBotao === epico);
  for (const linha of linhasDeSubtemas) {
    marcar(todos('[data-subtema-botao]', linha), (b) => subtema !== '' && b.dataset.subtemaBotao === subtema);
  }
  if (mudou) abrirParaDentro(epico, anterior, antes, ondeEstava);
  if (mudou) document.dispatchEvent(new CustomEvent('epico', { detail: epico }));
}
export const epicoEscolhido = () => escolha.epico;
export const subtemaEscolhido = () => escolha.subtema;

function escolherRecolhido(eixo: string, grupo: string) {
  escolha.recolhido[eixo] = grupo;
  for (const linha of deGrupos.filter((g) => g.dataset.gruposDe === eixo)) {
    marcar(todos('button', linha), (b) => b.dataset.grupoBotao === grupo);
  }
}

function esquecerEpicos() {
  escolherEpico('');
  for (const linha of deGrupos) escolherRecolhido(linha.dataset.gruposDe!, '');
}

// Cultura: calendário -----------------------------------------------------------------------

function desenharCalendario(eventos: Entrada[]) {
  const porDia = new Map<string, Map<string, number>>();
  for (const dia of diasDoCalendario()) {
    const tiposDoDia = new Map<string, number>();
    for (const { el } of eventos) {
      const { inicio, categoria } = el.dataset;
      if (inicio && aconteceEm(el.dataset, dia)) {
        tiposDoDia.set(categoria!, (tiposDoDia.get(categoria!) ?? 0) + 1);
      }
    }
    porDia.set(dia, tiposDoDia);
  }
  pintarCalendario(porDia, ...intervalo());
  marcar(deQuando, (b) => b.dataset.quando === escolha.quando);
}

const deQuando = todos('[data-quando]');
/** O que tem dia marcado: é o que os botões do dia e o resumo do alto da página contam. */
const comDiaMarcado = () => listas.find((l) => l.el.id === 'lista-marcados')?.itens ?? [];

/** Hoje, Amanhã…: cada botão diz quantos programas a lista vai mostrar, com os outros filtros. */
function contarDias(temPalavras: (i: Entrada) => boolean) {
  const passam = comDiaMarcado().filter((i) => !comecou(i) && temPalavras(i) && passaEvento(i.el));
  for (const botao of deQuando) {
    const conta = botao.querySelector('[data-quando-conta]');
    if (!conta) continue;
    const dias = intervalo(botao.dataset.quando);
    // Zero não se diz: pode haver o que está em cartaz.
    conta.textContent = String(passam.filter((i) => noIntervalo(i.el.dataset, dias, true)).length || '');
  }
}

// Cultura: manhã, tarde e noite --------------------------------------------------------------

const dePeriodo = todos('[data-periodo-botao]');
const nomeDoPeriodo = new Map(dePeriodo.map((b) => [b.dataset.periodoBotao!, b.textContent!.trim()]));
const diaCurto = new Intl.DateTimeFormat('pt-BR', {
  weekday: 'short', day: 'numeric', month: 'short', timeZone: 'UTC',
});
function nomeDoDia(dia: string) {
  const hoje = diaDe(new Date());
  if (dia === hoje) return 'Hoje';
  if (dia === daquiA(1)) return 'Amanhã';
  return diaCurto.format(new Date(`${dia}T12:00:00Z`)).replaceAll('.', '').replace(' de ', ' ');
}

/** Cada dia se divide em manhã, tarde e noite; o primeiro evento de cada parte leva o rótulo. */
function rotular(eventos: Entrada[]) {
  const hoje = diaDe(new Date());
  let antes = '';
  for (const { el } of eventos) {
    const { inicio, periodo: parte = '' } = el.dataset;
    // O que começou antes de hoje e segue em cartaz vale por hoje.
    const dia = !inicio || inicio < hoje ? hoje : inicio;
    const chave = `${dia} ${parte}`;
    if (chave === antes) {
      delete el.dataset.rotulo;
      continue;
    }
    const nome = (parte && nomeDoPeriodo.get(parte)) || 'Sem hora marcada';
    el.dataset.rotulo = dia === antes.split(' ')[0] ? nome : `${nomeDoDia(dia)} · ${nome}`;
    antes = chave;
  }
}

function escolherPeriodo(qual: string) {
  escolha.periodo = qual;
  marcar(dePeriodo, (b) => b.dataset.periodoBotao === qual);
}
for (const botao of dePeriodo) {
  botao.addEventListener('click', () => {
    const { periodoBotao } = botao.dataset;
    escolherPeriodo(escolha.periodo === periodoBotao ? '' : periodoBotao!);
    recomecar();
  });
}

/** Minutos desde a meia-noite em Brasília: a agenda é de BH, seja onde for que se leia. */
const minutos = (hora: string) => Number(hora.slice(0, 2)) * 60 + Number(hora.slice(3, 5));
const relogio = new Intl.DateTimeFormat('sv-SE', {
  hour: '2-digit', minute: '2-digit', hourCycle: 'h23', timeZone: 'America/Sao_Paulo',
});
const JANELA = 5 * 60;

function falta(min: number) {
  if (min < 55) return `em ${Math.max(5, Math.ceil(min / 5) * 5)} min`;
  const horas = Math.floor(min / 60);
  const resto = min - horas * 60;
  // Meia hora a mais vale dizer; o resto arredonda.
  if (resto >= 15 && resto < 45) return `em ${horas}h30`;
  return `em ${resto >= 45 ? horas + 1 : horas} h`;
}

/** Evento de hoje que já começou fica em cinza; o que começa em até 5 horas diz quanto falta. */
function marcarAgora() {
  let mudou = false;
  const hoje = diaDe(new Date());
  const agora = minutos(relogio.format(new Date()));
  for (const el of todos('[data-item="evento"][data-hora]')) {
    const d = el.dataset;
    const deHoje = !!d.inicio && aconteceEm({ ...d, fim: d.fim || d.inicio }, hoje);
    const diferenca = minutos(d.hora!) - agora;
    const comecou = deHoje && diferenca <= 0;
    const perto = deHoje && diferenca > 0 && diferenca <= JANELA;
    if (el.classList.contains('comecou') !== comecou) mudou = true;
    el.classList.toggle('comecou', comecou);
    const selo = el.querySelector<HTMLElement>('[data-agora]');
    if (!selo) continue;
    selo.hidden = !comecou && !perto;
    selo.textContent = comecou ? 'começou' : perto ? falta(diferenca) : '';
    selo.classList.toggle('perto', perto);
  }
  return mudou;
}
marcarAgora();
// Quando um evento passa a ter começado, ele vai para o grupo recolhido.
setInterval(() => {
  if (marcarAgora()) aplicar();
}, 60_000);

/** Quantos eventos ainda dá para ver hoje, sem filtro nenhum: o mesmo número do botão Hoje. */
export const quantosHoje = (hoje: string) =>
  comDiaMarcado().filter((i) => !comecou(i) && noIntervalo(i.el.dataset, [hoje, hoje], true)).length;

/** Vem do resumo do dia: a agenda só com um dia (ou 'hoje', 'fds', '7'). */
export function verODia(quando: string) {
  escolha.quando = quando;
  recomecar({ animar: false });
}

function escolherQuando(quando: string) {
  escolha.quando = escolha.quando === quando ? '' : quando;
  recomecar();
}

// Notícias com mais de uma semana -----------------------------------------------------------

interface Antiga extends Record<'titulo' | 'linha_fina' | 'url' | 'fonte' | 'data' | 'lugar' | 'eixo' | 'tema' | 'idioma' | 'nome' | 'quando', string> {
  imagem: Imagem | null;
  epicos?: string;
  subtemas?: string;
  grupo?: string;
  /** Os outros veículos que deram a mesma notícia. */
  tambem?: { nome: string; url: string }[];
  n: number;
}

/** O "também em" de uma notícia antiga, igual ao que a página desenha (Tambem.astro). */
function tambemEm(tambem: { nome: string; url: string }[]) {
  const span = document.createElement('span');
  span.className = 'tambem';
  span.append('também em ');
  tambem.forEach((t, i) => {
    if (i > 0) span.append(i === tambem.length - 1 ? ' e ' : ', ');
    const a = Object.assign(document.createElement('a'), { href: t.url, target: '_blank', rel: 'noopener' });
    a.textContent = t.nome;
    span.append(a);
  });
  return span;
}

let buscouAntigas = false;

/** O mês e o ano não vêm na página: são buscados só quando alguém pede. */
async function buscarAntigas() {
  if (buscouAntigas || Number(periodo.value) <= SEMANA) return;
  buscouAntigas = true;
  try {
    const antigas: Antiga[] = await (await fetch('noticias.json')).json();
    for (const n of antigas) {
      const lista = listas.find((l) => l.el.id === `lista-${n.eixo}`);
      const modelo = lista?.el.querySelector<HTMLElement>('[data-item]');
      if (!lista || !modelo) continue;
      const li = modelo.cloneNode(true) as HTMLElement;
      Object.assign(li.dataset, {
        lugar: n.lugar, tema: n.tema, fonte: n.fonte, idioma: n.idioma, ms: String(Date.parse(n.data)),
        n: String(n.n), epicos: n.epicos ?? '', subtemas: n.subtemas ?? '',
      });
      // Só a faixa filtrada por épico usa o grupo; nas outras, o tema decide.
      if (modelo.dataset.grupo !== undefined) li.dataset.grupo = n.grupo ?? 'outros';
      li.querySelector('.marcas-epico')?.replaceChildren();
      const link = pegar<HTMLAnchorElement>('a', li);
      link.href = n.url;
      link.textContent = n.titulo;
      link.lang = n.idioma;
      li.querySelector('.foto')?.remove();
      porFaixa(pegar('.faixa', li), n.imagem);
      // A linha fina não aparece, mas entra na busca, como nas notícias da semana.
      li.querySelector('p')?.remove();
      if (n.linha_fina) {
        const fina = document.createElement('p');
        fina.className = 'so-na-busca';
        fina.textContent = n.linha_fina;
        link.after(fina);
      }
      pegar('small b', li).textContent = n.nome;
      const hora = pegar<HTMLTimeElement>('time', li);
      hora.dateTime = n.data;
      hora.textContent = n.quando;
      li.querySelector('.tambem')?.remove();
      if (n.tambem?.length) hora.after(tambemEm(n.tambem));
      li.hidden = true;
      pegar('ul', lista.el).append(li);
      lista.itens.push(criarEntrada(li));
    }
  } catch {
    buscouAntigas = false; // sem rede: dá para tentar de novo
  }
}

// Ligações ----------------------------------------------------------------------------------

/** Muda o filtro: volta as listas ao tamanho inicial e redesenha. */
export function recomecar({ animar = true } = {}) {
  for (const lista of listas) {
    lista.limite = lista.passo;
    pegar('ul', lista.el).scrollTop = 0;
  }
  if (animar) comTransicao(aplicar);
  else aplicar();
}

export function mudarInstancia(onde: string) {
  if (escolha.onde !== onde) {
    escolha.temaDaNoticia = {};
    escolha.temaDaLei = casaLegislativa.value = '';
    // O épico é uma lente acima do lugar: fica. Os grupos da Economia, não.
    for (const linha of deGrupos) escolherRecolhido(linha.dataset.gruposDe!, '');
  }
  escolha.onde = onde;
  for (const grupo of todos('[data-temas-de]')) {
    marcar(todos('button', grupo), (b) => b.dataset.temaBotao === '');
  }
  for (const lista of listas) lista.limite = lista.passo;
  aplicar();
}

for (const lista of listas) {
  pegar('[data-mais]', lista.el).addEventListener('click', () => {
    lista.limite += lista.passo * 2;
    aplicar();
  });
  pegar('[data-menos]', lista.el).addEventListener('click', () => {
    lista.limite = lista.passo;
    aplicar();
    // O fim da lista encolheu: volta ao começo dela, se ele ficou para trás.
    if (lista.el.getBoundingClientRect().top < 0) lista.el.scrollIntoView();
    pegar('[data-mais]', lista.el).focus({ preventScroll: true });
  });
}
cabeRolagem.addEventListener('change', aplicar);
busca.addEventListener('input', () => recomecar({ animar: false }));
for (const campo of [fonte, casaLegislativa, ...autores, gratis, soPortugues]) {
  campo.addEventListener('change', () => recomecar());
}
for (const copia of copiasDoGratis) {
  copia.addEventListener('change', () => {
    gratis.checked = copia.checked;
    recomecar();
  });
}
periodo.addEventListener('change', async () => {
  await buscarAntigas();
  recomecar();
});

function escolherNatureza(natureza: string) {
  escolha.natureza = natureza;
  marcar(deNatureza, (b) => b.dataset.natureza === natureza);
  pegar('#explica').textContent =
    deNatureza.find((b) => b.dataset.natureza === natureza)?.dataset.explica ?? '';
}
for (const botao of deNatureza) {
  botao.addEventListener('click', () => {
    escolherNatureza(botao.dataset.natureza!);
    recomecar();
  });
}

const generosDoCinema = document.querySelector<HTMLElement>('#generos');
const deCategoria = todos('[data-categoria-botao]');
/** Os primeiros programas de cada lista da agenda sobem um depois do outro. */
function entrarEmCascata() {
  if (menosMovimento.matches) return;
  for (const lista of listas) {
    if (lista.itens[0]?.el.dataset.item !== 'evento') continue;
    const primeiros = lista.itens.filter((i) => !i.el.hidden).slice(0, 8);
    primeiros.forEach(({ el }, n) =>
      el.animate({ opacity: [0, 1], translate: ['0 8px', '0 0'] }, {
        duration: 300, delay: n * 25, easing: SUAVE, fill: 'backwards',
      }),
    );
  }
}
function escolherCategoria(categoria: string) {
  escolha.categoria = categoria;
  // Gênero e origem só aparecem, e só valem, com o cinema escolhido.
  if (generosDoCinema) generosDoCinema.hidden = categoria !== 'cinema';
  if (categoria !== 'cinema') {
    escolherGenero('');
    if (soBrasileiros) soBrasileiros.checked = false;
  }
  marcar(deCategoria, (b) => b.dataset.categoriaBotao === categoria);
}
for (const botao of deCategoria) {
  botao.addEventListener('click', (e) => {
    // A cor se espalha do ponto do clique; pelo teclado (sem ponto), do meio.
    const { left, top, width, height } = botao.getBoundingClientRect();
    const peloMouse = e.detail > 0;
    botao.style.setProperty('--x', peloMouse ? `${((e.clientX - left) / width) * 100}%` : '50%');
    botao.style.setProperty('--y', peloMouse ? `${((e.clientY - top) / height) * 100}%` : '50%');
    if (escolha.categoria === botao.dataset.categoriaBotao) return;
    escolherCategoria(botao.dataset.categoriaBotao!);
    // Sem a transição da página inteira, que congelaria o botão no meio da expansão.
    recomecar({ animar: false });
    entrarEmCascata();
    // No celular a linha rola de lado: o escolhido vai para o meio, para caber aberto.
    const linha = botao.parentElement!;
    if (linha.scrollWidth > linha.clientWidth) {
      linha.scrollTo({
        left: botao.offsetLeft - linha.offsetLeft - (linha.clientWidth - botao.offsetWidth) / 2,
        behavior: 'smooth',
      });
    }
  });
}

const deGenero = todos('[data-genero-botao]');
function escolherGenero(genero: string) {
  escolha.genero = genero;
  marcar(deGenero, (b) => b.dataset.generoBotao === genero);
}
for (const botao of deGenero) {
  botao.addEventListener('click', () => {
    escolherGenero(botao.dataset.generoBotao!);
    recomecar();
  });
}
soBrasileiros?.addEventListener('change', () => recomecar());

const deGrupo = todos('[data-grupo-botao]');
const deCasa = todos('[data-casa-botao]');
/** O que foi escolhido lá embaixo, em Casas, aparece junto dos filtros, com um x para tirar. */
const chipsDaCasa = todos('[data-chip="casa"]');
const chipsDaRegiao = todos('[data-chip="regiao"]');
function porChip(chips: HTMLElement[], texto: string, rotulo = 'Só em') {
  for (const chip of chips) {
    chip.hidden = !texto;
    pegar('span', chip).textContent = rotulo;
    pegar('b', chip).textContent = texto;
  }
}
/** A região que entrou no mapa só porque a casa escolhida fica nela: sai com a casa. */
let regiaoDeCarona = '';
function escolherCasa(nome: string) {
  escolha.casa = nome;
  if (regiaoDeCarona) {
    porRegioes(escolha.regioes.filter((r) => r !== regiaoDeCarona));
    regiaoDeCarona = '';
  }
  const forasteira = nome !== '' && !nasRegioes(nome, escolha.regioes);
  // A casa longe demais para ir a pé tira o "a pé de".
  if (forasteira && escolha.regioes[0]?.startsWith(PERTO)) porRegioes([...CENTRO], false);
  if (forasteira && !nasRegioes(nome, escolha.regioes)) {
    // A casa de outra região soma a dela ao mapa; a que está fora do mapa não cabe em região nenhuma.
    const regional = regiaoDaCasa.get(nome);
    if (regional) porRegioes([...escolha.regioes, (regiaoDeCarona = regional)]);
    else porRegioes(CENTRO, false);
  }
  marcar(deCasa, (b) => nome !== '' && b.dataset.casaBotao === nome);
  porChip(chipsDaCasa, nome);
}
for (const chip of chipsDaCasa) chip.addEventListener('click', tirarCasa);
/** Tirar a casa, de fora: o x do painel da casa, em Casas. */
export function tirarCasa() {
  escolherCasa('');
  recomecar();
}

const deRegiao = todos('[data-regiao-botao]');
function porRegioes(regioes: string[], filtram = escolha.regioesFiltram) {
  escolha.regioes = regioes;
  escolha.regioesFiltram = filtram;
  marcar(deRegiao, ({ dataset: { regiaoBotao: r } }) => (r ? regioes.includes(r) : regioes.length === 0));
  const naAgenda = regioesDaAgenda();
  if (naAgenda[0]?.startsWith(PERTO)) porChip(chipsDaRegiao, naAgenda[0].slice(PERTO.length), 'A pé de');
  else porChip(chipsDaRegiao, naAgenda.length > 2 ? `${naAgenda.length} regiões` : naAgenda.join(' + '));
}
/** Escolher regiões no mapa: elas se somam, e a agenda passa a mostrar só o que fica nelas. */
export function escolherRegioes(regioes: string[], filtram = true) {
  regiaoDeCarona = '';
  porRegioes(regioes, filtram);
  if (filtram && escolha.casa && !nasRegioes(escolha.casa, regioes)) escolherCasa('');
  recomecar({ animar: false });
}
/** Escolher (ou tirar, com o nome vazio) o "a pé de": o lugar e as casas a 15 minutos a pé dele. Sem
 * nenhuma casa, o mapa vai até lá e a agenda não muda. */
export function escolherPerto(lugar: string, casas: string[]) {
  casasPerto = new Set(casas);
  if (lugar && casas.length > 0) escolherRegioes([PERTO + lugar]);
  else escolherRegioes(lugar ? [] : [...CENTRO], false);
}
/** O Centro: onde o mapa começa. */
export const verOCentro = () => escolherRegioes(CENTRO);
for (const chip of chipsDaRegiao) chip.addEventListener('click', () => escolherRegioes(CENTRO, false));
for (const botao of deRegiao) {
  botao.addEventListener('click', () => {
    const r = botao.dataset.regiaoBotao!;
    const regioes = escolha.regioes.filter((x) => !x.startsWith(PERTO));
    escolherRegioes(!r ? [] : regioes.includes(r) ? regioes.filter((x) => x !== r) : [...regioes, r]);
  });
}
porRegioes(CENTRO, false);
/** Escolher um grupo abre os lugares dele. */
function escolherGrupo(grupo: string) {
  escolha.grupo = grupo;
  escolherCasa('');
  marcar(deGrupo, (b) => b.dataset.grupoBotao === grupo);
  for (const casas of todos('[data-casas-de]')) {
    casas.hidden = casas.dataset.casasDe !== grupo || !casas.querySelector('button');
  }
}
for (const botao of deGrupo) {
  botao.addEventListener('click', () => {
    const { grupoBotao } = botao.dataset;
    escolherGrupo(escolha.grupo === grupoBotao ? '' : grupoBotao!);
    recomecar();
  });
}
for (const botao of deCasa) {
  botao.addEventListener('click', () => {
    const { casaBotao } = botao.dataset;
    escolherCasa(escolha.casa === casaBotao ? '' : casaBotao!);
    // Em Casas, a escolha abre o painel da casa ali mesmo (scripts/mapa-casas.ts); a agenda
    // filtra junto, e o painel tem o botão para descer até ela.
    recomecar({ animar: !botao.closest('.onde') });
  });
}

for (const grupo of todos('[data-temas-de]')) {
  const botoes = todos('button', grupo);
  for (const botao of botoes) {
    botao.addEventListener('click', () => {
      const tema = botao.dataset.temaBotao!;
      const eixo = grupo.dataset.temasDe!;
      escolha.temaDaNoticia[eixo] = escolha.temaDaNoticia[eixo] === tema ? '' : tema;
      marcar(botoes, (b) => b.dataset.temaBotao === escolha.temaDaNoticia[eixo]);
      recomecar();
    });
  }
}

for (const botao of chapeu) {
  botao.addEventListener('click', () => {
    const id = botao.dataset.epicoBotao!;
    escolherEpico(escolha.epico === id ? '' : id);
    // Sem a transição da página inteira, que passaria por cima do movimento da barra.
    recomecar({ animar: false });
    clarearOFiltrado();
  });
}
// O "?" do épico: a pergunta dele e o link da ficha, logo abaixo do botão. Some ao rolar a página.
for (const sobre of todos('[data-sobre]')) {
  let rolagem = 0;
  const fechar = () => {
    if (Math.abs(scrollY - rolagem) > 24) sobre.hidePopover();
  };
  sobre.addEventListener('toggle', (e) => {
    if ((e as ToggleEvent).newState !== 'open') {
      removeEventListener('scroll', fechar);
      return;
    }
    const botao = naPagina(pegar(`[popovertarget="${sobre.id}"]`).getBoundingClientRect());
    const sobra = document.documentElement.clientWidth / escala() - sobre.offsetWidth - 16;
    sobre.style.left = `${Math.max(16, Math.min(botao.left - 12, sobra))}px`;
    sobre.style.top = `${botao.bottom + 10}px`;
    rolagem = scrollY;
    addEventListener('scroll', fechar, { passive: true });
  });
}
// Os filtros das notícias fecham com um clique fora ou com Esc.
const maisFiltros = pegar<HTMLDetailsElement>('.mais-filtros');
document.addEventListener('click', (e) => {
  if (!maisFiltros.contains(e.target as Node)) maisFiltros.open = false;
});
maisFiltros.addEventListener('keydown', (e) => {
  if (e.key !== 'Escape' || !maisFiltros.open) return;
  maisFiltros.open = false;
  pegar('summary', maisFiltros).focus();
});
for (const linha of linhasDeSubtemas) {
  for (const botao of todos('[data-subtema-botao]', linha)) {
    botao.addEventListener('click', () => {
      const id = botao.dataset.subtemaBotao!;
      escolherEpico(escolha.epico, escolha.subtema === id ? '' : id);
      recomecar({ animar: false });
      clarearOFiltrado();
    });
  }
}
for (const linha of deGrupos) {
  const eixo = linha.dataset.gruposDe!;
  for (const botao of todos('button', linha)) {
    botao.addEventListener('click', () => {
      const id = botao.dataset.grupoBotao!;
      escolherRecolhido(eixo, escolha.recolhido[eixo] === id ? '' : id);
      recomecar();
    });
  }
}

montarCalendario(escolherQuando, () => aplicar());
for (const botao of deQuando) {
  botao.addEventListener('click', () => {
    if (escolha.quando !== botao.dataset.quando) escolherQuando(botao.dataset.quando!);
  });
}
// Passar o mouse num evento acende o dia dele, na agenda e nas casas.
for (const parte of todos('[data-agenda]')) {
  parte.addEventListener('mouseover', (e) => {
    acender((e.target as HTMLElement).closest<HTMLElement>('[data-item="evento"]')?.dataset.inicio);
  });
  parte.addEventListener('mouseleave', () => acender(undefined));
}

function limparTudo() {
  busca.value = fonte.value = casaLegislativa.value = '';
  escolherGrupo('');
  regiaoDeCarona = '';
  porRegioes(CENTRO, false);
  for (const s of autores) s.value = '';
  periodo.value = String(SEMANA);
  gratis.checked = soPortugues.checked = false;
  if (soBrasileiros) soBrasileiros.checked = false;
  escolherGenero('');
  escolha.temaDaLei = escolha.quando = '';
  escolha.assunto = null;
  escolherPeriodo('');
  escolherCategoria('');
  escolherNatureza('regra');
  escolha.temaDaNoticia = {};
  for (const grupo of todos('[data-temas-de]')) {
    marcar(todos('button', grupo), (b) => b.dataset.temaBotao === '');
  }
  esquecerEpicos();
  recomecar({ animar: false });
  clarearOFiltrado();
  // O Limpar some: o foco vai para o "Todos", e não para a busca, que abriria o teclado do celular.
  chapeu[0]?.focus({ preventScroll: true });
}
deLimpar.addEventListener('click', limparTudo);
