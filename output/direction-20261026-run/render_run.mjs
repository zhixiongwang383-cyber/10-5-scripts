// Import the actual written workbook and render first/last appended row groups.
// This script never exports or overwrites the workbook.
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { FileBlob, SpreadsheetFile } from '@oai/artifact-tool';

const scriptDir = path.dirname(fileURLToPath(import.meta.url));
const resultPath = process.argv[2] || path.join(scriptDir, 'result.json');
const out = path.dirname(resultPath);
const result = JSON.parse(await fs.readFile(resultPath, 'utf8'));
if (!result.database_written || !result.written_rows) throw new Error('No completed database append to render');
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load(result.database));
const sheet = '共享查重数据库';
const [first, last] = result.written_rows;
console.log((await wb.inspect({ kind: 'region', sheetId: sheet, range: `A${first}:F${Math.min(last,first+5)}`, maxChars: 2800, tableMaxRows: 6, tableMaxCols: 6 })).ndjson);
const groups = [[first, Math.min(last,first+4), 'first']];
if (last > first+4) groups.push([Math.max(first,last-4),last,'last']);
for (const [start,end,label] of groups) {
  for (const [columns,file] of [['A:D','directions'],['H:K','results']]) {
    const [left,right] = columns.split(':');
    const blob = await wb.render({ sheetName: sheet, range: `${left}${start}:${right}${end}`, scale: 1, format: 'png' });
    const filename = `${label}-${file}.png`;
    await fs.writeFile(path.join(out,filename),new Uint8Array(await blob.arrayBuffer()));
    console.log(filename);
  }
}
