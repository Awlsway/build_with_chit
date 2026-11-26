// Experimental read-only process boundary. No HTTP, accounts or domain rules.
import fs from 'node:fs';
import path from 'node:path';
import {createHash} from 'node:crypto';
import MDBReader from 'mdb-reader';

const ALLOWED_MIS = ['CCode','RDate','Risk1','Genders','Age','SPoint'];
const LMIS_TABLES = ['Essential','2Description','5Receive','6Issue','7Consumption'];
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
function inputPath(value, root) {
  const file = fs.realpathSync(value);
  const relative = path.relative(root, file);
  if(relative.startsWith('..') || path.isAbsolute(relative) || path.extname(file).toLowerCase()!=='.accdb') throw Error('Input refused');
  if(fs.statSync(file).size > 64*1024*1024) throw Error('Input exceeds proof limit');
  return file;
}
function read(file,password,tables,isMis) {
  const bytes=fs.readFileSync(file);
  const before=hash(bytes);
  const reader=new MDBReader(bytes,{password});
  const evidence={sha256:before,unchanged:false,schema:{},counts:{}};
  let clients=[];
  for(const name of tables) {
    const table=reader.getTable(name);
    const definitions=table.getColumns();
    const columns=isMis ? ALLOWED_MIS : definitions.map(column=>column.name);
    const rows=table.getData({columns});
    evidence.schema[name]=definitions.filter(column=>columns.includes(column.name)).map(column=>({name:column.name,mdbType:column.type}));
    evidence.counts[name]=rows.length;
    if(isMis)clients=rows;
  }
  if(hash(fs.readFileSync(file))!==before)throw Error('Input changed');
  evidence.unchanged=true;
  return {clients,evidence};
}
async function main() {
try {
  let input='';
  for await (const chunk of process.stdin) {
    input+=chunk.toString('utf8');
    if(Buffer.byteLength(input)>16384)throw Error('Configuration exceeds proof limit');
  }
  const config=JSON.parse(input);
  const root=fs.realpathSync(config.inputRoot);
  const mis=inputPath(config.misPath,root),lmis=inputPath(config.lmisPath,root);
  if(mis===lmis)throw Error('Distinct pair required');
  const m=read(mis,config.misPassword ?? '',['01Client'],true);
  const l=read(lmis,config.lmisPassword ?? '',LMIS_TABLES,false);
  const result=JSON.stringify({ok:true,rows:m.clients,evidence:{mis:m.evidence,lmis:l.evidence,adapter:'node-helper-experiment'}});
  if(Buffer.byteLength(result)>32*1024*1024)throw Error('Output exceeds proof limit');
  process.stdout.write(result);
} catch {
  // Never expose parser exceptions, credentials, source paths or record values.
  process.stdout.write(JSON.stringify({ok:false,code:'access_helper_read_failed'}));
  process.exitCode=1;
}
}
main();
