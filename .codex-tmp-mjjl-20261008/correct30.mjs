import { FileBlob, SpreadsheetFile } from '@oai/artifact-tool';

const source = 'E:/10.5-脚本/shared-direction-database-us-working.xlsx';
const output = 'E:/10.5-脚本/.codex-tmp-mjjl-20261008/corrected30b.xlsx';
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load(source));
const sheet = wb.worksheets.getItem('共享查重数据库');
if (sheet.getRange('B532').values[0][0] !== 'door strike plate') throw new Error('Unexpected direction at row 532');
if (sheet.getRange('D532').values[0][0] !== '纱门锁舌扣板') throw new Error('Unexpected old Chinese direction');
sheet.getRange('D532').values = [['门锁舌扣板']];
wb.recalculate();
const check = await wb.inspect({kind:'table',range:"'共享查重数据库'!A532:K534",include:'values,formulas',tableMaxRows:3,tableMaxCols:11,maxChars:2000});
console.log(check.ndjson);
const xlsx = await SpreadsheetFile.exportXlsx(wb);
await xlsx.save(output);
console.log('SAVED', output);
