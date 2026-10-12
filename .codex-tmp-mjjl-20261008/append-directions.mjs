import fs from 'node:fs/promises';
import { FileBlob, SpreadsheetFile } from '@oai/artifact-tool';

const source = 'E:/10.5-脚本/shared-direction-database-us-working.xlsx';
const output = 'E:/10.5-脚本/.codex-tmp-mjjl-20261008/updated.xlsx';
const directions = JSON.parse(await fs.readFile('E:/10.5-脚本/.codex-tmp-mjjl-20261008/directions.json', 'utf8'));
if (directions.length !== 20 || new Set(directions.map((x) => x.keyword)).size !== 20) {
  throw new Error('Expected 20 unique direction keys');
}

const wb = await SpreadsheetFile.importXlsx(await FileBlob.load(source));
const sheet = wb.worksheets.getItem('共享查重数据库');
if (sheet.getRange('A501').values[0][0] !== 495) throw new Error('Unexpected last direction number');
const history = new Set(sheet.getRange('B7:B501').values.map((r) => String(r[0] ?? '').trim().toLowerCase()));
for (const x of directions) if (history.has(x.keyword.trim().toLowerCase())) throw new Error(`Duplicate: ${x.keyword}`);

const rows = directions.map((x, index) => [
  496 + index,
  x.keyword.trim().toLowerCase(),
  x.keyword,
  x.chinese,
  46303,
  46303,
  '利润选品 V4.0·MJJL',
  `MJJL US：该方向有1款${x.band}区产品通过；售价低于$25、2026-09月销>50且<1,000、上架<10个月、筛选毛利>40%。`,
  '待复核',
  'PASS方向；下一步核对产品规格、机型适配、供应商报价及上架合规要求。',
  'MJJL product_research、asin_prediction、asin_detail；2026-10-08；仅记录方向结论，不含ASIN级缓存；筛选毛利非完整到岸净利润。',
]);
sheet.getRange('A502:K521').values = rows;
sheet.getRange('A502:J521').format.fill = '#C3F1C9';
sheet.getRange('A502:K521').format.font = {name: 'Carlito', size: 11};
sheet.getRange('A502:K521').format.rowHeight = 20;
sheet.getRange('A502:A521').format.horizontalAlignment = 'center';
sheet.getRange('D502:E521').format.numberFormat = 'yyyy/m/d;@';
sheet.getRange('F502:F521').format.numberFormat = 'm/d/yy h:mm';
sheet.getRange('I502:I521').format.font = {name: 'Carlito', size: 10, color: '#FF0000'};
sheet.getRange('I502:I521').format.verticalAlignment = 'center';
sheet.getRange('I502:I521').format.wrapText = true;

wb.recalculate();
const check = await wb.inspect({kind: 'table', range: "'共享查重数据库'!A500:K503", include: 'values,formulas', tableMaxRows: 4, tableMaxCols: 11, maxChars: 3500});
console.log('FIRST_ROWS', check.ndjson);
const tail = await wb.inspect({kind: 'table', range: "'共享查重数据库'!A519:K521", include: 'values,formulas', tableMaxRows: 3, tableMaxCols: 11, maxChars: 2700});
console.log('LAST_ROWS', tail.ndjson);
const errors = await wb.inspect({kind: 'match', searchTerm: '#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!', options: {useRegex: true, maxResults: 10}, summary: 'formula error scan', maxChars: 700});
console.log('ERROR_SCAN', errors.ndjson);
const preview = await wb.render({sheetName: sheet.name, range: 'A500:K505', scale: 1, format: 'png'});
await fs.writeFile('E:/10.5-脚本/.codex-tmp-mjjl-20261008/after.png', new Uint8Array(await preview.arrayBuffer()));
const xlsx = await SpreadsheetFile.exportXlsx(wb);
await xlsx.save(output);
console.log('SAVED', output);
