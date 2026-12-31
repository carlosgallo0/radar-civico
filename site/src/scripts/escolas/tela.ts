// "Escolas que surpreendem": uma escola escolhida só, venha ela da lista, do ponto ou do destaque.
// Fica no endereço (?escola=31002500), para mandar a alguém.
import { marcar, pegar, todos } from '../dom';

const textos: Record<string, { nome: string; texto: string }> = JSON.parse(
  pegar('#dados-das-escolas').textContent!,
);
const tela = pegar('[data-es-tela]');
const lista = pegar<HTMLSelectElement>('[data-es-lista]', tela);
const texto = pegar('[data-es-texto]', tela);
const pontos = Array.from(tela.querySelectorAll<SVGGElement>('[data-es]'));
const botoes = todos('[data-es-ir]', tela);
const legenda = Array.from(texto.childNodes);

function escolher(id: string, noEndereco = true) {
  const e = textos[id];
  if (!e) id = '';
  lista.value = id;
  marcar(botoes, (b) => b.dataset.esIr === id);
  for (const p of pontos) p.classList.toggle('es-escolhida', p.dataset.es === id);
  if (e) {
    const nome = document.createElement('b');
    nome.textContent = `${e.nome}. `;
    const frase = document.createElement('div');
    frase.append(nome, e.texto);
    texto.replaceChildren(frase);
  } else {
    texto.replaceChildren(...legenda);
  }
  if (!noEndereco) return;
  const url = new URL(location.href);
  if (id) url.searchParams.set('escola', id);
  else url.searchParams.delete('escola');
  history.replaceState(history.state, '', url);
}

/** No celular a frase fica acima do gráfico: sem isto, o toque pareceria não fazer nada. */
function mostrarFrase() {
  if (texto.getBoundingClientRect().top < 0) pegar('.es-busca', tela).scrollIntoView({ behavior: 'instant' });
}

lista.addEventListener('change', () => escolher(lista.value));
for (const p of pontos) {
  p.addEventListener('click', () => {
    escolher(p.dataset.es === lista.value ? '' : p.dataset.es!);
    mostrarFrase();
  });
}
for (const b of botoes) {
  b.addEventListener('click', () => {
    escolher(b.dataset.esIr === lista.value ? '' : b.dataset.esIr!);
    mostrarFrase();
  });
}

const doEndereco = new URL(location.href).searchParams.get('escola');
if (doEndereco) escolher(doEndereco, false);
// O navegador lembra a escolha da lista quando a página recarrega.
else if (lista.value) escolher(lista.value);
