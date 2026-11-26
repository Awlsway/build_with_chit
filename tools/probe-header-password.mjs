// Isolated diagnostic: never prints or stores a credential. The existing parser
// exposes legacy database-header passwords; compare native access using that
// metadata to distinguish a configuration issue from an adapter limitation.
import {createRequire} from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {spawnSync} from 'node:child_process';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const ref=createRequire('D:/LAN/package.json');
const MDBReader=ref('mdb-reader').default || ref('mdb-reader');
const loader=fs.readFileSync('D:/LAN/server/data-source-service.ts','utf8');
const configured=/password: "([^"]+)"/.exec(loader)[1];
const buffer=fs.readFileSync(path.join(root,'.private/inputs/MY6.accdb'));
const reader=new MDBReader(buffer,{password:configured});
const headerPassword=reader.getPassword();
const metadata={scope:'private header/configuration diagnostic',headerPasswordPresent:headerPassword!==null,headerMatchesOldConfiguredPassword:headerPassword===configured,headerEngine:buffer.subarray(4,19).toString('ascii').replaceAll('\0','')};
fs.writeFileSync(path.join(root,'docs/ACCESS_HEADER_DIAGNOSTIC.json'),JSON.stringify(metadata,null,2));
const run=spawnSync(path.join(root,'.venv/Scripts/python.exe'),[path.join(root,'tools/probe-access.py')],{cwd:root,env:{...process.env,PROOF_MIS_PASSWORD:headerPassword ?? configured},encoding:'utf8'});
// Suppress raw driver failures. SQL driver messages can contain private context.
console.log(JSON.stringify({...metadata,pythonPairProbeExitCode:run.status}));
if(run.status===0)process.stdout.write(run.stdout);
process.exitCode=run.status ?? 1;
