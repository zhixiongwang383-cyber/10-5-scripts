import fs from 'node:fs/promises';
import { FileBlob, SpreadsheetFile } from '@oai/artifact-tool';

const source = 'E:/10.5-脚本/shared-direction-database-us-working.xlsx';
const output = 'E:/10.5-脚本/.codex-tmp-3d-printer-20261007/updated.xlsx';
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load(source));
const sheet = wb.worksheets.getItem('共享查重数据库');
const rows = sheet.getRange('B7:B500').values.map((row) => String(row[0] ?? '').trim().toLowerCase());
const key = '3d printer accessories';
if (rows.includes(key)) throw new Error(`Direction key already exists: ${key}`);
if (sheet.getRange('A500').values[0][0] !== 494) throw new Error('Unexpected last direction number');
const table = sheet.tables.items.find((item) => item.name === 'SharedDedupTable');
if (!table) throw new Error('SharedDedupTable missing');

sheet.getRange('A501:K501').copyFrom(sheet.getRange('A500:K500'), 'all');
sheet.getRange('A501:K501').values = [[
  495,
  key,
  '3D printer accessories',
  '3D打印机配件',
  46302,
  46302,
  '利润选品 V4.0',
  'Sorftime US ASIN级筛选：20款PASS；覆盖喷嘴、打印平台、PTFE导料管、维护工具；价格$5–40、月销>50且<1,000、上架<10个月、筛选毛利>40%。',
  '待复核',
  '20款符合V4.0硬门槛；采购前逐项核对机型适配与套装构成；电控板、加热器、液体/胶水、耗材及整机未纳入。',
  'Sorftime US；2026-10-07；筛选毛利=1-FBA/售价-15%佣金-8%退货预留-头程/售价；非完整到岸净利润。',
]];
sheet.getRange('A501:J501').format.fill = '#C3F1C9';
sheet.getRange('A501:K501').format.font = {name: 'Carlito', size: 11};
sheet.getRange('A501:K501').format.rowHeight = 20;
sheet.getRange('A501').format.horizontalAlignment = 'center';
sheet.getRange('D501:E501').format.numberFormat = 'yyyy/m/d;@';
sheet.getRange('F501').format.numberFormat = 'm/d/yy h:mm';
sheet.getRange('I501').format.font = {name: 'Carlito', size: 10, color: '#FF0000'};
sheet.getRange('I501').format.verticalAlignment = 'center';
sheet.getRange('I501').format.wrapText = true;

wb.recalculate();
const check = await wb.inspect({kind: 'table', range: "'共享查重数据库'!A499:K501", include: 'values,formulas', tableMaxRows: 3, tableMaxCols: 11, maxChars: 4000});
console.log('ROW_CHECK', check.ndjson);
const errors = await wb.inspect({kind: 'match', searchTerm: '#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!', options: {useRegex: true, maxResults: 20}, summary: 'final formula error scan', maxChars: 1500});
console.log('ERROR_SCAN', errors.ndjson);
const preview = await wb.render({sheetName: sheet.name, range: 'A497:K501', scale: 1, format: 'png'});
await fs.writeFile('E:/10.5-脚本/.codex-tmp-3d-printer-20261007/after.png', new Uint8Array(await preview.arrayBuffer()));
const xlsx = await SpreadsheetFile.exportXlsx(wb);
await xlsx.save(output);
console.log('SAVED', output);
