// Em alta: trocar a janela; clicar num assunto filtra o radar pelas notícias em que ele foi contado.
// Com Ctrl (⌘ no Mac), soma outros assuntos: passa a notícia que tem um ou outro. Enquanto filtra,
// o assunto aparece numa etiqueta na barra fixa, ao lado dos épicos; clicar nela tira o filtro.
// A janela do Em alta e o período das notícias são independentes: o assunto filtra as notícias
// no período escolhido lá em cima, e uma linha diz quantas são e em que faixa estão.
// Com um épico escolhido no chapéu, aparecem os assuntos contados só nas notícias dele.
import { marcar, pegar, todos } from './dom';
import { achadosPorLista, aoFiltrar, assuntoEscolhido, epicoEscolhido, escolherAssunto } from './filtros';
import { abrirEixo } from './navegacao';

const secao = document.querySelector<HTMLElement>('.em-alta');

if (secao) {
  const periodo = pegar<HTMLSelectElement>('#periodo');
  const linha = pegar('[data-escolhido]', secao);
  const deJanela = todos('[data-janela-botao]', secao);
  const assuntos = todos('[data-assunto]', secao);
  const faixas = todos('.eixo').map((s) => ({
    id: s.dataset.eixo!,
    nome: pegar('.lombada span', s).textContent!.trim(),
  }));

  const nosUltimos: Record<string, string> = {
    24: 'nas últimas 24 horas',
    72: 'nos últimos 3 dias',
    168: 'nos últimos 7 dias',
    720: 'nos últimos 30 dias',
    1440: 'nos últimos 60 dias',
    8760: 'no último ano',
  };
  const noticias = (n: number) => (n === 1 ? '1 notícia' : `${n} notícias`);
  /** O nome da faixa sublinhado na cor dela, como a linha sob cada assunto. */
  const nomeDa = (f: { id: string; nome: string }) =>
    Object.assign(document.createElement('span'), {
      className: `na-faixa ${f.id}-cor`,
      textContent: f.nome,
    });
  /** "a; b e c": os nomes das faixas já têm vírgula. */
  const lista = (partes: (string | Node)[][]) =>
    partes.flatMap((p, i) => [i === 0 ? '' : i === partes.length - 1 ? ' e ' : '; ', ...p]);
  /** Ao escolher um assunto ou mudar o período por aqui, abre a faixa que tem mais notícias. */
  let abrir = false;

  const ondeEsta = (b: HTMLElement) => b.closest<HTMLElement>('[data-onde]')!.dataset.onde!;
  const ondeEstou = () => pegar('[data-instancia][aria-pressed="true"]');

  function escolher(botoes: HTMLElement[]) {
    escolherAssunto(
      botoes.length > 0
        ? {
            termos: botoes.map((b) => b.dataset.assunto!),
            onde: ondeEsta(botoes[0]),
            noticias: new Set(botoes.flatMap((b) => b.dataset.noticias!.split(' '))),
          }
        : null,
    );
  }

  /** O botão de um assunto num lugar, de preferência na lista e na janela que estão à vista. */
  const botaoDe = (termo: string, onde: string) => {
    const doLugar = assuntos.filter((b) => b.dataset.assunto === termo && ondeEsta(b) === onde);
    const naLista = (b: HTMLElement) => !b.closest<HTMLElement>('[data-do-epico]')!.hidden;
    const naJanela = (b: HTMLElement) =>
      b.closest<HTMLElement>('.janela')!.dataset.janela === secao.dataset.janela;
    return (
      doLugar.find((b) => naLista(b) && naJanela(b)) ??
      doLugar.find(naJanela) ??
      doLugar[0]
    );
  };

  /** A lista do épico do chapéu; sem épico, a geral. */
  const listas = todos('[data-do-epico]', secao);
  function seguirOEpico() {
    const epico = epicoEscolhido();
    for (const l of listas) l.hidden = l.dataset.doEpico !== epico;
  }
  document.addEventListener('epico', seguirOEpico);
  seguirOEpico();

  /** A etiqueta na barra fixa: só o assunto, e um ✕. */
  const etiqueta = document.querySelector<HTMLButtonElement>('[data-assunto-etiqueta]');
  const nomeNaEtiqueta = etiqueta && pegar('[data-assunto-nome]', etiqueta);
  etiqueta?.addEventListener('click', () => escolher([]));
  function etiquetar(termos: string[]) {
    if (!etiqueta || !nomeNaEtiqueta) return;
    const nome = termos.join(' + ');
    etiqueta.hidden = termos.length === 0;
    if (nomeNaEtiqueta.textContent === nome) return;
    nomeNaEtiqueta.textContent = nome;
    etiqueta.title = `Tirar o filtro: ${nome}`;
    // Outro assunto: a etiqueta entra de novo, empurrada para o lado dos épicos.
    etiqueta.classList.remove('entrando');
    void etiqueta.offsetWidth;
    etiqueta.classList.add('entrando');
  }

  /** Notícias achadas em cada faixa, da que tem mais para a que tem menos. */
  const porFaixa = () =>
    faixas
      .map((f) => ({ ...f, n: achadosPorLista[`lista-${f.id}`] ?? 0 }))
      .sort((a, b) => b.n - a.n);

  const janelaAtual = () => deJanela.find((b) => b.getAttribute('aria-pressed') === 'true')!;

  /** "Cleitinho aparece em 32 notícias em Minas nos últimos 7 dias: 30 em Política e 2 em Economia." */
  function contar() {
    const assunto = assuntoEscolhido();
    const aqui = ondeEstou().dataset.instancia!;
    // Mudou de lugar: os mesmos assuntos, os que também estão em alta aqui; se nenhum, nada.
    if (assunto && assunto.onde !== aqui) {
      const iguais = assunto.termos.map((t) => botaoDe(t, aqui)).filter((b) => b !== undefined);
      queueMicrotask(() => escolher(iguais));
      return;
    }
    marcar(assuntos, (b) => !!assunto && assunto.termos.includes(b.dataset.assunto!) && ondeEsta(b) === aqui);
    linha.hidden = !assunto;
    etiquetar(assunto?.termos ?? []);
    if (!assunto) return;

    const faixas = porFaixa();
    const total = faixas.reduce((s, f) => s + f.n, 0);
    const em = ondeEstou().dataset.em;
    const quando = nosUltimos[periodo.value] ?? '';
    const comNoticia = faixas.filter((f) => f.n > 0);
    let onde: (string | Node)[] = [];
    if (comNoticia.length === 1)
      onde = [`, ${total === 1 ? '' : 'todas '}em `, nomeDa(comNoticia[0])];
    else if (comNoticia.length > 1)
      onde = [': ', ...lista(comNoticia.map((f) => [`${f.n} em `, nomeDa(f)]))];
    const { termos } = assunto;
    const aparece = termos.length > 1 ? 'aparecem' : 'aparece';
    linha.replaceChildren(
      // "greve, ônibus ou metrô"
      ...termos.flatMap((t, i) => [
        i === 0 ? '' : i === termos.length - 1 ? ' ou ' : ', ',
        Object.assign(document.createElement('b'), { textContent: t }),
      ]),
      ...(total === 0
        ? [` não ${aparece} em nenhuma notícia ${em} ${quando}, com os filtros de agora.`]
        : [` ${aparece} em ${noticias(total)} ${em} ${quando}`, ...onde, '.']),
    );
    if (abrir) {
      abrir = false;
      const aberta = document.querySelector<HTMLElement>('.eixo.aberto')?.dataset.eixo;
      const naAberta = faixas.find((f) => f.id === aberta)?.n ?? 0;
      // Depois deste desenho: abrir a faixa filtra de novo e chamaria isto aqui de dentro.
      if (faixas[0].n > naAberta) queueMicrotask(() => abrirEixo(faixas[0].id));
    }

    // Se a janela do Em alta é outra, um atalho para ver as notícias do mesmo período.
    const janela = janelaAtual();
    if (janela.dataset.horas !== periodo.value) {
      const usar = document.createElement('button');
      usar.type = 'button';
      usar.textContent = `Ver ${nosUltimos[janela.dataset.horas!]}`;
      usar.addEventListener('click', () => {
        abrir = true;
        periodo.value = janela.dataset.horas!;
        periodo.dispatchEvent(new Event('change'));
      });
      linha.append(' ', usar);
    }
  }

  for (const botao of deJanela) {
    botao.addEventListener('click', () => {
      secao.dataset.janela = botao.dataset.janelaBotao;
      marcar(deJanela, (b) => b === botao);
      contar();
    });
  }

  for (const botao of assuntos) {
    botao.addEventListener('click', (e) => {
      const onde = ondeEsta(botao);
      const termo = botao.dataset.assunto!;
      const atual = assuntoEscolhido();
      const termos = atual && atual.onde === onde ? atual.termos : [];
      // Com Ctrl, põe ou tira este da soma; sem, fica só este (ou nenhum, se já era só ele).
      const novos =
        e.ctrlKey || e.metaKey
          ? termos.includes(termo)
            ? termos.filter((t) => t !== termo)
            : [...termos, termo]
          : termos.length === 1 && termos[0] === termo
            ? []
            : [termo];
      // As notícias do assunto podem estar todas noutra faixa: abre a que tem mais.
      abrir = novos.length > 0;
      escolher(
        novos.map((t) => (t === termo ? botao : botaoDe(t, onde))).filter((b) => b !== undefined),
      );
    });
  }
  aoFiltrar.push(contar);
}
