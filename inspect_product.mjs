import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const inputPath = "E:/10.5-脚本/shared-direction-database-us-working.xlsx";
const outDir = "E:/10.5-脚本/inspect_output";
await fs.mkdir(outDir, { recursive: true });
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(inputPath));
const sheet = workbook.worksheets.getItem("产品库_ASIN模板");
const used = sheet.getUsedRange();
const target = sheet.getRange("A1:AO25");
const info = {
  usedAddress: used?.address,
  targetAddress: target.address,
  values: target.values,
  formulas: target.formulas,
  displayFormulas: target.displayFormulas,
  tables: (sheet.tables?.items ?? []).map(t => ({ name: t.name, style: t.style, showHeaders: t.showHeaders, showTotals: t.showTotals, showBandedRows: t.showBandedRows, showFilterButton: t.showFilterButton })),
  dataValidations: sheet.dataValidations?.items?.length ?? null,
  conditionalFormattings: sheet.conditionalFormattings?.items?.length ?? null,
  showGridLines: sheet.showGridLines,
};
await fs.writeFile(`${outDir}/product25.json`, JSON.stringify(info, null, 2));
const preview = await workbook.render({ sheetName: "产品库_ASIN模板", range: "A1:AO25", scale: 1, format: "png" });
await fs.writeFile(`${outDir}/product25.png`, new Uint8Array(await preview.arrayBuffer()));
console.log(JSON.stringify({ usedAddress: info.usedAddress, targetAddress: info.targetAddress, tables: info.tables, dataValidations: info.dataValidations, conditionalFormattings: info.conditionalFormattings, showGridLines: info.showGridLines }, null, 2));
