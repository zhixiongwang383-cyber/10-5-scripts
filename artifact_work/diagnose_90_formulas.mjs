import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load("E:/10.5-脚本/shared-direction-database-us-working.xlsx"));
const s=wb.worksheets.getItem("产品库_ASIN模板");
for(const r of [18,56,57,58,107]){
  console.log(r,JSON.stringify({L:s.getRange("L"+r).formulas,WZ:s.getRange("W"+r+":Z"+r).formulas,ABAO:s.getRange("AB"+r+":AO"+r).formulas}));
}
