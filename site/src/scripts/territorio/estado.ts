// O território escolhido: um só para a página inteira. Fica no endereço (?territorio=L4), para
// compartilhar, e no navegador de quem lê, para a próxima visita. Não sai do aparelho.
const PARAM = 'territorio';
const CHAVE = 'meu-territorio';

/** "L4", "CS1", "HC1": o que vem do endereço é de quem escreveu o link. */
const valido = (t: string | null): t is string => !!t && /^[A-Z]{1,2}\d$/.test(t);

const doEndereco = new URL(location.href).searchParams.get(PARAM);
const guardado = localStorage.getItem(CHAVE);
let atual = valido(doEndereco) ? doEndereco : valido(guardado) ? guardado : '';

export const territorioEscolhido = () => atual;

/** Troca o território ('' é a cidade toda) e avisa a página pelo evento "territorio". */
export function escolherTerritorio(t: string) {
  atual = t;
  const url = new URL(location.href);
  if (t) {
    url.searchParams.set(PARAM, t);
    localStorage.setItem(CHAVE, t);
  } else {
    url.searchParams.delete(PARAM);
    localStorage.removeItem(CHAVE);
  }
  history.replaceState(history.state, '', url);
  document.dispatchEvent(new CustomEvent('territorio', { detail: t }));
}
