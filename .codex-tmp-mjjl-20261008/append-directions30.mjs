import fs from 'node:fs/promises';
import { FileBlob, SpreadsheetFile } from '@oai/artifact-tool';

const source = 'E:/10.5-脚本/shared-direction-database-us-working.xlsx';
const outDir = 'E:/10.5-脚本/.codex-tmp-mjjl-20261008';
const directions = JSON.parse(await fs.readFile(`${outDir}/directions30.json`, 'utf8'));
if (directions.length !== 30 || new Set(directions.map(x => x.keyword)).size !== 30) throw new Error('Expected 30 unique directions');

const wb = await SpreadsheetFile.importXlsx(await FileBlob.load(source));
const sheet = wb.worksheets.getItem('共享查重数据库');
if (sheet.getRange('A521').values[0][0] !== 515) throw new Error('Unexpected last direction number');
const history = new Set(sheet.getRange('B7:B521').values.map(r => String(r[0] ?? '').trim().toLowerCase()));
for (const x of directions) if (history.has(x.keyword.trim().toLowerCase())) throw new Error(`Duplicate: ${x.keyword}`);

const rows = directions.map((x, index) => [
  516 + index,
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
sheet.getRange('A522:K551').values = rows;
sheet.getRange('A522:J551').format.fill = '#C3F1C9';
sheet.getRange('A522:K551').format.font = {name: 'Carlito', size: 11};
sheet.getRange('A522:K551').format.rowHeight = 20;
sheet.getRange('A522:A551').format.horizontalAlignment = 'center';
sheet.getRange('D522:E551').format.numberFormat = 'yyyy/m/d;@';
sheet.getRange('F522:F551').format.numberFormat = 'm/d/yy h:mm';
sheet.getRange('I522:I551').format.font = {name: 'Carlito', size: 10, color: '#FF0000'};
sheet.getRange('I522:I551').format.verticalAlignment = 'center';
sheet.getRange('I522:I551').format.wrapText = true;

wb.recalculate();
const check = await wb.inspect({kind: 'table', range: "'共享查重数据库'!A520:K524", include: 'values,formulas', tableMaxRows: 5, tableMaxCols: 11, maxChars: 3500});
console.log('FIRST_ROWS', check.ndjson);
const tail = await wb.inspect({kind: 'table', range: "'共享查重数据库'!A549:K551", include: 'values,formulas', tableMaxRows: 3, tableMaxCols: 11, maxChars: 2700});
console.log('LAST_ROWS', tail.ndjson);
const errors = await wb.inspect({kind: 'match', searchTerm: '#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!', options: {useRegex: true, maxResults: 10}, summary: 'formula error scan', maxChars: 700});
console.log('ERROR_SCAN', errors.ndjson);
const preview = await wb.render({sheetName: sheet.name, range: 'A520:K525', scale: 1, format: 'png'});
await fs.writeFile(`${outDir}/after30.png`, new Uint8Array(await preview.arrayBuffer()));
const xlsx = await SpreadsheetFile.exportXlsx(wb);
await xlsx.save(`${outDir}/updated30.xlsx`);
console.log('SAVED', `${outDir}/updated30.xlsx`);
