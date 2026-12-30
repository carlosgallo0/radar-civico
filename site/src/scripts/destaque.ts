// Legenda e gráfico conversando (components/graficos/LegendaAtiva.astro).
//
// Dentro de cada [data-destaque]:
// - passar o mouse numa caixa da legenda apaga os elementos do gráfico de outro valor (15%) e as
//   outras caixas (30%);
// - passar o mouse num elemento do gráfico deixa acesa só a caixa dele;
// - clicar numa caixa fixa o destaque; clicar de novo, ou Esc, solta;
// - cada mudança do destaque fixo dispara "destaque:mudou" (detail: { chave, valor }) no
//   [data-destaque], para quem mais quiser ouvir (as fichas, o placar).
const fixos = new WeakMap<HTMLElement, Map<string, string | null>>();

function legendasDe(area: HTMLElement) {
  return [...area.querySelectorAll<HTMLElement>('[data-legenda]')].filter(
    (l) => l.closest('[data-destaque]') === area,
  );
}

const atributo = (chave: string) => `data-${chave}`;

function pintar(area: HTMLElement, chave: string, valor: string | null, soLegenda = false) {
  for (const legenda of legendasDe(area)) {
    if (legenda.dataset.legenda !== chave) continue;
    for (const b of legenda.querySelectorAll<HTMLElement>('[data-valor]')) {
      b.classList.toggle('apagado', valor !== null && b.dataset.valor !== valor);
    }
  }
  if (soLegenda) return;
  for (const el of area.querySelectorAll<Element>(`[${atributo(chave)}]`)) {
    if (el.closest('[data-legenda]')) continue;
    el.classList.toggle('apagado', valor !== null && el.getAttribute(atributo(chave)) !== valor);
  }
}

function fixoDe(area: HTMLElement, chave: string) {
  return fixos.get(area)?.get(chave) ?? null;
}

function voltar(area: HTMLElement, chave: string) {
  pintar(area, chave, fixoDe(area, chave));
}

export function fixarDestaque(area: HTMLElement, chave: string, valor: string | null) {
  if (!fixos.has(area)) fixos.set(area, new Map());
  fixos.get(area)!.set(chave, valor);
  for (const legenda of legendasDe(area)) {
    if (legenda.dataset.legenda !== chave) continue;
    for (const b of legenda.querySelectorAll<HTMLElement>('[data-valor]')) {
      b.setAttribute('aria-pressed', String(b.dataset.valor === valor));
    }
    const param = legenda.dataset.param;
    if (param) {
      const url = new URL(location.href);
      if (valor) url.searchParams.set(param, valor);
      else url.searchParams.delete(param);
      history.replaceState(history.state, '', url);
    }
  }
  pintar(area, chave, valor);
  area.dispatchEvent(new CustomEvent('destaque:mudou', { bubbles: true, detail: { chave, valor } }));
}

for (const area of document.querySelectorAll<HTMLElement>('[data-destaque]')) {
  for (const legenda of legendasDe(area)) {
    const chave = legenda.dataset.legenda!;
    for (const b of legenda.querySelectorAll<HTMLElement>('[data-valor]')) {
      b.addEventListener('pointerenter', () => pintar(area, chave, b.dataset.valor!));
      b.addEventListener('pointerleave', () => voltar(area, chave));
      b.addEventListener('focus', () => pintar(area, chave, b.dataset.valor!));
      b.addEventListener('blur', () => voltar(area, chave));
      b.addEventListener('click', () => {
        const valor = fixoDe(area, chave) === b.dataset.valor ? null : b.dataset.valor!;
        fixarDestaque(area, chave, valor);
      });
    }
    // O link com ?param=valor abre com o destaque fixo.
    const param = legenda.dataset.param;
    const pedido = param && new URLSearchParams(location.search).get(param);
    if (pedido && legenda.querySelector(`[data-valor="${CSS.escape(pedido)}"]`)) {
      fixarDestaque(area, chave, pedido);
    }
  }

  // Do gráfico para a legenda: só a caixa do elemento fica acesa.
  area.addEventListener('pointerover', (e) => {
    const alvo = e.target as Element;
    if (alvo.closest('[data-legenda]')) return;
    for (const legenda of legendasDe(area)) {
      const chave = legenda.dataset.legenda!;
      const el = alvo.closest(`[${atributo(chave)}]`);
      if (el && area.contains(el)) pintar(area, chave, el.getAttribute(atributo(chave)), true);
    }
  });
  area.addEventListener('pointerout', (e) => {
    const para = e.relatedTarget as Element | null;
    if (para && area.contains(para) && !para.closest('[data-legenda]')) {
      for (const legenda of legendasDe(area)) {
        if (para.closest(`[${atributo(legenda.dataset.legenda!)}]`)) return;
      }
    }
    for (const legenda of legendasDe(area)) voltar(area, legenda.dataset.legenda!);
  });
}

document.addEventListener('keydown', (e) => {
  if (e.key !== 'Escape') return;
  for (const area of document.querySelectorAll<HTMLElement>('[data-destaque]')) {
    for (const legenda of legendasDe(area)) {
      const chave = legenda.dataset.legenda!;
      if (fixoDe(area, chave) !== null) fixarDestaque(area, chave, null);
    }
  }
});
