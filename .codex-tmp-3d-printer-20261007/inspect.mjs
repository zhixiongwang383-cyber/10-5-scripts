import fs from 'node:fs/promises';
import { FileBlob, SpreadsheetFile } from '@oai/artifact-tool';

const source = 'E:/10.5-脚本/shared-direction-database-us-working.xlsx';
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load(source));
const overview = await wb.inspect({
  kind: 'workbook,sheet,table',
  maxChars: 7000,
  tableMaxRows: 5,
  tableMaxCols: 11,
  tableMaxCellChars: 100,
});
console.log(overview.ndjson);
const first = wb.worksheets.getItemAt(0);
console.log('FIRST_SHEET', first.name);
console.log('EXCEL_TABLES', first.tables.items.map((table) => table.name));
console.log('HEADER', JSON.stringify(first.getRange('A6:K7').values));
console.log('LAST', JSON.stringify(first.getRange('A499:K501').values));
const image = await wb.render({ sheetName: first.name, range: 'A495:K500', scale: 1, format: 'png' });
await fs.writeFile('E:/10.5-脚本/.codex-tmp-3d-printer-20261007/before.png', new Uint8Array(await image.arrayBuffer()));
