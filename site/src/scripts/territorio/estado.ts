// O lugar escolhido: um só para a página inteira. O território fica no endereço (?territorio=L4),
// para compartilhar; ele e o bairro ficam no navegador de quem lê, para a próxima visita. Nada
// sai do aparelho.
const PARAM = 'territorio';
const CHAVE = 'meu-territorio';
const CHAVE_BAIRRO = 'meu-bairro';

/** "L4", "CS1", "HC1": o que vem do endereço é de quem escreveu o link. */
const valido = (t: string | null): t is string => !!t && /^[A-Z]{1,2}\d$/.test(t);

const doEndereco = new URL(location.href).searchParams.get(PARAM);
const guardado = localStorage.getItem(CHAVE);
let atual = valido(doEndereco) ? doEndereco : valido(guardado) ? guardado : '';
// O bairro guardado é o de quem lê; num link de outra pessoa, para outro lugar, ele não vale.
let bairro = atual && atual === guardado ? (localStorage.getItem(CHAVE_BAIRRO) ?? '') : '';

export const territorioEscolhido = () => atual;
export const bairroEscolhido = () => bairro;

const guardar = (chave: string, v: string) =>
  v ? localStorage.setItem(chave, v) : localStorage.removeItem(chave);

/** Troca o lugar ('' é a cidade toda) e avisa a página pelo evento "territorio". */
export function escolherTerritorio(t: string, doBairro = '') {
  atual = t;
  bairro = doBairro;
  guardar(CHAVE, t);
  guardar(CHAVE_BAIRRO, doBairro);
  const url = new URL(location.href);
  if (t) url.searchParams.set(PARAM, t);
  else url.searchParams.delete(PARAM);
  history.replaceState(history.state, '', url);
  document.dispatchEvent(new CustomEvent('territorio', { detail: t }));
}
