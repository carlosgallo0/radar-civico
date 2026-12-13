// A página sai pronta com a frase da hora da montagem; aqui ela se acerta com a hora de quem lê.
import { citacaoDaVez } from '../lib/citacao';

const caixa = document.querySelector<HTMLElement>('#citacao')!;
const frase = caixa.querySelector('q')!;
const autor = caixa.querySelector('a')!;

function trocar() {
  const c = citacaoDaVez();
  if (frase.textContent === c.texto && autor.textContent === c.autor) return;
  frase.textContent = c.texto;
  autor.textContent = c.autor;
  autor.title = c.obra;
  if (c.url) autor.href = c.url;
  else autor.removeAttribute('href');
}

trocar();
setInterval(trocar, 10 * 60 * 1000);
