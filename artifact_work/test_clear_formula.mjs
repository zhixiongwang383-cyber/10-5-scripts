import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load("E:/10.5-脚本/shared-direction-database-us-working.xlsx"));
const s=wb.worksheets.getItem("产品库_ASIN模板");
for(const mode of ["values","formulas"]){
  const cell=s.getRange(mode==="values"?"L7":"W7");
  if(mode==="values") cell.values=[[null]];
  else cell.formulas=[[""]];
}
const f=await wb.inspect({kind:"formula",sheetId:"产品库_ASIN模板",range:"L7:W7",maxChars:2000,options:{maxResults:30}});
console.log(f.ndjson);
