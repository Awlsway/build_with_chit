// Read-only tooling bootstrap, independent helper output in the new project.
import fs from 'node:fs';
import path from 'node:path';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const reference=createRequire('D:/LAN/package.json');
const {buildSync}=reference('esbuild');
const entry=path.join(root,'adapters/access-node/reader.mjs');
const output=path.join(root,'adapters/access-node/dist/reader.cjs');
const result=buildSync({entryPoints:[entry],bundle:true,platform:'node',format:'cjs',target:'node22',nodePaths:['D:/LAN/node_modules'],outfile:output,metafile:true,legalComments:'eof'});
const packages=new Map();
for(const name of Object.keys(result.metafile.inputs)) {
  const file=path.resolve(name);
  if(!file.includes('node_modules'))continue;
  let folder=path.dirname(file);
  while(folder!==path.dirname(folder)) {
    const metadata=path.join(folder,'package.json');
    if(fs.existsSync(metadata)) {
      const pkg=JSON.parse(fs.readFileSync(metadata,'utf8'));
      if(pkg.name && pkg.version) {
        const key=pkg.name+'@'+pkg.version;
        if(!packages.has(key)) {
          const licenses=fs.readdirSync(folder).filter(n=>/^(licen[cs]e|copying|notice)(\.|$)/i.test(n) && fs.statSync(path.join(folder,n)).isFile());
          const destination=path.join(root,'adapters/access-node/dist/licenses',key.replaceAll('/','_'));
          fs.mkdirSync(destination,{recursive:true});
          for(const license of licenses)fs.copyFileSync(path.join(folder,license),path.join(destination,license));
          packages.set(key,{name:pkg.name,version:pkg.version,license:pkg.license,licenseFiles:licenses});
        }
        break;
      }
    }
    folder=path.dirname(folder);
  }
}
const manifest={scope:'experimental helper, not accepted release',nodeVersion:process.version,esbuildVersion:reference('esbuild').version,entrySha256:createHash('sha256').update(fs.readFileSync(entry)).digest('hex'),bundleSha256:createHash('sha256').update(fs.readFileSync(output)).digest('hex'),externalImports:Object.values(result.metafile.outputs).flatMap(o=>o.imports.filter(i=>i.external).map(i=>i.path)),packages:[...packages.values()]};
fs.writeFileSync(path.join(root,'docs/ACCESS_HELPER_BUILD.json'),JSON.stringify(manifest,null,2));
console.log('Built isolated Access helper and copied third-party license files; packages:',packages.size);
