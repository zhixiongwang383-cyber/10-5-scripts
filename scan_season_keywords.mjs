import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load("E:/10.5-脚本/shared-direction-database-us-working_rebuilt.xlsx"));
const s = wb.worksheets.getItem("产品库_ASIN模板_重建");
const rows = s.getRange("A7:AO303").values;
const hits=[];
for (let i=0;i<rows.length;i++) {
  const r=rows[i]; const txt=r.map(x=>x==null?"":String(x)).join(" | ");
  if (/季节|过季|holiday|season|halloween|christmas|thanksgiving|fall|autumn|spring|summer|winter|pool|swim|beach|fishing|camping|garden|lawn|wedding|bridal|party|graduation|school|圣诞|万圣|感恩|秋|春|夏|冬|泳池|钓鱼|露营|婚礼|派对|毕业|返校/.test(txt)) {
    hits.push({row:i+7,no:r[0],asin:r[1],name:r[2],direction:r[3],keyword:r[4],price:r[8],sales:r[9],margin:r[11],status:r[12],note:r[13]});
  }
}
console.log(JSON.stringify(hits,null,2));
