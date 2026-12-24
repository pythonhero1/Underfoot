// Bundles the front page's 3D walk: npm run build:walk
import { build } from 'esbuild';
await build({ entryPoints: ['walk/walk.js'], outfile: 'public/walk.js', bundle: true, minify: true, format: 'esm', target: 'es2022', charset: 'utf8' }); console.log('walk built');
