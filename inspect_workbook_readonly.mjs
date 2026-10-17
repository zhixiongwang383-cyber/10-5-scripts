import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";
const path = "E:/10.5-脚本/shared-direction-database-us-working.xlsx";
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load(path));
const out = [];
for (const sheet of wb.worksheets.items) {
  const used = sheet.getUsedRange();
  const meta = {name: sheet.name, usedAddress: used?.address ?? null};
  if (used) {
    const maxRows = Math.min(12, used.rowCount ?? 12);
    const maxCols = Math.min(80, used.columnCount ?? 80);
    const vals = sheet.getRangeByIndexes(0, 0, maxRows, maxCols).values;
    meta.values = vals;
  }
  out.push(meta);
}
console.log(JSON.stringify(out, null, 2));
