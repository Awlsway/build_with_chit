// Read-only baseline capture. Raw tables stay in ignored private storage.
import fs from 'node:fs';
import path from 'node:path';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const reference=createRequire('D:/LAN/package.json');
const MDBReader=reference('mdb-reader').default || reference('mdb-reader');
const source=fs.readFileSync('D:/LAN/server/data-source-service.ts','utf8');
const password=/password: "([^"]+)"/.exec(source)[1];
const output={mis:{},lmis:{}};
for(const [group,file,secret,tables] of [['mis','MY6',password,['01Client']],['lmis','LMY6','',['Essential','2Description','5Receive','6Issue','7Consumption']]]) {
 const reader=new MDBReader(fs.readFileSync(path.join(root,'.private/inputs',file+'.accdb')),{password:secret});
 for(const table of tables)output[group][table]=reader.getTable(table).getData();
}
fs.writeFileSync(path.join(root,'.private/inputs/ado-reference-tables.json'),JSON.stringify(output));
console.log('Captured six reference tables privately; no row values exported to logs.');
