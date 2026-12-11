// Prepara as fotos do site: recorta em 16:9, tira a cor e reduz. A cor de cada eixo vem do CSS.
// Uso, dentro de site/: node ferramentas/fotos.mjs <pasta com os .jpg>
// Depois, descreva a foto nova (com autor e licença) em src/lib/fotos.json.
import { readdirSync, writeFileSync } from 'node:fs';
import { join, parse } from 'node:path';
import sharp from 'sharp';

const pasta = process.argv[2];
for (const arquivo of readdirSync(pasta).filter((a) => /\.jpe?g$/i.test(a))) {
  const { data, info } = await sharp(join(pasta, arquivo)).rotate().toBuffer({ resolveWithObject: true });
  // Foto em pé: o assunto costuma estar na metade de cima.
  const position = info.height > info.width ? 'top' : 'centre';
  const foto = await sharp(data)
    .resize(960, 540, { fit: 'cover', position })
    .grayscale()
    .normalise()
    .linear(1, 8)
    .webp({ quality: 68 })
    .toBuffer();
  const { name } = parse(arquivo);
  writeFileSync(join('public/fotos', `${name}.webp`), foto);
  // Para a faixa de cada item.
  const mini = await sharp(foto).resize(426, 240).webp({ quality: 62 }).toBuffer();
  writeFileSync(join('public/fotos/mini', `${name}.webp`), mini);
  console.log(arquivo, `${Math.round(foto.length / 1024)} KB`);
}
