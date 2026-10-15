import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";
const path = "E:/10.5-脚本/shared-direction-database-us-working_rebuilt.xlsx";
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load(path));
const s = wb.worksheets.getItem("产品库_ASIN模板_重建");
const headers = s.getRange("A6:AO6").values[0];
const rows = s.getRange("A7:AO303").values;
const out = [];
for (let i=0;i<rows.length;i++) {
  const r=rows[i];
  const missing=[];
  for (const [idx,label] of [[18,"长cm"],[19,"宽cm"],[20,"高cm"],[21,"实重kg"],[26,"FBA USD"]]) {
    if (r[idx] === null || r[idx] === "") missing.push(label);
  }
  if (missing.length) out.push({row:i+7,no:r[0],asin:r[1],name:r[2],direction:r[3],missing,price:r[8],status:r[12],note:r[13]});
}
console.log(JSON.stringify({count:out.length,headers,rows:out},null,2));
