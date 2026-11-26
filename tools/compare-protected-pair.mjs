// Baseline comparison ONLY, not the Python ODBC adapter proof.
import {createRequire} from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const ref=createRequire('D:/LAN/package.json');
const MDBReader=ref('mdb-reader').default || ref('mdb-reader');
const loader=fs.readFileSync('D:/LAN/server/data-source-service.ts','utf8');
const password=/password: "([^"]+)"/.exec(loader)[1];
const mis=path.join(root,'.private/inputs/MY6.accdb');
const buffer=fs.readFileSync(mis);
const hash=createHash('sha256').update(buffer).digest('hex');
const reader=new MDBReader(buffer,{password});
const rows=reader.getTable('01Client').getData();
fs.writeFileSync(path.join(root,'.private/inputs/reach-rows.json'),JSON.stringify(rows));
console.log(JSON.stringify({scope:'Node baseline only, not Python ODBC',rows:rows.length,misSha256:hash,passwordAccepted:true}));
