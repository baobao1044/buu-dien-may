import {
  CanvasTexture, MeshMatcapMaterial, PerspectiveCamera, Scene, SRGBColorSpace, WebGLRenderer,
} from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import model from '../assets/pilot.glb';
import palette from '../assets/palette.webp';

function lightModel(airplane, strip) {
  // The swatches are lit in Blender, in material-name order. No shadow pass on mobile.
  const surfaces = new Map();
  airplane.traverse(part => {
    if (part.isMesh) surfaces.set(part.material.name, null);
  });
  const size = strip.naturalHeight;
  [...surfaces.keys()].sort().forEach((name, i) => {
    const swatch = document.createElement('canvas');
    swatch.width = swatch.height = size;
    swatch.getContext('2d').drawImage(strip, size * i, 0, size, size, 0, 0, size, size);
    const matcap = new CanvasTexture(swatch);
    matcap.colorSpace = SRGBColorSpace;
    surfaces.set(name, new MeshMatcapMaterial({ matcap, vertexColors: true }));
  });
  airplane.traverse(part => {
    if (part.isMesh) part.material = surfaces.get(part.material.name);
  });
}

export async function createFlight(dialog, reduced) {
  const canvas = dialog.querySelector('canvas');
  const context = canvas.getContext('webgl2', { alpha: true, antialias: true });
  if (!context) throw new Error('WebGL 2 unavailable');
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const strip = new Image();
  strip.src = palette;
  const [{ scene: airplane }] = await Promise.all([loader.parseAsync(model.buffer, ''), strip.decode()]);
  lightModel(airplane, strip);
  const renderer = new WebGLRenderer({ canvas, context, alpha: true, antialias: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.75));

  const scene = new Scene();
  scene.add(airplane);
  const propeller = airplane.getObjectByName('Helix');
  const paw = airplane.getObjectByName('Wave');
  const rest = paw.rotation.z;
  const camera = new PerspectiveCamera(30, 1, .1, 80);
  const controls = new OrbitControls(camera, canvas);
  controls.enablePan = false;
  controls.rotateSpeed = .65;
  controls.dampingFactor = .11;
  controls.minPolarAngle = .12;
  controls.maxPolarAngle = Math.PI - .12;
  controls.target.set(0, .92, 0);

  function fit() {
    const w = canvas.clientWidth;
    const h = canvas.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    const distance = Math.max(3.93, 4.85 / camera.aspect) / Math.tan(Math.PI / 12);
    camera.position.set(.788, .256, .72).setLength(distance).add(controls.target);
    controls.minDistance = distance * .56;
    controls.maxDistance = distance * 1.5;
    controls.update();
    controls.saveState();
    renderer.render(scene, camera);
  }

  let animation;
  function fly(now) {
    const t = now / 1000;
    propeller.rotation.z = t * 4.6;
    paw.rotation.z = rest + Math.sin(t * 3.5) * .16;
    airplane.position.y = Math.sin(t * 1.46) * .07;
    controls.update();
    renderer.render(scene, camera);
    animation = requestAnimationFrame(fly);
  }

  function play() {
    cancelAnimationFrame(animation);
    controls.enableDamping = !reduced.matches;
    if (dialog.open && !document.hidden && !reduced.matches) animation = requestAnimationFrame(fly);
  }
  controls.addEventListener('change', () => {
    if (reduced.matches && dialog.open) renderer.render(scene, camera);
  });
  const observer = new ResizeObserver(fit);
  reduced.addEventListener('change', play);
  document.addEventListener('visibilitychange', play);
  dialog.addEventListener('close', () => {
    observer.disconnect();
    cancelAnimationFrame(animation);
  });
  dialog.querySelector('#reset-view').onclick = () => controls.reset();
  dialog.querySelector('#turn-left').onclick = () => controls.rotateLeft(Math.PI / 6);
  dialog.querySelector('#turn-right').onclick = () => controls.rotateLeft(-Math.PI / 6);
  dialog.addEventListener('keydown', event => {
    const keys = { ArrowLeft: [1, 0], ArrowRight: [-1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1] };
    if (!(event.key in keys)) return;
    event.preventDefault();
    const [x, y] = keys[event.key];
    controls.rotateLeft(x * .24);
    controls.rotateUp(y * .19);
  });
  return {
    show() {
      fit();
      dialog.querySelector('.hangar img').hidden = true;
      dialog.querySelector('#pilot-help').textContent = matchMedia('(pointer: coarse)').matches
        ? 'Kéo để xoay · Chụm hai ngón để thu phóng'
        : 'Kéo để xoay Gấu · Cuộn để thu phóng';
      observer.observe(canvas);
      play();
    },
  };
}
