import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load("E:/10.5-脚本/shared-direction-database-us-working.xlsx"));
for (const name of ["产品库_ASIN模板","共享查重数据库"]) {
  const s = wb.worksheets.getItem(name);
  const fp = s.freezePanes;
  const keys = ["frozenRows","frozenColumns","rowCount","columnCount","freezeRows","freezeColumns"];
  const obj = {};
  for (const k of keys) {
    try { obj[k] = typeof fp[k] === "function" ? "function" : fp[k]; } catch (e) { obj[k] = `ERR:${e.message}`; }
  }
  console.log(name, JSON.stringify(obj));
}
