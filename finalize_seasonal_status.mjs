import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";
const path = "E:/10.5-脚本/shared-direction-database-us-working_rebuilt.xlsx";
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load(path));
const sheet = wb.worksheets.getItem("产品库_ASIN模板_重建");
sheet.getRange("M1:M303").format.columnWidth = 18;
wb.recalculate();
const out = await SpreadsheetFile.exportXlsx(wb);
await out.save(path);
console.log(JSON.stringify({ path, statusColumnWidth: 18, status13: sheet.getRange("M13").values[0][0] }));
