import fs from 'node:fs/promises';
import { FileBlob, SpreadsheetFile } from '@oai/artifact-tool';

const inputPath = 'E:/10.5-脚本/shared-direction-database-us-working.xlsx';
const outDir = 'E:/10.5-脚本/artifact_work';
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load(inputPath));
const summary = await wb.inspect({kind:'workbook,sheet,table', maxChars:12000, tableMaxRows:8, tableMaxCols:16, tableMaxCellChars:120});
await fs.writeFile(`${outDir}/db_style_before.inspect.ndjson`, summary.ndjson ?? String(summary));
for (const s of wb.worksheets.items) {
  const used = s.getUsedRange();
  const rows = Math.min(25, used?.rowCount ?? 1);
  const cols = Math.min(18, used?.columnCount ?? 1);
  const sample = await wb.inspect({kind:'table', sheetId:s.name, range:`A1:${String.fromCharCode(64+Math.min(cols,26))}${rows}`, include:'values,formulas', tableMaxRows:rows, tableMaxCols:cols, maxChars:12000});
  await fs.writeFile(`${outDir}/db_style_before_${s.name.replace(/[^A-Za-z0-9_-]/g,'_')}.ndjson`, sample.ndjson ?? String(sample));
  const preview = await wb.render({sheetName:s.name, autoCrop:'all', scale:1, format:'png'});
  await fs.writeFile(`${outDir}/db_style_before_${s.name.replace(/[^A-Za-z0-9_-]/g,'_')}.png`, new Uint8Array(await preview.arrayBuffer()));
}
console.log(JSON.stringify(wb.worksheets.items.map(s=>({name:s.name, used:s.getUsedRange()?.address, rows:s.getUsedRange()?.rowCount, cols:s.getUsedRange()?.columnCount, tables:s.tables.items.map(t=>({name:t.name,style:t.style,range:t.getRange()?.address}))}))));
