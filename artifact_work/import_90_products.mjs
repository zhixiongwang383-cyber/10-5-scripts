import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const root = "E:/10.5-脚本";
const path = root + "/shared-direction-database-us-working.xlsx";
const dataPath = root + "/artifact_work/import_90_products_data.json";
const data = JSON.parse(await fs.readFile(dataPath, "utf8"));
if (data.length !== 90 || new Set(data.map(x => x.asin)).size !== 90) {
  throw new Error("Source must contain 90 distinct ASINs.");
}
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load(path));
const ws = wb.worksheets.getItem("产品库_ASIN模板");
const previewMode = process.argv.includes("--preview");
if (previewMode) {
  const blob = await wb.render({ sheetName: "产品库_ASIN模板", range: "A13:V20", scale: 1, format: "png" });
  const previewPath = root + "/artifact_work/import_90_before.png";
  await fs.writeFile(previewPath, new Uint8Array(await blob.arrayBuffer()));
  console.log(JSON.stringify({ previewPath, existing: ws.getRange("A7:V18").values.slice(-3) }));
  process.exit(0);
}

const existing = new Set(ws.getRange("B7:B56").values.map(row => String(row[0] || "").trim().toUpperCase()).filter(Boolean));
const clashes = data.map(x => x.asin).filter(asin => existing.has(asin));
if (clashes.length) throw new Error("Existing ASIN collision: " + clashes.join(","));
const directionValues = wb.worksheets.getItem("共享查重数据库").getRange("B7:B551").values;
const directions = new Set(directionValues.map(row => String(row[0] || "").trim().toLowerCase()).filter(Boolean));
const start = 18, end = 107;
if (ws.getRange("B18:B107").values.some(row => row[0])) throw new Error("Target area is not empty.");

// Rows 18–56 already have protected formulas and styles. Extend the same row pattern.
ws.getRange("A57:AO107").copyFrom(ws.getRange("A56:AO56"), "all");
const templateL = ws.getRange("L56").formulas[0][0];
const templateWZ = ws.getRange("W56:Z56").formulas[0];
const templateABAO = ws.getRange("AB56:AO56").formulas[0];
const adapt = (formula, row) => typeof formula === "string" ? formula.replace(/56\b/g, String(row)) : formula;
ws.getRange("L57:L107").formulas = Array.from({length: 51}, (_,i) => [adapt(templateL, i+57)]);
ws.getRange("W57:Z107").formulas = Array.from({length: 51}, (_,i) => templateWZ.map(f => adapt(f,i+57)));
ws.getRange("AB57:AO107").formulas = Array.from({length: 51}, (_,i) => templateABAO.map(f => adapt(f,i+57)));

const identity = [], details = [], fba = [];
for (let i = 0; i < data.length; i++) {
  const p = data[i];
  const dims = p.dimensions.split("×").map(Number);
  if (dims.length !== 3 || dims.some(x => !(x > 0)) || !(p.weight > 0) || !(p.fba > 0)) throw new Error("Incomplete package/fee: " + p.asin);
  const key = p.group === 2 ? "3d printer accessories" : (p.group <= 1 ? p.keyword.toLowerCase().trim() : "");
  if (key && !directions.has(key)) throw new Error("Direction key absent: " + key);
  identity.push([
    i+12, p.asin, p.name + "｜" + p.form, key || null, p.keyword,
    "https://www.amazon.com/dp/" + p.asin, "待补主图", null,
    p.price, p.sales, p.months,
  ]);
  const status = p.status === "FAIL" ? "不通过" : "待复核";
  const note = "原选品" + (p.status === "FAIL" ? "未通过" : "初筛通过") +
    "；原筛选毛利 " + (p.margin * 100).toFixed(1) + "%（未扣采购成本）" +
    "；采购报价待询价" + (p.risk ? "；" + p.risk : "");
  details.push([
    status, note, p.source + "；包裹尺寸/实重及FBA来自该次选品记录；非供应商报价",
    null, null, null, dims[0], dims[1], dims[2], p.weight,
  ]);
  fba.push([p.fba]);
}
ws.getRange("A18:K107").values = identity;
ws.getRange("M18:V107").values = details;
ws.getRange("AA18:AA107").values = fba;
ws.getRange("I18:I107").setNumberFormat("0.00");
ws.getRange("J18:J107").setNumberFormat("0");
ws.getRange("K18:K107").setNumberFormat("0.0");
ws.getRange("S18:U107").setNumberFormat("0.00");
ws.getRange("V18:V107").setNumberFormat("0.000");
ws.getRange("AA18:AA107").setNumberFormat("0.00");
ws.getRange("M57:M107").dataValidation = { rule: { type: "list", values: ["通过","待复核","不通过"] } };
ws.getRange("P57:P107").dataValidation = { rule: { type: "list", values: ["是","否"] } };
for (const [status, fill, font] of [
  ["通过", "#E2F0D9", "#006100"],
  ["待复核", "#FFF2CC", "#7F6000"],
  ["不通过", "#FCE4D6", "#9C0006"],
]) {
  ws.getRange("M57:M107").conditionalFormats.add("containsText", {
    text: status, format: { fill, font: { color: font } },
  });
}
wb.recalculate();
const inspect = await wb.inspect({kind:"table",sheetId:"产品库_ASIN模板",range:"A18:V20",include:"values,formulas",tableMaxRows:3,tableMaxCols:22,maxChars:4500});
console.log(inspect.ndjson);
const img = await wb.render({sheetName:"产品库_ASIN模板",range:"A102:V107",scale:1,format:"png"});
await fs.writeFile(root + "/artifact_work/import_90_after.png",new Uint8Array(await img.arrayBuffer()));
const output = await SpreadsheetFile.exportXlsx(wb);
await output.save(path);
console.log(JSON.stringify({output:path,rowsAdded:90,start,end,status:{pending:89,rejected:1},mcpCalls:0}));
