export const pegar = <T extends HTMLElement>(seletor: string, em: ParentNode = document) =>
  em.querySelector<T>(seletor)!;
export const todos = <T extends HTMLElement>(seletor: string, em: ParentNode = document) =>
  Array.from(em.querySelectorAll<T>(seletor));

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
