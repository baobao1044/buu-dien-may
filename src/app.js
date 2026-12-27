import './style.css';
import pilot from '../assets/pilot.webp';
import sky from '../assets/sky.webp';
import mail from '../assets/mail.webp';
import heart from '../assets/heart.webp';
import letter from '../assets/letter.webp';
import jar from '../assets/jar.webp';
import bouquet from '../assets/bouquet.webp';
import score from '../assets/score.mp3';
import { makeTicket } from './ticket.js';

const $ = selector => document.querySelector(selector);
const art = { pilot, sky, mail, heart, letter, jar, bouquet };
const gift = $('#gift');
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
const chapters = $('#chapters');
const viewer = $('#viewer');
const pages = [...document.querySelectorAll('.pages section')];
const objects = document.querySelectorAll('.object');
const last = pages.length - 1;
let step = 0;

for (const img of document.querySelectorAll('[data-art]')) {
  img.src = art[img.dataset.art];
}

function icon(name) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('aria-hidden', 'true');
  svg.innerHTML = `<use href="#${name}"/>`;
  return svg;
}

const stops = pages.map(({ dataset }, index) => {
  const number = String(index + 1).padStart(2, '0');
  const dot = document.createElement('button');
  dot.setAttribute('aria-label', `Chương ${index + 1}: ${dataset.title}`);
  dot.title = dataset.title;
  dot.append(icon('heart'));
  dot.onclick = () => go(index);
  $('.stops').append(dot);

  const link = document.createElement('button');
  const thumb = new Image();
  thumb.alt = '';
  thumb.src = art[dataset.thumb];
  link.dataset.number = number;
  link.append(thumb, dataset.title, icon('heart'));
  link.onclick = () => {
    chapters.close();
    go(index);
  };
  $('.chapter-links').append(link);
  return { dot, link };
});

function go(index) {
  if (index < 0 || index > last) return;
  const changing = index !== step;
  step = index;
  gift.dataset.step = step;
  pages.forEach((page, i) => {
    const active = step === i;
    page.hidden = !active;
    objects[i].hidden = !active;
    const { dot, link } = stops[i];
    dot.toggleAttribute('data-visited', i < step);
    for (const button of [dot, link]) {
      if (active) button.setAttribute('aria-current', 'step');
      else button.removeAttribute('aria-current');
    }
  });
  $('#back').disabled = step === 0;
  $('#forward').disabled = step === last;
  if (!changing) return;
  gift.classList.add('turning');
  pages[step].querySelector('h1').focus({ preventScroll: true });
  window.scrollTo(0, 0);
  if (step === last) {
    burst(innerWidth * .22, innerHeight * .96, 32, innerHeight);
    burst(innerWidth * .79, innerHeight * .96, 32, innerHeight);
  }
}

go(0);
for (const button of document.querySelectorAll('[data-next], #forward')) {
  button.onclick = () => go(step + 1);
}
$('#back').onclick = () => go(step - 1);
$('.brand').onclick = $('.again').onclick = () => {
  for (const button of [$('#letter'), $('#flowers')]) {
    if (button.getAttribute('aria-pressed') === 'true') toggleNote(button);
  }
  line = 0;
  $('#flirt').textContent = lines[line];
  go(0);
};
$('#menu-open').onclick = () => chapters.showModal();
for (const dialog of [chapters, viewer]) {
  dialog.querySelector('.dismiss').onclick = () => dialog.close();
  dialog.onclick = event => {
    if (event.target === dialog) dialog.close();
  };
}
document.addEventListener('keydown', event => {
  if (event.altKey || event.ctrlKey || event.metaKey || chapters.open || viewer.open) return;
  if (event.key === 'ArrowLeft') go(step - 1);
  if (event.key === 'ArrowRight') go(step + 1);
});

let start;
gift.addEventListener('touchstart', event => {
  start = event.touches.length === 1 ? event.touches[0] : null;
}, { passive: true });
gift.addEventListener('touchend', event => {
  if (!start) return;
  const dx = event.changedTouches[0].clientX - start.clientX;
  const dy = event.changedTouches[0].clientY - start.clientY;
  start = null;
  if (Math.abs(dx) > Math.max(54, Math.abs(dy) * 1.6)) go(step + (dx < 0 ? 1 : -1));
}, { passive: true });

let toastTimer;
function toast(message) {
  const notice = $('#toast');
  notice.textContent = message;
  notice.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { notice.hidden = true; }, 3500);
}

const music = new Audio();
music.loop = true;
music.volume = .65;
music.preload = 'none';
music.src = score;
const audioButton = $('.audio-toggle');
function showMusicState() {
  audioButton.setAttribute('aria-pressed', String(!music.paused));
  $('.audio-label').textContent = music.paused ? 'Bật nhạc' : 'Tắt nhạc';
}
music.onplay = music.onpause = showMusicState;
audioButton.onclick = async () => {
  if (!music.paused) return music.pause();
  try {
    await music.play();
  } catch (error) {
    if (error.name !== 'AbortError') toast('Chưa phát được nhạc. Cậu thử mở trang bằng trình duyệt nhé.');
    showMusicState();
  }
};

function toggleNote(button) {
  const open = button.getAttribute('aria-pressed') !== 'true';
  button.setAttribute('aria-pressed', String(open));
  const isLetter = button.id === 'letter';
  const text = button.querySelector('.postscript, .flower-note').textContent.trim();
  const label = isLetter ? 'Lật thư' : open ? 'Cất hoa' : 'Nhận hoa';
  button.querySelector('.hint').lastChild.textContent = ` ${label}`;
  button.setAttribute('aria-label', open ? `${text} ${label}` : label);
  if (open) burstAt(button, 16);
}
for (const button of [$('#letter'), $('#flowers')]) {
  button.onclick = () => toggleNote(button);
}

const lines = [
  $('#flirt').textContent,
  '“Tui tính bớt ăn ngọt rồi. Ai dè cậu gọi một tiếng ‘bồ ơi’, thế là bể kế hoạch.”',
  '“Gu tui hồi trước dài lắm. Giờ viết gọn lại, vừa đúng bốn chữ cái: Q Anh.”',
  '“Dự báo chiều nay có mưa. Riêng chỗ tui, sáng trưa chiều tối đều có nhớ cậu.”',
  '“Tui không thích đi đường vòng. Trừ cái vòng tay cậu.”',
  '“Tui mượn cậu một cái ôm nha. Mai gặp, tui trả cả vốn lẫn lời.”',
  '“Người ta lên mây cần máy bay. Tui thì chỉ cần Q Anh cười một cái.”',
  '“Đường thẳng với đường cong, đố cậu tui thích đường nào? Đường về chung với cậu á.”',
];
let line = 0;
$('#jar').onclick = () => {
  line = (line + 1) % lines.length;
  $('#flirt').textContent = lines[line];
  if (!reduced.matches) {
    $('#jar .figure').animate(
      [0, -10, 12, -6, 4, 0].map(angle => ({ rotate: `${angle}deg` })),
      { duration: 560, easing: 'ease-in-out' },
    );
    $('#flirt').animate([{ opacity: .25, translate: '0 8px' }, { opacity: 1, translate: '0' }], 380);
  }
  burstAt($('#jar'), 11);
};

function burstAt(element, count) {
  const rect = element.getBoundingClientRect();
  burst(rect.x + rect.width / 2, rect.y + rect.height * .4, count, rect.height * .52);
}

function burst(x, y, count, distance) {
  if (reduced.matches) return;
  const colors = ['#ff475f', '#ff809e', '#fff2ac', '#fffef1', '#ff5c73'];
  for (let i = 0; i < count; i++) {
    const piece = icon(i % 3 ? 'heart' : 'twinkle');
    const size = 11 + Math.random() * 19;
    Object.assign(piece.style, {
      left: `${x}px`, top: `${y}px`, width: `${size}px`, height: `${size}px`,
      color: colors[i % colors.length],
    });
    $('.effects').append(piece);
    const dx = (Math.random() - .5) * distance * 1.38;
    const dy = (.35 + Math.random() * .65) * distance;
    const motion = piece.animate([
      { opacity: 0, transform: 'scale(.3)' },
      { opacity: 1, offset: .12 },
      { opacity: 1, offset: .66, transform: `translate(${dx * .8}px, ${-dy}px) rotate(${dx}deg)` },
      { opacity: 0, transform: `translate(${dx}px, ${-dy * .77}px) rotate(${dx * 1.4}deg) scale(.65)` },
    ], { duration: 850 + distance + Math.random() * 680, delay: Math.random() * 220, easing: 'ease-out', fill: 'both' });
    motion.onfinish = () => piece.remove();
  }
}

const stars = [[7, 28, 20], [26, 15, 12], [41, 12, 23], [4, 59, 16], [31, 74, 23],
  [94, 20, 17], [85, 11, 12], [96, 50, 20], [55, 87, 14], [79, 76, 19]];
for (let i = 0; i < 48; i++) {
  const [x, y, size] = stars[i] || [Math.random() * 100, Math.random() * 91, 1.3 + Math.random() * 3.2];
  const star = stars[i] ? icon('twinkle') : document.createElement('i');
  Object.assign(star.style, {
    left: `${x}%`, top: `${y}%`, width: `${size}px`, height: `${size}px`,
    animationDelay: `${-i * .57}s`,
  });
  $('.sparkles').append(star);
}
const artwork = $('.artwork');
gift.addEventListener('pointermove', event => {
  if (reduced.matches || event.pointerType !== 'mouse') return;
  artwork.style.setProperty('--dx', `${(event.clientX / innerWidth - .5) * 18}px`);
  artwork.style.setProperty('--dy', `${(event.clientY / innerHeight - .5) * 14}px`);
});
gift.addEventListener('pointerleave', () => {
  artwork.style.removeProperty('--dx');
  artwork.style.removeProperty('--dy');
});

let flight;
$('#pilot').onclick = async () => {
  viewer.showModal();
  $('.viewer-panel').style.backgroundImage = `linear-gradient(#ffffff4d, #ffffff29),url("${sky}")`;
  try {
    flight ??= import('./viewer.js').then(module => module.createFlight(viewer, reduced));
    const session = await flight;
    if (viewer.open) session.show();
  } catch {
    $('#pilot-help').textContent = 'Trình duyệt này chỉ xem được ảnh tĩnh của Gấu.';
    $('.rotator').hidden = true;
    $('.hangar canvas').hidden = true;
  }
};

const save = $('#save-ticket');
makeTicket($('.sky > img'), $('#pilot .figure'), $('.airletter')).then(url => {
  $('#ticket').src = url;
  save.href = url;
}).catch(() => {
  save.hidden = true;
  $('#ticket').src = pilot;
});
save.onclick = () => {
  if (!save.href) toast('Gấu đang in vé, chờ một xíu nha!');
};
