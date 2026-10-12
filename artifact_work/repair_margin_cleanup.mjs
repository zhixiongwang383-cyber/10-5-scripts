import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";
const path="E:/10.5-脚本/shared-direction-database-us-working.xlsx";
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(path));
const s=wb.worksheets.getItem("产品库_ASIN模板");
const deleted=[7,8,10,11,14,15,16,107];
for(const row of deleted){
  s.getRange("L"+row).values=[[null]];
  s.getRange("W"+row+":AO"+row).values=[Array(19).fill(null)];
}
for(const row of [9,12,13,17]){
  s.getRange("AK"+row).formulas=[[`=IF(AND(ISNUMBER(AI${row}),ISNUMBER(Y${row}),ISNUMBER(Z${row})),IF(Y${row}+Z${row}>0,AI${row}/(Y${row}+Z${row}),""),"")`]];
  s.getRange("AN"+row).formulas=[[`=IF(AND(ISNUMBER(AG${row}),ISNUMBER(I${row}),ISNUMBER(AL${row}),ISNUMBER(Y${row}),ISNUMBER(Z${row})),IF(Y${row}+Z${row}>0,(AG${row}-I${row}*AL${row})/(Y${row}+Z${row}),""),"")`]];
}
wb.recalculate();
const f=await wb.inspect({kind:"formula",sheetId:"产品库_ASIN模板",range:"L7:AO8",maxChars:1200,options:{maxResults:25}});
console.log(f.ndjson);
const out=await SpreadsheetFile.exportXlsx(wb);
await out.save(path);
console.log(JSON.stringify({output:path,deletedFormulaRows:deleted,guardedRows:[9,12,13,17]}));
