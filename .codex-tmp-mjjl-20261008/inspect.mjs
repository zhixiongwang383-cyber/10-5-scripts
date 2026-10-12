import fs from 'node:fs/promises';
import { FileBlob, SpreadsheetFile } from '@oai/artifact-tool';

const source = 'E:/10.5-脚本/shared-direction-database-us-working.xlsx';
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load(source));
const sheet = wb.worksheets.getItem('共享查重数据库');
const preview = await wb.render({sheetName: sheet.name, range: 'A499:K501', scale: 1, format: 'png'});
await fs.writeFile('E:/10.5-脚本/.codex-tmp-mjjl-20261008/before.png', new Uint8Array(await preview.arrayBuffer()));
const summary = await wb.inspect({kind: 'workbook,sheet,table', maxChars: 3500, tableMaxRows: 3, tableMaxCols: 8});
console.log(summary.ndjson);
const tail = await wb.inspect({kind: 'table', range: "'共享查重数据库'!A499:K501", include: 'values,formulas', tableMaxRows: 3, tableMaxCols: 11, maxChars: 2500});
console.log(tail.ndjson);
