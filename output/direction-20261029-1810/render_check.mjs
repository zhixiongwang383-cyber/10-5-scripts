import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {FileBlob,SpreadsheetFile} from '@oai/artifact-tool';
const base=path.dirname(fileURLToPath(import.meta.url));
const stage=JSON.parse(await fs.readFile(path.join(base,'staged-validation.json'),'utf8'));
const actual=process.argv.includes('--actual');
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(actual?'E:/10.5-脚本/shared-direction-database-us-working.xlsx':stage.staged_path));
for(const [label,start] of [['first',stage.first_row],['last',stage.last_row-1]]){
 const range=`A${start}:K${start+1}`;
 const png=await wb.render({sheetName:'共享查重数据库',range,scale:1,format:'png'});
 await fs.writeFile(path.join(base,`${actual?'actual-':'staged-'}${label}.png`),new Uint8Array(await png.arrayBuffer()));
 console.log(JSON.stringify({range,rendered:true,actual}));
}
