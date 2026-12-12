// Em alta: trocar a janela e o que se conta; clicar num assunto filtra o radar inteiro pela busca.
import { marcar, pegar, todos } from './dom';

const secao = document.querySelector<HTMLElement>('.em-alta');

if (secao) {
  const busca = pegar<HTMLInputElement>('#busca');
  const periodo = pegar<HTMLSelectElement>('#periodo');
  const deJanela = todos('[data-janela-botao]', secao);
  const deContagem = todos('[data-contar-botao]', secao);
  const assuntos = todos('[data-assunto]', secao);

  const normalizar = (texto: string) =>
    texto.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLowerCase().trim();

  /** O assunto escolhido é o que está na busca. */
  const marcarAssunto = () =>
    marcar(assuntos, (b) => busca.value !== '' && normalizar(b.dataset.assunto!) === normalizar(busca.value));

  const horas = () => deJanela.find((b) => b.getAttribute('aria-pressed') === 'true')!.dataset.horas!;

  for (const botao of deJanela) {
    botao.addEventListener('click', () => {
      secao.dataset.janela = botao.dataset.janelaBotao;
      marcar(deJanela, (b) => b === botao);
      // Com um assunto escolhido, as notícias acompanham a janela.
      if (assuntos.some((b) => b.getAttribute('aria-pressed') === 'true')) filtrar(busca.value);
    });
  }
  for (const botao of deContagem) {
    botao.addEventListener('click', () => {
      secao.dataset.contar = botao.dataset.contarBotao;
      marcar(deContagem, (b) => b === botao);
    });
  }

  function filtrar(termo: string) {
    busca.value = termo;
    const janela = termo ? horas() : periodo.value;
    if (periodo.value !== janela && [...periodo.options].some((o) => o.value === janela)) {
      periodo.value = janela;
      // O período chama a busca das notícias antigas e redesenha tudo.
      periodo.dispatchEvent(new Event('change'));
    } else {
      busca.dispatchEvent(new Event('input'));
    }
    marcarAssunto();
  }

  for (const botao of assuntos) {
    botao.addEventListener('click', () => {
      const escolhido = botao.getAttribute('aria-pressed') === 'true';
      filtrar(escolhido ? '' : botao.dataset.assunto!);
    });
  }
  busca.addEventListener('input', marcarAssunto);
  // "Limpar" apaga a busca sem avisar ninguém: espera ele terminar.
  pegar('#limpar').addEventListener('click', () => queueMicrotask(marcarAssunto));
}
