import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load("E:/10.5-脚本/shared-direction-database-us-working.xlsx"));
const s = wb.worksheets.getItem("产品库_ASIN模板");
const r = s.getRange("A1:AO303");
const v = r.values;
const f = r.formulas;
let nonEmptyB = [];
let nonEmptyAny = [];
let formulaRows = [];
for (let i=0;i<v.length;i++) {
  const row = v[i];
  const any = row.some(x => x !== null && x !== "");
  if (any) nonEmptyAny.push(i+1);
  if (row[1] !== null && row[1] !== "") nonEmptyB.push(i+1);
  if ((f[i] ?? []).some(x => x !== null && x !== "")) formulaRows.push(i+1);
}
const out = {
  nonEmptyAnyFirst: nonEmptyAny.slice(0,20), nonEmptyAnyLast: nonEmptyAny.slice(-20), nonEmptyAnyCount: nonEmptyAny.length,
  nonEmptyBFirst: nonEmptyB.slice(0,20), nonEmptyBLast: nonEmptyB.slice(-20), nonEmptyBCount: nonEmptyB.length,
  formulaRowsFirst: formulaRows.slice(0,20), formulaRowsLast: formulaRows.slice(-20), formulaRowsCount: formulaRows.length,
  row303Values: v[302], row303Formulas: f[302]
};
console.log(JSON.stringify(out, null, 2));
