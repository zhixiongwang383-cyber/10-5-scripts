import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const inputPath = "E:/10.5-脚本/shared-direction-database-us-working.xlsx";
const outputPath = "E:/10.5-脚本/shared-direction-database-us-working_rebuilt.xlsx";
const previewPath = "E:/10.5-脚本/inspect_output/product_rebuilt25.png";

const wb = await SpreadsheetFile.importXlsx(await FileBlob.load(inputPath));
console.log("loaded");
const src = wb.worksheets.getItem("产品库_ASIN模板");
const newName = "产品库_ASIN模板_重建";
const existing = wb.worksheets.items.find(s => s.name === newName);
if (existing) throw new Error(`目标工作表已存在：${newName}`);
const dst = wb.worksheets.add(newName);
console.log("sheet-added");

// Copy the complete source content block into a clean worksheet.
const srcBlock = src.getRange("A1:AO303");
const dstBlock = dst.getRange("A1:AO303");
dstBlock.copyFrom(srcBlock, "all");
console.log("copied");

// Keep the same visible sections while keeping the native table limited to the real header/data area.
const merges = ["A1:AO1", "A5:H5", "I5:O5", "P5:V5", "W5:AC5", "AD5:AO5"];
for (const address of merges) {
  try { dst.mergeCells(address); } catch (e) { /* already merged by copyFrom */ }
}

dst.showGridLines = false;
dst.freezePanes.freezeRows(6);
dst.freezePanes.freezeColumns(3);

// Rebuild a correctly-scoped native table. The previous table incorrectly included rows 1:5.
const table = dst.tables.add("A6:AO303", true, "AmazonUSAsinProducts_Rebuilt");
console.log("table-added");
table.style = "TableStyleMedium2";
table.showHeaders = true;
table.showTotals = false;
table.showBandedRows = true;
table.showFilterButton = true;

// Recreate the two useful dropdowns on the full data area.
dst.getRange("M7:M303").dataValidation = {
  rule: { type: "list", values: ["通过", "待复核", "不通过"] },
};
dst.getRange("P7:P303").dataValidation = {
  rule: { type: "list", values: ["是", "否"] },
};

// Use one clean status rule set for the full status column.
const status = dst.getRange("M7:M303");
status.conditionalFormats.add("containsText", {
  text: "通过",
  format: { fill: "#E2F0D9", font: { color: "#008000", bold: true } },
});
console.log("cf1");
status.conditionalFormats.add("containsText", {
  text: "待复核",
  format: { fill: "#FFF2CC", font: { color: "#9C6500", bold: true } },
});
console.log("cf2");
status.conditionalFormats.add("containsText", {
  text: "不通过",
  format: { fill: "#FCE4D6", font: { color: "#C00000", bold: true } },
});
console.log("cf3");

// Clear, predictable widths for the rebuilt sheet.
const widths = {
  A: 8, B: 15, C: 25, D: 24, E: 22, F: 24, G: 18, H: 24,
  I: 10, J: 10, K: 10, L: 11, M: 10, N: 28, O: 48, P: 10, Q: 12,
  R: 34, S: 10, T: 10, U: 10, V: 10, W: 11, X: 11, Y: 12, Z: 12,
  AA: 12, AB: 12, AC: 12, AD: 13, AE: 12, AF: 11, AG: 14, AH: 12,
  AI: 14, AJ: 12, AK: 13, AL: 14, AM: 13, AN: 12, AO: 15,
};
for (const [col, width] of Object.entries(widths)) {
  dst.getRange(`${col}1:${col}303`).format.columnWidth = width;
}
console.log("widths");

// Consistent body presentation; keep source values and formulas untouched.
dst.getRange("A1:AO303").format.font = { name: "Aptos", size: 10, color: "#222222" };
dst.getRange("A1:AO1").format = {
  font: { name: "Aptos", size: 14, bold: true, color: "#1F4E78" },
  horizontalAlignment: "left",
  verticalAlignment: "center",
};
dst.getRange("A1:AO1").format.rowHeight = 24;
dst.getRange("A3:AO3").format = {
  font: { name: "Aptos", size: 9, color: "#666666" },
  verticalAlignment: "center",
  wrapText: true,
};
dst.getRange("A3:AO3").format.rowHeight = 30;
dst.getRange("A5:AO5").format = {
  fill: "#D9EAF7",
  font: { name: "Aptos", size: 10, bold: true, color: "#1F4E78" },
  horizontalAlignment: "center",
  verticalAlignment: "center",
};
dst.getRange("A5:AO5").format.rowHeight = 22;
dst.getRange("A6:AO6").format = {
  fill: "#1F4E78",
  font: { name: "Aptos", size: 10, bold: true, color: "#FFFFFF" },
  horizontalAlignment: "center",
  verticalAlignment: "center",
  wrapText: true,
  borders: { preset: "all", style: "thin", color: "#FFFFFF" },
};
dst.getRange("A6:AO6").format.rowHeight = 32;
dst.getRange("A7:AO303").format.verticalAlignment = "center";
dst.getRange("C7:F303").format.wrapText = true;
dst.getRange("N7:O303").format.wrapText = true;
dst.getRange("R7:R303").format.wrapText = true;
console.log("body-format");

// Number formats for sortable, typed values.
dst.getRange("B3:B3").format.numberFormat = "0.0";
dst.getRange("D3:D3").format.numberFormat = "0.0";
dst.getRange("F3:L3").format.numberFormat = "0.0%";
dst.getRange("I7:I303").format.numberFormat = '"$"#,##0.00';
dst.getRange("J7:J303").format.numberFormat = "#,##0";
dst.getRange("K7:K303").format.numberFormat = "0.0";
dst.getRange("L7:L303").format.numberFormat = "0.0%";
dst.getRange("Q7:Q303").format.numberFormat = '"¥"#,##0.00';
dst.getRange("S7:X303").format.numberFormat = "0.00";
dst.getRange("Y7:AG303").format.numberFormat = '"$"#,##0.00';
dst.getRange("AH7:AH303").format.numberFormat = "0.0%";
dst.getRange("AI7:AI303").format.numberFormat = '"$"#,##0.00';
dst.getRange("AJ7:AJ303").format.numberFormat = "0.0%";
dst.getRange("AK7:AK303").format.numberFormat = "0.00";
dst.getRange("AL7:AM303").format.numberFormat = "0.0%";
dst.getRange("AN7:AN303").format.numberFormat = "0.00";
dst.getRange("AO7:AO303").format.numberFormat = "0.0%";
console.log("number-formats");

wb.recalculate();
console.log("recalculated");

// Verify copied identity/content blocks and the rebuilt table scope.
const srcIdentity = src.getRange("A6:F303").values;
const dstIdentity = dst.getRange("A6:F303").values;
if (JSON.stringify(srcIdentity) !== JSON.stringify(dstIdentity)) {
  throw new Error("复制后的产品身份区域与原表不一致");
}
const copiedTable = (dst.tables?.items ?? []).find(t => t.name === "AmazonUSAsinProducts_Rebuilt");
if (!copiedTable) throw new Error("新产品表未成功建立");

const errors = await wb.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!",
  options: { useRegex: true, maxResults: 50 },
  summary: "rebuilt product sheet formula error scan",
});
const check = await wb.inspect({
  kind: "sheet,table",
  sheetId: newName,
  maxChars: 8000,
  tableMaxRows: 4,
  tableMaxCols: 8,
});
console.log("inspected");
await fs.writeFile(`${previewPath.replace(/\\/g, "/").replace(/\/[^/]+$/, "")}/rebuilt_check.ndjson`, check.ndjson ?? String(check));
await fs.writeFile(`${previewPath.replace(/\\/g, "/").replace(/\/[^/]+$/, "")}/rebuilt_errors.ndjson`, errors.ndjson ?? String(errors));
const preview = await wb.render({ sheetName: newName, range: "A1:AO25", scale: 1, format: "png" });
console.log("rendered");
await fs.writeFile(previewPath, new Uint8Array(await preview.arrayBuffer()));

const out = await SpreadsheetFile.exportXlsx(wb);
await out.save(outputPath);
console.log(JSON.stringify({
  outputPath,
  newSheet: newName,
  tableName: copiedTable.name,
  tableScope: "A6:AO303",
  identityRows: dstIdentity.length - 1,
  errorScan: errors.ndjson ?? String(errors),
}, null, 2));
