// Draw at print resolution, independent of the screen size or device pixel ratio.
export async function makeTicket(sky, pilot, letter) {
  await Promise.all([
    sky.decode(), pilot.decode(), letter.decode(),
    document.fonts.load('80px Pacifico', 'Vé bay đôi'),
    document.fonts.load('900 75px Nunito', 'Q Anh & Tui Mãi mãi'),
  ]);
  const paper = document.createElement('canvas');
  paper.width = 1440;
  paper.height = 1200;
  const ctx = paper.getContext('2d');
  const ink = '#243d68';
  const rose = '#ec4059';
  const ivory = '#fffaf0';
  const write = (line, x, y, font, color) => {
    ctx.fillStyle = color;
    ctx.font = font;
    ctx.fillText(line, x, y);
  };
  const drawAtWidth = (img, x, y, w) => ctx.drawImage(img, x, y, w, w * img.naturalHeight / img.naturalWidth);
  const roundRect = (x, y, w, h, r) => {
    ctx.beginPath();
    ctx.moveTo(x + r, y);
    ctx.arcTo(x + w, y, x + w, y + h, r);
    ctx.arcTo(x + w, y + h, x, y + h, r);
    ctx.arcTo(x, y + h, x, y, r);
    ctx.arcTo(x, y, x + w, y, r);
    ctx.closePath();
  };

  roundRect(0, 0, 1440, 1200, 62);
  ctx.clip();
  ctx.fillStyle = ivory;
  ctx.fillRect(0, 0, 1440, 1200);
  roundRect(17, 17, 1406, 1166, 48);
  ctx.clip();
  ctx.lineWidth = 48;
  for (let x = -1200, i = 0; x < 1500; x += 91, i++) {
    ctx.strokeStyle = i % 2 ? rose : '#4384b6';
    ctx.beginPath();
    ctx.moveTo(x, 1200);
    ctx.lineTo(x + 970, 0);
    ctx.stroke();
  }
  roundRect(43, 43, 1354, 1114, 27);
  ctx.fill();
  ctx.save();
  roundRect(70, 70, 1300, 780, 14);
  ctx.clip();
  drawAtWidth(sky, 70, 64, 1300);
  ctx.strokeStyle = ivory;
  ctx.lineWidth = 6;
  ctx.lineCap = 'round';
  ctx.setLineDash([13, 19]);
  ctx.stroke(new Path2D('M50 772 C230 775 346 668 345 585 C346 510 223 555 345 657 C451 744 548 645 672 611'));
  ctx.save();
  ctx.translate(478, 644);
  ctx.rotate(-.28);
  drawAtWidth(letter, -89, -65, 178);
  ctx.restore();
  drawAtWidth(pilot, 601, 118, 754);
  ctx.translate(138, 294);
  ctx.rotate(-.07);
  write('Vé bay', 0, 0, '134px Pacifico', ink);
  write('đôi!', 80, 191, '148px Pacifico', rose);
  ctx.restore();

  ctx.strokeStyle = '#d3c1ab';
  ctx.lineWidth = 3;
  ctx.setLineDash([12, 12]);
  ctx.stroke(new Path2D('M90 892 H1350 M858 925 V1118'));
  write('H À N H   K H Á C H', 121, 978, '900 32px Nunito', '#627084');
  write('Q Anh & Tui', 113, 1084, '900 89px Nunito', ink);
  write('H Ạ N   D Ù N G', 922, 978, '900 32px Nunito', '#627084');
  write('Mãi mãi', 916, 1084, '900 89px Nunito', rose);
  ctx.fillStyle = rose;
  ctx.translate(28, 14);
  ctx.fill(new Path2D('M711 1067 C599 995 680 953 711 994 C744 953 821 995 711 1067Z'));
  const image = await new Promise(resolve => paper.toBlob(resolve, 'image/png'));
  return URL.createObjectURL(image);
}
