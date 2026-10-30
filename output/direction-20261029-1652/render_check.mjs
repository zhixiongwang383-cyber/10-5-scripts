import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {FileBlob,SpreadsheetFile} from '@oai/artifact-tool';
const base=path.dirname(fileURLToPath(import.meta.url));
const after=process.argv.includes('--after');
const result=after?JSON.parse(await fs.readFile(path.join(base,'result.json'),'utf8')):null;
const history=JSON.parse(await fs.readFile(path.join(base,'history-index.json'),'utf8'));
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load('E:/10.5-脚本/shared-direction-database-us-working.xlsx'));
const last=Math.max(...history.database_records.map(r=>r.row));
const areas=process.argv.includes('--correction')?[['corrected',1327]]:after?[['first',result.written_rows[0]],['last',result.written_rows[1]-1]]:[['before',last-1]];
for(const [label,row] of areas){
 const range=`A${row}:K${row+1}`;
 const png=await wb.render({sheetName:'共享查重数据库',range,scale:1,format:'png'});
 await fs.writeFile(path.join(base,`${label}.png`),new Uint8Array(await png.arrayBuffer()));
 console.log(JSON.stringify({range,rendered:true,label}));
}
