import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";
const path = "E:/10.5-脚本/shared-direction-database-us-working_rebuilt.xlsx";
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load(path));
const s = wb.worksheets.getItem("产品库_ASIN模板_重建");
const rows = s.getRange("A7:O303").values;
const headers = s.getRange("A6:O6").values[0];
const out = [];
for (let i = 0; i < rows.length; i++) {
  const r = rows[i];
  const text = r.map(x => x == null ? "" : String(x)).join(" | ");
  if (/[Hh]alloween|圣诞|christmas|xmas|thanksgiving|感恩节|valentine|情人节|easter|复活节|patriotic|independence day|4th of july|new year|新年|school|back to school|返校|wedding|婚礼|bridal|bride|graduation|毕业|summer|夏|winter|冬|spring|春|fall|autumn|秋|beach|海滩|pool|泳池|camping|露营|snow|雪|pumpkin|南瓜|hanukkah|圣诞树|tree skirt|stocking|袜|ornament|装饰球|gift|礼物|party|派对|costume|cosplay|万圣/.test(text)) {
    out.push({ row: i + 7, fixedNo: r[0], asin: r[1], name: r[2], direction: r[3], keyword: r[4], status: r[12], note: r[13], source: r[14] });
  }
}
console.log(JSON.stringify({ headers, count: out.length, rows: out }, null, 2));
