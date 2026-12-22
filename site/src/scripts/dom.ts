export const pegar = <T extends HTMLElement>(seletor: string, em: ParentNode = document) =>
  em.querySelector<T>(seletor)!;
export const todos = <T extends HTMLElement>(seletor: string, em: ParentNode = document) =>
  Array.from(em.querySelectorAll<T>(seletor));

/** A escala da página: no computador tudo vai a 80% (`zoom` no html). As caixas da tela
    (getBoundingClientRect) vêm na escala da tela; offset*, estilos e o SVG, na da página. */
export const escala = () => Number(getComputedStyle(document.documentElement).zoom) || 1;

/** Uma caixa da tela, na escala da página. */
export function naPagina(r: DOMRect, z = escala()) {
  return new DOMRect(r.x / z, r.y / z, r.width / z, r.height / z);
}

const semMovimento = matchMedia('(prefers-reduced-motion: reduce)');

/** Troca o conteúdo com uma transição, quando o navegador e a pessoa aceitam. */
export function comTransicao(mudar: () => void) {
  if ('startViewTransition' in document && !semMovimento.matches) {
    // Outro clique no meio da animação cancela a anterior; não é erro.
    document.startViewTransition(mudar).ready.catch(() => {});
  } else {
    mudar();
  }
}

/** Marca um botão do grupo e desmarca os outros. */
export function marcar(grupo: HTMLElement[], escolhido: (b: HTMLElement) => boolean) {
  for (const b of grupo) b.setAttribute('aria-pressed', String(escolhido(b)));
}
