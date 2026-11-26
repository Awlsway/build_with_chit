// Execute only the pure old calculation, in memory. No old app/store startup.
import {createRequire} from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
const ref=createRequire('D:/LAN/package.json');
const {buildSync}=ref('esbuild');
// targets.ts reads resources at import time; provide paths to READ-ONLY reference.
process.chdir('D:/LAN');
const bundle=buildSync({entryPoints:['D:/LAN/server/metrics-clinical.ts'],bundle:true,platform:'node',format:'cjs',write:false});
const module={exports:{}};
new Function('require','module','exports','__filename','__dirname',bundle.outputFiles[0].text)(ref,module,module.exports,'D:/LAN/server/metrics-clinical.ts','D:/LAN/server');
const request=JSON.parse(fs.readFileSync(0,'utf8'));
const data=module.exports.computeDashboardMetrics({'01Client':request.rows},undefined,'proof', '2026-11-25T00:00:00Z',request.period);
const kpi=data.kpis.find(k=>k.id==='reach_pwid');
delete kpi.target; // target mapping is outside this selected calculation proof.
delete kpi.achievementRate; // likewise derived from the unselected target.
process.stdout.write(JSON.stringify(kpi));
