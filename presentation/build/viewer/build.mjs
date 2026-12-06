// Bundle viewer.js + three.js and inline the CAD meshes -> ../../assets/cad_viewer.html (works from file://).
import { build } from 'esbuild';
import { readFileSync, writeFileSync } from 'node:fs';

const res = await build({ entryPoints: ['viewer.js'], bundle: true, minify: true, format: 'iife', write: false, legalComments: 'none' });
const js = res.outputFiles[0].text;
const parts = readFileSync('cad_parts.json', 'utf8');
const bin = readFileSync('cad_parts.bin').toString('base64');
const html = readFileSync('template.html', 'utf8')
  .replace('/*PARTS*/', () => JSON.stringify(JSON.parse(parts)))
  .replace('/*BIN*/', () => bin)
  .replace('/*BUNDLE*/', () => js.replace(/<\/script/g, '<\\/script'));
writeFileSync('../../assets/cad_viewer.html', html);
console.log(`cad_viewer.html: ${(html.length / 1e6).toFixed(2)} MB`);
