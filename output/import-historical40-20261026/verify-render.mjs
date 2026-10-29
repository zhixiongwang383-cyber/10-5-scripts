import fs from 'node:fs/promises';
import path from 'node:path';
import { FileBlob, SpreadsheetFile } from '@oai/artifact-tool';

const root = process.cwd();
const out = path.join(root, 'output/import-historical40-20261026');
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load(path.join(root, 'shared-direction-database-us-working.xlsx')));
const name = '共享查重数据库';
console.log((await wb.inspect({kind:'region',sheetId:name,range:'A786:F794',maxChars:2200,tableMaxRows:9,tableMaxCols:6})).ndjson);
for (const [range, filename] of [['A786:D794','new-directions.png'],['H786:K794','review-notes.png']]) {
  const blob = await wb.render({sheetName:name,range,scale:1,format:'png'});
  await fs.writeFile(path.join(out,filename),new Uint8Array(await blob.arrayBuffer()));
  console.log(filename);
}
