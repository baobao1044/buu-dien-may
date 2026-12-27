import { build } from 'esbuild';
import { readFile, writeFile } from 'node:fs/promises';
import { createServer } from 'node:http';

const text = path => readFile(path, 'utf8');
const licensePaths = [
  '@fontsource/nunito/LICENSE', '@fontsource/pacifico/LICENSE',
  'three/LICENSE', 'gltfpack/LICENSE.md',
];
const licenses = (await Promise.all(licensePaths.map(name => text(`node_modules/${name}`)))).join('\n\n');

// A single attachment: no server, network, or loose asset folder needed to read the gift.
async function makePage() {
  const [template, { outputFiles }] = await Promise.all([
    text('src/page.html'),
    build({
      entryPoints: ['src/app.js'],
      bundle: true,
      minify: true,
      legalComments: 'none',
      write: false,
      outdir: 'out',
      target: 'es2021',
      loader: { '.woff2': 'dataurl', '.webp': 'dataurl', '.mp3': 'dataurl', '.glb': 'binary' },
    }),
  ]);
  const bundle = ext => outputFiles.find(file => file.path.endsWith(ext)).text;
  const page = template
    .replace('<!-- styles -->', () => `<style>${bundle('.css')}</style>`)
    .replace('<!-- story -->', () => `<script>${bundle('.js')}</script>`)
    .replace('<!-- licenses -->', () => `<script type="text/plain" id="licenses">${licenses}</script>`);
  await writeFile('index.html', page);
  return page;
}

const html = await makePage();
console.log(`index.html: ${(Buffer.byteLength(html) / 1048576).toFixed(2)} MiB`);

if (process.argv.includes('--serve')) {
  createServer(async (req, res) => {
    if (req.url !== '/' && req.url !== '/index.html') return res.writeHead(404).end();
    try {
      const page = await makePage();
      res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store' }).end(page);
    } catch (err) {
      console.error(err);
      res.writeHead(500).end('Build failed');
    }
  }).listen(5173, '127.0.0.1', () => console.log('http://127.0.0.1:5173'));
}
