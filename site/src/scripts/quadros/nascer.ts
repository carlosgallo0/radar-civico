// Nascer em BH (components/quadros/NascerEmBH.astro): o mapa, a lista e as linhas são um filtro só.
// Passar o mouse mostra um território; clicar ou escolher na lista fixa; clicar de novo ou Esc
// solta. O fixo é o do Meu território (scripts/territorio/estado.ts), que vale na página toda.
import { pegar, todos } from '../dom';
import { escolherTerritorio, territorioEscolhido } from '../territorio/estado';

interface Dados {
  janelas: [number, number][];
  bh: (number | null)[];
  series: Record<string, (number | null)[]>;
  nomes: Record<string, { nome: string; bairros: string }>;
}
const DEGRAUS = [6, 9, 12, 15];
const br = (v: number) => v.toLocaleString('pt-BR', { minimumFractionDigits: 1 });

for (const area of todos('[data-nascer]')) {
  const { janelas, bh, series, nomes } = JSON.parse(area.dataset.serie!) as Dados;
  const lista = pegar<HTMLSelectElement>('[data-nascer-lista]', area);
  const tempo = pegar<HTMLInputElement>('[data-nascer-tempo]', area);
  const resposta = pegar('[data-nascer-resposta]', area);
  const formas = [...area.querySelectorAll<SVGPathElement>('path[data-territorio]')];
  const agora = area.querySelector<SVGLineElement>('[data-nascer-agora]')!;
  const contorno = area.querySelector<SVGPathElement>('[data-nascer-contorno]')!;
  const largura = Number(agora.getAttribute('x2'));
  let fixo = '';

  const periodo = (i: number) => janelas[i].join(' a ');
  const valido = (t: string | null | undefined): t is string => !!t && series[t]?.at(-1) != null;

  function mostrar(t: string) {
    for (const f of formas) f.classList.toggle('escolhido', f.dataset.territorio === t);
    const forma = formas.find((f) => f.classList.contains('territorio') && f.dataset.territorio === t);
    contorno.setAttribute('d', forma?.getAttribute('d') ?? '');
    // A linha escolhida vai por cima das outras.
    const linha = formas.find((f) => f.classList.contains('linha') && f.dataset.territorio === t);
    if (linha) linha.parentElement!.insertBefore(linha, agora);
    const i = Number(tempo.value);
    const serie = t ? series[t] : bh;
    const numero = document.createElement('b');
    const valor = serie[i];
    numero.textContent = valor == null ? 'Sem dado' : br(valor);
    const onde = t ? `no território ${nomes[t].nome} (${nomes[t].bairros})` : 'em BH';
    const partes = [` bebês a cada mil morreram antes de 1 ano ${onde}, na média de ${periodo(i)}.`];
    if (i > 0 && serie[0] != null) partes.push(` Em ${periodo(0)}, eram ${br(serie[0])}.`);
    if (t && bh[i] != null) partes.push(` Na cidade toda, ${br(bh[i]!)}.`);
    resposta.replaceChildren(numero, partes.join(''));
  }

  /** O Hipercentro não tem série de cinco anos: nele, fica a cidade. */
  function fixar(t: string) {
    fixo = valido(t) ? t : '';
    lista.value = fixo;
    mostrar(fixo);
  }
  document.addEventListener('territorio', (e) => fixar((e as CustomEvent<string>).detail));

  function pintar() {
    const i = Number(tempo.value);
    pegar('[data-nascer-periodo]', area).textContent = periodo(i);
    tempo.setAttribute('aria-valuetext', periodo(i));
    const x = String((i / (janelas.length - 1)) * largura);
    agora.setAttribute('x1', x);
    agora.setAttribute('x2', x);
    for (const f of formas) {
      if (!f.classList.contains('territorio')) continue;
      const v = series[f.dataset.territorio!]?.[i];
      f.dataset.degrau = v == null ? 'x' : String(DEGRAUS.filter((d) => v >= d).length);
    }
    mostrar(fixo);
  }

  for (const f of formas) {
    if (!f.classList.contains('territorio')) continue;
    const t = f.dataset.territorio;
    if (!valido(t)) continue;
    f.addEventListener('pointerenter', (e) => e.pointerType === 'mouse' && mostrar(t));
    f.addEventListener('pointerleave', (e) => e.pointerType === 'mouse' && mostrar(fixo));
    f.addEventListener('click', () => {
      // O foco vem para cá para o Esc valer depois do clique.
      area.focus({ preventScroll: true });
      escolherTerritorio(fixo === t ? '' : t);
    });
  }
  lista.addEventListener('change', () => escolherTerritorio(lista.value));
  tempo.addEventListener('input', pintar);
  area.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && fixo) escolherTerritorio('');
  });

  fixar(territorioEscolhido());
  pintar();
}
