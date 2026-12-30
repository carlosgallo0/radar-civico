// "Sua parte da dívida" (components/quadros/SuaParteDaDivida.astro): troca entre bruta e líquida
// e multiplica o total pelas pessoas da casa. Cada governo continua por pessoa, como o desenho.
import { marcar, pegar, todos } from '../dom';

const MAXIMO = 8;
const br = (v: number) => `R$ ${Math.round(v).toLocaleString('pt-BR')}`;

for (const area of todos('[data-parte]')) {
  const tipos = todos<HTMLButtonElement>('[data-parte-tipo]', area);
  const passos = todos<HTMLButtonElement>('[data-parte-gente]', area);
  let pessoas = 1;

  const mostrar = () => {
    pegar('[data-parte-total]', area).textContent = br(Number(area.dataset[area.dataset.tipo!]) * pessoas);
    pegar('[data-parte-frase]', area).textContent =
      pessoas === 1
        ? 'é a sua parte, somando os três governos.'
        : `é a parte da sua casa, com ${pessoas} pessoas. Abaixo, a parte de cada uma.`;
    pegar('[data-parte-pessoas]', area).textContent =
      pessoas === 1 ? '1 pessoa em casa' : `${pessoas} pessoas em casa`;
    for (const b of passos) {
      const novo = pessoas + Number(b.dataset.parteGente);
      b.disabled = novo < 1 || novo > MAXIMO;
    }
  };
  for (const b of tipos) {
    b.addEventListener('click', () => {
      area.dataset.tipo = b.dataset.parteTipo!;
      marcar(tipos, (o) => o === b);
      mostrar();
    });
  }
  for (const b of passos) {
    b.addEventListener('click', () => {
      pessoas += Number(b.dataset.parteGente);
      mostrar();
    });
  }
  mostrar();
}
