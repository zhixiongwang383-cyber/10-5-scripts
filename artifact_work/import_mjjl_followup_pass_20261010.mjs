import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const root = "E:/10.5-脚本";
const workbookPath = `${root}/shared-direction-database-us-working.xlsx`;
const backupPath = `${root}/artifact_work/shared-direction-database-us-working.pre-followup-pass-import-20261010.xlsx`;
const sourcePath = `${root}/artifact_work/mjjl_followup_pass_20261010.json`;
const auditDate = "2026-10-10";

const round = (x, n = 6) => Number.isFinite(x) ? Number(x.toFixed(n)) : null;
const parseDate = (x) => {
  const d = new Date(x);
  return Number.isNaN(d.getTime()) ? null : d.toISOString().slice(0, 10);
};
const monthsSince = (date) => {
  const a = Date.parse(`${auditDate}T00:00:00Z`);
  const b = Date.parse(`${date}T00:00:00Z`);
  return Number.isFinite(b) ? round(Math.max(0, (a - b) / 86400000) / 30.4375, 1) : null;
};

const data = JSON.parse(await fs.readFile(sourcePath, "utf8"));
const products = data.products.map(x => ({
  asin: String(x.asin).trim().toUpperCase(),
  direction: x.direction,
  keyword: x.keyword,
  title: x.title,
  link: `https://www.amazon.com/dp/${x.asin}`,
  price: Number(x.price_usd),
  sales: Number(x.child_units_2026_09),
  date: parseDate(x.listing_date),
  age: monthsSince(parseDate(x.listing_date)),
  margin: Number(x.screening_margin_pct) / 100,
  fba: Number(x.fba_usd),
  dims: x.package_dimensions_cm_lwh.map(Number),
  weight: Number(x.package_actual_weight_kg),
}));

for (const p of products) {
  if (!/^B0[A-Z0-9]{8}$/.test(p.asin) || !p.date || !Number.isFinite(p.price) || !Number.isFinite(p.sales) || !Number.isFinite(p.margin) || !Number.isFinite(p.fba) || !Number.isFinite(p.weight) || p.dims.length !== 3 || p.dims.some(v => !Number.isFinite(v))) {
    throw new Error(`Invalid import record: ${p.asin}`);
  }
}

await fs.copyFile(workbookPath, backupPath);
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load(workbookPath));
const ws = wb.worksheets.getItem("产品库_ASIN模板");
const used = ws.getUsedRange();
const lastRow = used.rowCount;
const startRow = lastRow + 1;
const existingAsins = new Set();
for (let r = 7; r <= lastRow; r++) {
  const value = ws.getCell(r - 1, 1).values?.[0]?.[0];
  if (value) existingAsins.add(String(value).trim().toUpperCase());
}
const duplicates = products.filter(p => existingAsins.has(p.asin));
if (duplicates.length) throw new Error(`Existing ASINs: ${duplicates.map(x => x.asin).join(",")}`);
const serials = [];
for (let r = 7; r <= lastRow; r++) {
  const value = Number(ws.getCell(r - 1, 0).values?.[0]?.[0]);
  if (Number.isFinite(value)) serials.push(value);
}
const nextSerial = Math.max(...serials, 0) + 1;

const templateRow = ws.getRange(`A${lastRow}:AO${lastRow}`);
ws.getRangeByIndexes(startRow - 1, 0, products.length, 41).copyFrom(templateRow, "all");
const values = products.map((p, i) => [
  nextSerial + i, p.asin, p.title, p.direction, p.keyword, p.link, "待补主图", null,
  p.price, p.sales, p.age, p.margin, "待复核",
  "MJJL利润筛选通过；采购价与采购链接待询价；筛选毛利为未扣采购成本的V4.0结果",
  `MJJL（Amazon US）；2026-09子ASIN月销 + asin_prediction；Keepa包装/FBA；核验时间 ${auditDate} Asia/Shanghai；来源 mjjl_followup_pass_20261010.json`,
  null, null, null, p.dims[0], p.dims[1], p.dims[2], p.weight,
]);
ws.getRangeByIndexes(startRow - 1, 0, products.length, 22).values = values;
ws.getRangeByIndexes(startRow - 1, 27, products.length, 1).values = products.map(p => [p.fba]);
for (let i = 0; i < products.length; i++) {
  const row = startRow + i;
  ws.getRange(`W${row}:AO${row}`).copyFrom(ws.getRange(`W${lastRow}:AO${lastRow}`), "formulas");
  ws.getRange(`L${row}`).values = [[products[i].margin]];
  ws.getRange(`M${row}`).values = [["待复核"]];
}

wb.recalculate();
const inspect = await wb.inspect({kind: "table", sheetId: "产品库_ASIN模板", range: `A${startRow}:AO${startRow + products.length - 1}`, include: "values,formulas", tableMaxRows: 12, tableMaxCols: 15, maxChars: 20000});
console.log(inspect.ndjson);
const errors = await wb.inspect({kind: "match", searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!", options: {useRegex: true, maxResults: 200}, summary: "post followup import formula error scan"});
console.log(errors.ndjson);
const out = await SpreadsheetFile.exportXlsx(wb);
await out.save(workbookPath);
console.log(JSON.stringify({rowsAdded: products.length, startRow, endRow: startRow + products.length - 1, asins: products.map(x => x.asin), backupPath, workbookPath}));
