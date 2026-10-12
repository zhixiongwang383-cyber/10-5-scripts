import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";
const p="E:/10.5-脚本/Amazon_US_Selection_Migration_2026-10-05/data/共享查重数据库-美国站_人工待复核补录.xlsx";
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(p));
for(const s of wb.worksheets.items){
  const u=s.getUsedRange();
  console.log(JSON.stringify({sheet:s.name,rows:u.rowCount,cols:u.columnCount,preview:s.getRangeByIndexes(0,0,Math.min(8,u.rowCount),Math.min(12,u.columnCount)).values}));
}
