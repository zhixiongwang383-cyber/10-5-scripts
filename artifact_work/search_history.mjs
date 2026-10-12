import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";
const p="E:/10.5-脚本/Amazon_US_Selection_Migration_2026-10-05/data/共享查重数据库-美国站_人工待复核补录.xlsx";
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(p));
for (const term of ["chicken diapers","bird diapers","outdoor gear repair","air mattress patch kit"]) {
  const x=await wb.inspect({kind:"match",searchTerm:term,options:{useRegex:false,maxResults:20},summary:term});
  console.log(term, x.ndjson);
}
