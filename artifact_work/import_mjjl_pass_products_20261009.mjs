import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const root = "E:/10.5-脚本";
const workbookPath = `${root}/shared-direction-database-us-working.xlsx`;
const outputPath = workbookPath;
const backupPath = `${root}/artifact_work/shared-direction-database-us-working.pre-mjjl-pass-import-20261009.xlsx`;
const auditDate = "2026-10-09";

const sources = [
  ["mjjl_batch_a_verified.json", "records"],
  ["mjjl_batch_b_verified.json", "selected_pass"],
  ["mjjl_batch_b_extension.json", "selected_pass"],
  ["mjjl_batch_c_expansion.json", "pass_products"],
  ["mjjl_batch_c_remaining.json", "pass_products"],
  ["mjjl_quilt_squares_verified.json", "products"],
  ["mjjl_followup_verified.json", "pass_products"],
];

const dateOverrides = {
  B0GVPF57K1: "2026-05-08",
  B0H1C3ZPZ4: "2026-07-13",
  B0H138J1ZX: "2026-05-11",
};

const round = (x, n = 6) => Number.isFinite(x) ? Number(x.toFixed(n)) : null;
const normalized = (x) => String(x ?? "").trim().toLowerCase().replace(/\s+/g, " ");
const parseDate = (x) => {
  if (!x) return null;
  if (typeof x === "number") {
    const d = new Date(x);
    return Number.isNaN(d.getTime()) ? null : d.toISOString().slice(0, 10);
  }
  const m = String(x).match(/(\d{4}-\d{2}-\d{2})/);
  return m ? m[1] : null;
};
const monthsSince = (date) => {
  const a = Date.parse(`${auditDate}T00:00:00Z`);
  const b = Date.parse(`${date}T00:00:00Z`);
  return Number.isFinite(b) ? round(Math.max(0, (a - b) / 86400000) / 30.4375, 1) : null;
};
const dimsFrom = (x) => {
  if (Array.isArray(x.package_dimensions_cm_lwh)) return x.package_dimensions_cm_lwh.map(Number);
  if (Array.isArray(x.package_dimensions_cm)) return x.package_dimensions_cm.map(Number);
  if (Array.isArray(x.pack_dimensions_cm)) return x.pack_dimensions_cm.map(Number);
  if (Array.isArray(x.package_dimensions_mm)) return x.package_dimensions_mm.map(Number).map(v => v / 10);
  return [null, null, null];
};
const weightFrom = (x) => {
  if (Number.isFinite(Number(x.package_actual_weight_kg))) return Number(x.package_actual_weight_kg);
  if (Number.isFinite(Number(x.package_weight_kg))) return Number(x.package_weight_kg);
  if (Number.isFinite(Number(x.pack_weight_kg))) return Number(x.pack_weight_kg);
  if (Number.isFinite(Number(x.package_weight_g))) return Number(x.package_weight_g) / 1000;
  return null;
};
const priceFrom = (x) => Number(x.current_price_usd ?? x.price_usd);
const salesFrom = (x) => Number(x.child_units_2026_09 ?? x.sales_2026_09_child_units ?? x.monthly_units_2026_09 ?? x.child_unit_sales);
const fbaFrom = (x) => Number(x.fba_usd ?? x.fba_fee_usd);
const marginFrom = (x) => {
  const v = Number(x.screening_margin_pct ?? x.v4_screening_margin ?? x.screening_margin);
  return Number.isFinite(v) ? (v > 1 ? v / 100 : v) : null;
};
const titleFrom = (x) => x.title || x.product_form || `${x.keyword || x.direction || "MJJL product"} candidate`;

const products = [];
for (const [file, field] of sources) {
  const data = JSON.parse(await fs.readFile(`${root}/artifact_work/${file}`, "utf8"));
  const list = Array.isArray(data[field]) ? data[field] : [];
  for (const x of list) {
    if (x.status && x.status !== "PASS") continue;
    const asin = String(x.asin || "").trim().toUpperCase();
    if (!/^B0[A-Z0-9]{8}$/.test(asin)) continue;
    const date = dateOverrides[asin] || parseDate(x.listing_date || x.listing_date_from_product_research);
    const dims = dimsFrom(x);
    const record = {
      asin,
      direction: normalized(x.direction || x.keyword || (file === "mjjl_quilt_squares_verified.json" ? "quilt squares" : "")),
      keyword: x.keyword || x.direction || (file === "mjjl_quilt_squares_verified.json" ? "quilt squares" : ""),
      title: titleFrom(x),
      link: x.amazon_url || x.amazon_link || `https://www.amazon.com/dp/${asin}`,
      price: priceFrom(x),
      sales: salesFrom(x),
      date,
      age: monthsSince(date),
      margin: marginFrom(x),
      fba: fbaFrom(x),
      dims,
      weight: weightFrom(x),
      source: file,
    };
    if (!record.direction || !record.date || !Number.isFinite(record.price) || !Number.isFinite(record.sales) || !Number.isFinite(record.margin) || !Number.isFinite(record.fba) || !Number.isFinite(record.weight) || record.dims.some(v => !Number.isFinite(v))) {
      throw new Error(`PASS record missing required import field: ${asin} from ${file}`);
    }
    products.push(record);
  }
}

// Keep one ASIN globally. The first occurrence is the direction assignment chosen by the research audit.
const unique = [];
const seen = new Set();
for (const p of products) {
  if (!seen.has(p.asin)) { seen.add(p.asin); unique.push(p); }
}

await fs.copyFile(workbookPath, backupPath);
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load(workbookPath));
const ws = wb.worksheets.getItem("产品库_ASIN模板");
const used = ws.getUsedRange();
const lastRow = used.rowCount;
const startRow = lastRow + 1;
const existingAsins = new Set();
for (let r = 7; r <= lastRow; r++) {
  const v = ws.getCell(r - 1, 1).values?.[0]?.[0];
  if (v) existingAsins.add(String(v).trim().toUpperCase());
}
const rows = unique.filter(p => !existingAsins.has(p.asin));
if (rows.length !== unique.length) throw new Error(`Expected all PASS ASINs to be new; found ${unique.length - rows.length} existing match(es).`);
const serials = [];
for (let r = 7; r <= lastRow; r++) {
  const v = Number(ws.getCell(r - 1, 0).values?.[0]?.[0]);
  if (Number.isFinite(v)) serials.push(v);
}
const nextSerial = Math.max(...serials, 0) + 1;

// Copy the last populated row so formats, dropdowns, conditional formatting and formulas continue.
const templateRow = ws.getRange(`A${lastRow}:AO${lastRow}`);
ws.getRangeByIndexes(startRow - 1, 0, rows.length, 41).copyFrom(templateRow, "all");

const identityMatrix = rows.map((p, i) => [
  nextSerial + i,
  p.asin,
  p.title,
  p.direction,
  p.keyword,
  p.link,
  "待补主图",
  null,
  p.price,
  p.sales,
  p.age,
  p.margin,
  "待复核",
  "MJJL利润筛选通过；采购价与采购链接待询价；筛选毛利为未扣采购成本的V4.0结果",
  `MJJL（Amazon US）；2026-09子ASIN月销 + asin_prediction/asin_sales_trend；Keepa包装/FBA；核验时间 ${auditDate} Asia/Shanghai；来源文件 ${p.source}`,
  null,
  null,
  null,
  p.dims[0],
  p.dims[1],
  p.dims[2],
  p.weight,
]);
ws.getRangeByIndexes(startRow - 1, 0, rows.length, 22).values = identityMatrix;
ws.getRangeByIndexes(startRow - 1, 27, rows.length, 1).values = rows.map(p => [p.fba]);

// Ensure formulas are row-relative after the bulk value write.
for (let i = 0; i < rows.length; i++) {
  const row = startRow + i;
  ws.getRange(`W${row}:AO${row}`).copyFrom(ws.getRange(`W${lastRow}:AO${lastRow}`), "formulas");
  ws.getRange(`L${row}`).values = [[rows[i].margin]];
  ws.getRange(`M${row}`).values = [["待复核"]];
}

wb.recalculate();
const inspect = await wb.inspect({kind: "table", sheetId: "产品库_ASIN模板", range: `A${startRow}:AO${startRow + rows.length - 1}`, include: "values,formulas", tableMaxRows: 5, tableMaxCols: 15, maxChars: 12000});
console.log(inspect.ndjson);
const errors = await wb.inspect({kind: "match", searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!", options: {useRegex: true, maxResults: 200}, summary: "post import formula error scan"});
console.log(errors.ndjson);
const out = await SpreadsheetFile.exportXlsx(wb);
await out.save(outputPath);
console.log(JSON.stringify({rowsAdded: rows.length, startRow, endRow: startRow + rows.length - 1, asins: rows.map(x => x.asin), backupPath, outputPath}));
