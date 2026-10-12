import fs from 'node:fs/promises';
import { FileBlob, SpreadsheetFile } from '@oai/artifact-tool';

const source = 'E:/10.5-脚本/shared-direction-database-us-working.xlsx';
const output = 'E:/10.5-脚本/.codex-tmp-mjjl-20261008/corrected.xlsx';
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load(source));
const sheet = wb.worksheets.getItem('共享查重数据库');
if (sheet.getRange('B505').values[0][0] !== 'dryer vent hose clamp') throw new Error('Unexpected row 505 key');
if (sheet.getRange('B7:B521').values.some((row) => String(row[0] ?? '').toLowerCase() === 'toilet seat hinge bolts')) {
  throw new Error('Replacement direction already exists');
}

sheet.getRange('B505:D505').values = [[
  'toilet seat hinge bolts',
  'toilet seat hinge bolts',
  '马桶座圈铰链螺栓',
]];
sheet.getRange('H505').values = [[
  'MJJL US：该方向有1款弹性区产品通过；售价低于$25、2026-09月销>50且<1,000、上架<10个月、筛选毛利>40%。',
]];

wb.recalculate();
const check = await wb.inspect({kind: 'table', range: "'共享查重数据库'!A504:K506", include: 'values,formulas', tableMaxRows: 3, tableMaxCols: 11, maxChars: 3000});
console.log('CHECK', check.ndjson);
const errors = await wb.inspect({kind: 'match', searchTerm: '#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!', options: {useRegex: true, maxResults: 5}, summary: 'formula error scan', maxChars: 600});
console.log('ERROR_SCAN', errors.ndjson);
const preview = await wb.render({sheetName: sheet.name, range: 'A503:K506', scale: 1, format: 'png'});
await fs.writeFile('E:/10.5-脚本/.codex-tmp-mjjl-20261008/corrected.png', new Uint8Array(await preview.arrayBuffer()));
const xlsx = await SpreadsheetFile.exportXlsx(wb);
await xlsx.save(output);
console.log('SAVED', output);
