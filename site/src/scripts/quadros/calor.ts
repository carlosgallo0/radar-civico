// O calendário do calor (components/quadros/CalendarioDoCalor.astro): o limite de "dia quente"
// apaga os dias abaixo dele e refaz as contas; passar por um dia diz a data e a temperatura.
import { pegar, todos } from '../dom';

const PASSO = 12;

for (const area of todos('[data-calor]')) {
  const limite = pegar<HTMLInputElement>('[data-calor-limite]', area);
  const graus = pegar('[data-calor-graus]', area);
  const dia = pegar('[data-calor-dia]', area);
  const anos = todos('[data-calor-ano]', area);

  const contar = () => {
    const minimo = Number(limite.value);
    graus.textContent = `${minimo} °C`;
    limite.setAttribute('aria-valuetext', `${minimo} graus`);
    for (const ano of anos) {
      let n = 0;
      for (const p of ano.querySelectorAll<SVGPathElement>('[data-grau]')) {
        const quente = Number(p.dataset.grau) >= minimo;
        p.classList.toggle('frio', !quente);
        if (quente) n += Number(p.dataset.n);
      }
      pegar('[data-calor-conta]', ano).textContent = n === 1 ? '1 dia quente' : `${n} dias quentes`;
      const svg = pegar('svg', ano) as unknown as SVGElement;
      const nome = svg.getAttribute('aria-label')!.split(':')[0];
      svg.setAttribute('aria-label', `${nome}: ${n} dias com ${minimo} °C ou mais`);
    }
  };
  limite.addEventListener('input', contar);
  // O navegador lembra a posição do controle quando a página recarrega.
  if (Number(limite.value) !== Number(limite.defaultValue)) contar();

  for (const ano of anos) {
    const svg = ano.querySelector<SVGSVGElement>('svg')!;
    const dias = svg.dataset.dias!.split(',');
    const folga = Number(svg.dataset.folga);
    const mostrar = (e: PointerEvent) => {
      const r = svg.getBoundingClientRect();
      const escala = svg.viewBox.baseVal.width / r.width;
      const semana = Math.floor(((e.clientX - r.left) * escala) / PASSO);
      const i = semana * 7 + Math.floor(((e.clientY - r.top) * escala) / PASSO) - folga;
      if (i < 0 || i >= dias.length) return;
      const data = new Date(Number(ano.dataset.calorAno), 0, 1 + i).toLocaleDateString('pt-BR', {
        day: 'numeric',
        month: 'long',
        year: 'numeric',
      });
      const t = dias[i];
      dia.textContent = t
        ? `${data}: ${(Number(t) / 10).toLocaleString('pt-BR', { minimumFractionDigits: 1 })} °C`
        : `${data}: a estação não mediu`;
    };
    svg.addEventListener('pointermove', mostrar);
    svg.addEventListener('pointerdown', mostrar);
  }
}
