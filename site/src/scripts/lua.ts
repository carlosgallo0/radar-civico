// Um segredo da capa: de noite em BH, a lua do dia aparece sobre a serra, em qualquer instância.
// Tudo é conta, feita no aparelho de quem lê: nada de rede.

const BH = { lat: -19.92, lon: -43.94 };
const DIA = 864e5;
const RAD = Math.PI / 180;

/** Um mês da lua, de uma lua nova à outra, em dias. */
const LUNACAO = 29.530588853;
/** Uma lua nova conhecida: 6 de janeiro de 2000, 18h14 UTC. */
const LUA_NOVA = Date.UTC(2000, 0, 6, 18, 14);

// O desenho segue o traço dos ícones do topo: o contorno da lua e, cheia, a parte acesa.
// No hemisfério sul a lua aparece invertida: a crescente acende à esquerda e forma um C.
const fases = [
  { nome: 'Lua nova', acesa: '' },
  { nome: 'Lua crescente', acesa: 'M12 4a8 8 0 0 0 0 16Z' },
  { nome: 'Lua cheia', acesa: 'M12 4a8 8 0 0 1 0 16a8 8 0 0 1 0-16Z' },
  { nome: 'Lua minguante', acesa: 'M12 4a8 8 0 0 1 0 16Z' },
];

/** A fase mais parecida com o que se vê no céu, entre as quatro, e quanto do disco está aceso. */
export function lua(agora: Date) {
  const idade = ((((agora.getTime() - LUA_NOVA) / DIA) % LUNACAO) + LUNACAO) % LUNACAO;
  const giro = idade / LUNACAO;
  return { ...fases[Math.round(giro * 4) % 4], luz: (1 - Math.cos(2 * Math.PI * giro)) / 2 };
}

/** Altura do sol sobre o horizonte de BH, em graus (fórmula curta da NOAA; erra por poucos minutos). */
export function alturaDoSol(agora: Date) {
  const inicioDoAno = Date.UTC(agora.getUTCFullYear(), 0, 1);
  const dia = Math.floor((agora.getTime() - inicioDoAno) / DIA) + 1;
  const declinacao = -23.44 * Math.cos(((2 * Math.PI) / 365) * (dia + 10));
  const b = ((2 * Math.PI) / 364) * (dia - 81);
  const equacaoDoTempo = 9.87 * Math.sin(2 * b) - 7.53 * Math.cos(b) - 1.5 * Math.sin(b); // minutos
  const horas = agora.getUTCHours() + agora.getUTCMinutes() / 60;
  const horaSolar = horas + BH.lon / 15 + equacaoDoTempo / 60;
  const angulo = (horaSolar - 12) * 15;
  const seno =
    Math.sin(BH.lat * RAD) * Math.sin(declinacao * RAD) +
    Math.cos(BH.lat * RAD) * Math.cos(declinacao * RAD) * Math.cos(angulo * RAD);
  return Math.asin(seno) / RAD;
}

const icone = document.querySelector<SVGSVGElement>('#lua-da-serra')!;

function olhar() {
  const agora = new Date();
  // Noite: o sol já se pôs e o céu escureceu um pouco.
  const noite = alturaDoSol(agora) < -3;
  icone.toggleAttribute('data-noite', noite);
  if (!noite) return;
  const l = lua(agora);
  const rotulo = `${l.nome} sobre BH, ${Math.round(l.luz * 100)}% iluminada`;
  icone.querySelector('path')!.setAttribute('d', l.acesa);
  icone.querySelector('title')!.textContent = rotulo;
  icone.setAttribute('aria-label', rotulo);
}

olhar();
setInterval(olhar, 5 * 60 * 1000);
