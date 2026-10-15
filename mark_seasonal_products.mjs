import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const path = "E:/10.5-脚本/shared-direction-database-us-working_rebuilt.xlsx";
const previewPath = "E:/10.5-脚本/inspect_output/product_seasonal_status15.png";
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load(path));
const sheet = wb.worksheets.getItem("产品库_ASIN模板_重建");

const seasonalAsins = [
  "B0GF5XN3ZX", // weed eater handle extension, explicit spring/summer note
  "B0GF63G2GL", // fishing line spooler
  "B0G52BBHCD", // pool pump hose connector
  "B0H2Q796ZQ", // fall / Thanksgiving bulletin board decorations
  "B0FHQ6CPKS", // Halloween yard decorations
  "B0G6F1TYQ3", // garden sprayer wand replacement
  "B0F9K18M22", // porch goose outfits, explicit highly seasonal note
  "B0HF4L4QM4", // lawn mower air filter
  "B0H26X8XD7", // fishing rod tip repair kit
  "B0HJGRGSN9", // garden hose pressure nozzle
  "B0HJ1GFM8W", // Christmas tree kit
];
const statusValue = "季节性-暂时不做";
const data = sheet.getRange("A7:O303").values;
const rows = [];
for (let i = 0; i < data.length; i++) {
  const asin = data[i]?.[1];
  if (seasonalAsins.includes(asin)) rows.push(i + 7);
}
if (rows.length !== seasonalAsins.length) {
  throw new Error(`季节性产品匹配数量异常：匹配到 ${rows.length} 行，预期 ${seasonalAsins.length} 行`);
}

// Add the fourth status to the dropdown and mark all selected products.
sheet.getRange("M7:M303").dataValidation = {
  rule: { type: "list", values: ["通过", "待复核", "不通过", statusValue] },
};
for (const row of rows) {
  const cell = sheet.getRange(`M${row}`);
  cell.values = [[statusValue]];
  cell.format = {
    fill: "#F4CCCC",
    font: { color: "#C00000", bold: true },
    horizontalAlignment: "center",
    verticalAlignment: "center",
  };
}

// Keep the red appearance dynamic for future manual selections of this status.
sheet.getRange("M7:M303").conditionalFormats.add("containsText", {
  text: statusValue,
  format: { fill: "#F4CCCC", font: { color: "#C00000", bold: true } },
});

wb.recalculate();
const verify = await wb.inspect({
  kind: "table",
  sheetId: "产品库_ASIN模板_重建",
  range: "A6:O303",
  include: "values,formulas",
  tableMaxRows: 5,
  tableMaxCols: 15,
  maxChars: 6000,
});
const statusCheck = rows.map(row => ({ row, asin: sheet.getRange(`B${row}`).values[0][0], status: sheet.getRange(`M${row}`).values[0][0] }));
const errors = await wb.inspect({
  kind: "match",
  sheetId: "产品库_ASIN模板_重建",
  searchTerm: "#REF!|#DIV/0!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!",
  options: { useRegex: true, maxResults: 50 },
  summary: "seasonal status edit formula error scan",
});
const preview = await wb.render({ sheetName: "产品库_ASIN模板_重建", range: "A6:O20", scale: 1, format: "png" });
await fs.writeFile(previewPath, new Uint8Array(await preview.arrayBuffer()));
await fs.writeFile("E:/10.5-脚本/inspect_output/seasonal_status_check.json", JSON.stringify({statusCheck, errors: errors.ndjson ?? String(errors), verify: verify.ndjson ?? String(verify)}, null, 2));

const out = await SpreadsheetFile.exportXlsx(wb);
await out.save(path);
console.log(JSON.stringify({ path, statusValue, rows, statusCheck, errorScan: errors.ndjson ?? String(errors) }, null, 2));
