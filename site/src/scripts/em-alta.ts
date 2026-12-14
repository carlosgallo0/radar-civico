// Em alta: trocar a janela; clicar num assunto filtra o radar pelas notícias em que ele foi contado.
// A janela do Em alta e o período das notícias são independentes: o assunto filtra as notícias
// no período escolhido lá em cima, e uma linha diz quantas são e em que faixa estão.
import { marcar, pegar, todos } from './dom';
import { achadosPorLista, aoFiltrar, assuntoEscolhido, escolherAssunto } from './filtros';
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

  function escolher(botao: HTMLElement | undefined) {
    escolherAssunto(
      botao
        ? {
            termo: botao.dataset.assunto!,
            onde: ondeEsta(botao),
            noticias: new Set(botao.dataset.noticias!.split(' ')),
          }
        : null,
    );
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
    // Mudou de lugar: o mesmo assunto, se ele também está em alta aqui; se não, nenhum.
    if (assunto && assunto.onde !== aqui) {
      const igual = assuntos.find((b) => ondeEsta(b) === aqui && b.dataset.assunto === assunto.termo);
      queueMicrotask(() => escolher(igual));
      return;
    }
    marcar(assuntos, (b) => !!assunto && b.dataset.assunto === assunto.termo && ondeEsta(b) === aqui);
    linha.hidden = !assunto;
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
    linha.replaceChildren(
      Object.assign(document.createElement('b'), { textContent: assunto.termo }),
      ...(total === 0
        ? [` não aparece em nenhuma notícia ${em} ${quando}, com os filtros de agora.`]
        : [` aparece em ${noticias(total)} ${em} ${quando}`, ...onde, '.']),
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
    botao.addEventListener('click', () => {
      const tirar = botao.getAttribute('aria-pressed') === 'true';
      // As notícias do assunto podem estar todas noutra faixa: abre a que tem mais.
      abrir = !tirar;
      escolher(tirar ? undefined : botao);
    });
  }
  aoFiltrar.push(contar);
}
