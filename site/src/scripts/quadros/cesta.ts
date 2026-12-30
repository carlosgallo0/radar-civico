// O relógio da cesta básica (components/quadros/RelogioDaCesta.astro): o salário e quem come
// mudam quantas das 220 horas do mês vão para a comida.
import { marcar, pegar, todos } from '../dom';

const emHoras = (h: number) => {
  const minutos = Math.floor(h * 60);
  return `${Math.floor(minutos / 60)}h${String(minutos % 60).padStart(2, '0')}`;
};

for (const area of todos('[data-cesta]')) {
  const salario = pegar<HTMLInputElement>('[data-cesta-salario]', area);
  const paradas = area.dataset.paradas!.split(',').map(Number);
  const [preco, mes] = [Number(area.dataset.preco), Number(area.dataset.mes)];
  const atalhos = todos<HTMLButtonElement>('[data-cesta-atalho]', area);
  const quem = todos<HTMLButtonElement>('[data-cesta-quem]', area);
  const quadrinhos = todos('.cesta-horas > i', area);
  let cestas = 1;

  const mostrar = () => {
    const ganha = paradas[Number(salario.value)];
    const h = ((preco * cestas) / ganha) * mes;
    const escrito = `R$ ${ganha.toLocaleString('pt-BR')}`;
    pegar('[data-cesta-valor]', area).textContent = escrito;
    salario.setAttribute('aria-valuetext', escrito);
    pegar('[data-cesta-horas]', area).textContent = emHoras(h);
    pegar('[data-cesta-frase]', area).textContent =
      h > mes
        ? `de trabalho só para comer: não cabe nas ${mes} do mês. Com um salário só, faltam ${emHoras(h - mes)}.`
        : `de trabalho, de ${mes} no mês, só para comer.`;
    quadrinhos.forEach((q, i) => q.style.setProperty('--v', `${Math.max(0, Math.min(1, h - i)) * 100}%`));
    marcar(atalhos, (b) => b.dataset.cestaAtalho === salario.value);
    marcar(quem, (b) => Number(b.dataset.cestaQuem) === cestas);
  };
  salario.addEventListener('input', mostrar);
  for (const b of atalhos) {
    b.addEventListener('click', () => {
      salario.value = b.dataset.cestaAtalho!;
      mostrar();
    });
  }
  for (const b of quem) {
    b.addEventListener('click', () => {
      cestas = Number(b.dataset.cestaQuem);
      mostrar();
    });
  }
  mostrar();
}
