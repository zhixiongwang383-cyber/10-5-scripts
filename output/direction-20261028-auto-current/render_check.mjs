import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {FileBlob,SpreadsheetFile} from '@oai/artifact-tool';
const base=path.dirname(fileURLToPath(import.meta.url));
const result=JSON.parse(await fs.readFile(path.join(base,'result.json'),'utf8'));
if(!result.database_written) throw new Error('No completed workbook import to inspect');
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(result.database));
for(const [label,row] of [['first',result.written_rows[0]],['last',Math.max(result.written_rows[0],result.written_rows[1]-1)]]){
  const range=`A${row}:K${Math.min(row+1,result.written_rows[1])}`;
  const png=await wb.render({sheetName:'共享查重数据库',range,scale:1,format:'png'});
  await fs.writeFile(path.join(base,`new-rows-${label}.png`),new Uint8Array(await png.arrayBuffer()));
  console.log(JSON.stringify({label,range,rendered:true}));
}
