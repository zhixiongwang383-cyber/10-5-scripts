import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load("E:/10.5-脚本/shared-direction-database-us-working.xlsx"));
for(const query of ["range.delete","worksheet.deleteRows","worksheet.images"]){
  console.log(query,wb.help(query,{include:"index,examples,notes",maxChars:4500}).ndjson);
}
console.log("search",wb.help("*",{search:"delete.*image|remove.*image|deleteRows|range.delete|delete.*row",include:"index,examples,notes",maxChars:5000}).ndjson);
