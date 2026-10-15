import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const path = "E:/10.5-脚本/shared-direction-database-us-working_rebuilt.xlsx";
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load(path));
const sheet = wb.worksheets.getItem("产品库_ASIN模板_重建");
const checkedAt = "MJJL competitor_lookup US；2026-10-15 15:48 CST";

// Values are centimeters / kilograms / USD. Existing non-empty values are left intact.
// AI estimates are explicitly recorded in column O when MJJL returned no usable value.
const updates = {
  B0F2F3MC7X: {
    values: { S: 20, T: 15, U: 2 },
    note: `${checkedAt}；MJJL返回0.1×0.1×0.1英寸占位包装尺寸，未采用；长宽高采用AI估算20×15×2 cm；实重沿用0.0454 kg。`,
  },
  B0HH9J6QQS: {
    values: { S: 17, T: 10, U: 4 },
    note: `${checkedAt}；MJJL返回0.1×0.1×0.1英寸占位包装尺寸，未采用；长宽高采用AI估算17×10×4 cm；FBA 3.44 USD沿用MJJL有效值。`,
  },
  B0HHDYXB74: {
    values: { AA: 5.52 },
    note: `${checkedAt}；MJJL产品尺寸/重量与表内规格一致；未返回FBA费，按0.867 kg计费重和标准尺寸产品估算FBA 5.52 USD（AI估算）。`,
  },
  B0HJ1GFM8W: {
    values: { AA: 4.47 },
    note: `${checkedAt}；MJJL返回7.9×5.5×5.9英寸、0.45 kg信息，表内已换算；未返回FBA费，按0.699 kg计费重估算FBA 4.47 USD（AI估算）。`,
  },
  B0HFMHS5F6: {
    values: { AA: 3.68 },
    note: `${checkedAt}；MJJL未返回有效包装尺寸/FBA，表内规格沿用原记录；按0.393 kg计费重估算FBA 3.68 USD（AI估算）。`,
  },
  B0GSDHP3XS: {
    values: { S: 10, T: 8, U: 3, V: 0.12, AA: 3.48 },
    note: `${checkedAt}；MJJL未返回有效包装尺寸、重量或FBA；长宽高10×8×3 cm、实重0.12 kg、FBA 3.48 USD均为AI估算。`,
  },
  B0HDTF3B5J: {
    values: { S: 24, T: 18, U: 5, AA: 4.47 },
    note: `${checkedAt}；MJJL返回实重12 oz，表内已换算0.3402 kg；未返回包装尺寸/FBA；长宽高24×18×5 cm、FBA 4.47 USD为AI估算。`,
  },
  B0HLL562LL: {
    values: { AA: 3.68 },
    note: `${checkedAt}；MJJL返回产品尺寸8.9×8.9×0.1英寸，与表内尺寸一致；未返回FBA费，按轻薄标准尺寸估算FBA 3.68 USD（AI估算）。`,
  },
  B0DCN3362C: {
    values: { S: 45.72, T: 30.48, U: 4, AA: 8.99 },
    note: `${checkedAt}；MJJL返回产品尺寸18×12英寸、重量2.56 kg；长宽换算45.72×30.48 cm，高度4 cm为AI包装估算；未返回FBA费，按实际重量估算FBA 8.99 USD。`,
  },
  B0HG4VD84K: {
    values: { S: 45, T: 35, U: 12, V: 2, AA: 8.97 },
    note: `${checkedAt}；MJJL未返回有效尺寸、重量或FBA；折叠宠物洗澡台包装规格45×35×12 cm、实重2 kg、FBA 8.97 USD为AI估算；MJJL返回的8.99为FBM配送价，未当作FBA。`,
  },
  B0GYRCZV4M: {
    values: { S: 22, T: 15, U: 5, V: 0.45 },
    note: `${checkedAt}；MJJL返回0.04英寸和0磅占位值，未采用；3件汽车凹痕修复工具长宽高22×15×5 cm、实重0.45 kg为AI估算；FBA 3.44 USD沿用表内有效值。`,
  },
  B0HJVWPKTZ: {
    values: { AA: 3.22 },
    note: `${checkedAt}；MJJL返回1×1×0.1英寸产品尺寸，表内已换算；未返回FBA费，按0.08 kg轻小件估算FBA 3.22 USD（AI估算）。`,
  },
  B0HBWTJY9N: {
    values: { AA: 5.52 },
    note: `${checkedAt}；MJJL返回7英寸宽、3英寸高和1.76 lb，表内尺寸/重量已换算；未返回FBA费，按0.798 kg计费重估算FBA 5.52 USD（AI估算）。`,
  },
  B0GRJ75SYG: {
    values: { V: 0.0091 },
    note: `${checkedAt}；MJJL返回包装实重0.02 lb，换算为0.0091 kg并写入；包装尺寸4.3×2.4×0.4英寸已在表内换算；FBA 2.52 USD沿用表内有效值。`,
  },
};

const rows = sheet.getRange("A7:O303").values;
const matched = [];
for (let i = 0; i < rows.length; i++) {
  const asin = rows[i][1];
  const update = updates[asin];
  if (!update) continue;
  const row = i + 7;
  for (const [col, value] of Object.entries(update.values)) {
    const cell = sheet.getRange(`${col}${row}`);
    const current = cell.values[0][0];
    if (current === null || current === "") cell.values = [[value]];
  }
  const noteCell = sheet.getRange(`O${row}`);
  const oldNote = noteCell.values[0][0] == null ? "" : String(noteCell.values[0][0]);
  const cleanNote = oldNote.includes(checkedAt) ? oldNote : `${oldNote}；${update.note}`;
  noteCell.values = [[cleanNote]];
  matched.push({ row, asin, values: update.values });
}
if (matched.length !== Object.keys(updates).length) throw new Error(`目标匹配异常：${matched.length}/${Object.keys(updates).length}`);

wb.recalculate();
const check = await wb.inspect({
  kind: "table",
  sheetId: "产品库_ASIN模板_重建",
  range: "A6:AO303",
  include: "values,formulas",
  tableMaxRows: 4,
  tableMaxCols: 41,
  maxChars: 10000,
});
const errors = await wb.inspect({
  kind: "match",
  sheetId: "产品库_ASIN模板_重建",
  searchTerm: "#REF!|#DIV/0!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!",
  options: { useRegex: true, maxResults: 100 },
  summary: "post spec and FBA fill formula error scan",
});
const output = await SpreadsheetFile.exportXlsx(wb);
await output.save(path);
console.log(JSON.stringify({ path, matched, errors: errors.ndjson ?? String(errors), check: check.ndjson ?? String(check) }, null, 2));
