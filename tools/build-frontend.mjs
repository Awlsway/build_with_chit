// Offline bootstrap: read installed reference tooling; write only in LAN2.
// A clean dependency installation remains a release gate.
import {createRequire} from 'node:module';
import {fileURLToPath,pathToFileURL} from 'node:url';
import path from 'node:path';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const ref=createRequire('D:/LAN/package.json');
const {build}=await import(pathToFileURL(ref.resolve('vite')).href);
const tailwind=(await import(pathToFileURL(ref.resolve('@tailwindcss/vite')).href)).default;
await build({root:path.join(root,'frontend'),configFile:false,plugins:[tailwind()],resolve:{alias:{'react-dom/client':ref.resolve('react-dom/client'),'react/jsx-runtime':ref.resolve('react/jsx-runtime'),react:ref.resolve('react'),tailwindcss:path.dirname(ref.resolve('tailwindcss/package.json'))}},build:{outDir:'dist',emptyOutDir:true}});
