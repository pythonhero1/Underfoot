// Bundles the server code and its database for the browser: npm run build:vercel (after changing src/, migrations/ or anything they use)
import { build } from 'esbuild'; import { copyFileSync, mkdirSync, writeFileSync } from 'node:fs';
mkdirSync('public/local', { recursive: true });
await build({ entryPoints: ['vercel/server.js'], outfile: 'public/local/server.js', bundle: true, minify: true, format: 'esm', target: 'es2022', charset: 'utf8', loader: { '.txt': 'text', '.sql': 'text' }, inject: ['vercel/browser.js'], external: ['fs', 'path', 'crypto'], define: { 'process.env.AI_MODEL': '""' } });
copyFileSync('node_modules/sql.js/dist/sql-wasm-browser.wasm', 'public/local/sqlite.wasm');
writeFileSync('public/local/where.json', '{"server":"here"}\n');
