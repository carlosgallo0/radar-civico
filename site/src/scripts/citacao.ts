// A página sai pronta com a frase da hora da montagem; aqui ela se acerta com a hora de quem lê.
import { citacaoDaVez } from '../lib/citacao';

const caixa = document.querySelector<HTMLElement>('#citacao')!;
const frase = caixa.querySelector('q')!;
const autor = caixa.querySelector('a')!;

// O mesmo ?ceu=2026-05-13T08:00 do céu da capa mostra a frase daquela hora.
const outraHora = new URLSearchParams(location.search).get('ceu');
const fixa = outraHora ? new Date(`${outraHora}-03:00`) : undefined;

function trocar() {
  const c = citacaoDaVez(fixa && !Number.isNaN(fixa.getTime()) ? fixa : new Date());
  if (frase.textContent === c.texto && autor.textContent === c.autor) return;
  frase.textContent = c.texto;
  autor.textContent = c.autor;
  autor.title = c.obra;
  if (c.url) autor.href = c.url;
  else autor.removeAttribute('href');
}

trocar();
setInterval(trocar, 10 * 60 * 1000);
