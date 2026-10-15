import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const inputPath = "E:/10.5-脚本/shared-direction-database-us-working.xlsx";
const outDir = "E:/10.5-脚本/inspect_output";
await fs.mkdir(outDir, { recursive: true });
const input = await FileBlob.load(inputPath);
const workbook = await SpreadsheetFile.importXlsx(input);

const summary = await workbook.inspect({
  kind: "workbook,sheet,table",
  maxChars: 20000,
  tableMaxRows: 8,
  tableMaxCols: 12,
  tableMaxCellChars: 120,
});
await fs.writeFile(`${outDir}/summary.ndjson`, summary.ndjson ?? String(summary));

const sheets = workbook.worksheets.items;
const sheetMeta = [];
for (const sheet of sheets) {
  const used = sheet.getUsedRange();
  let address = null;
  let values = null;
  let formulas = null;
  if (used) {
    address = used.address;
    values = used.values;
    formulas = used.formulas;
  }
  const tables = (sheet.tables?.items ?? []).map(t => ({ name: t.name, style: t.style, showHeaders: t.showHeaders, showTotals: t.showTotals }));
  sheetMeta.push({ name: sheet.name, sheetId: sheet.sheetId, usedAddress: address, tables, values, formulas });
  if (used) {
    const png = await workbook.render({ sheetName: sheet.name, autoCrop: "all", scale: 1, format: "png" });
    await fs.writeFile(`${outDir}/${sheet.name.replace(/[\\/:*?"<>|]/g, "_")}.png`, new Uint8Array(await png.arrayBuffer()));
  }
}
await fs.writeFile(`${outDir}/sheets.json`, JSON.stringify(sheetMeta, null, 2));
console.log(JSON.stringify({ sheets: sheetMeta.map(s => ({ name: s.name, usedAddress: s.usedAddress, tables: s.tables })) }, null, 2));
