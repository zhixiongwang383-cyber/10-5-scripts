import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const root="E:/10.5-脚本";
const path=root+"/shared-direction-database-us-working.xlsx";
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(path));
const ws=wb.worksheets.getItem("产品库_ASIN模板");
const target=[
  [7,"B0GSMXCLTM"],
  [8,"B0H6RSSB7N"],
  [10,"B0H6JS3QW2"],
  [11,"B0GRGN63BQ"],
  [14,"B0GYSJQBRH"],
  [15,"B0H4TN6GSC"],
  [16,"B0GGHFWRGC"],
  [107,"B0H7HX3RDP"],
];
for(const [row,asin] of target){
  const actual=ws.getRange("B"+row).values[0][0];
  if(actual!==asin)throw new Error("ASIN mismatch at row "+row+": "+actual);
}
if(process.argv.includes("--preview")){
  const blob=await wb.render({sheetName:"产品库_ASIN模板",range:"A6:V17",scale:1,format:"png"});
  const previewPath=root+"/artifact_work/margin_cleanup_before.png";
  await fs.writeFile(previewPath,new Uint8Array(await blob.arrayBuffer()));
  console.log(JSON.stringify({previewPath,targets:target}));
  process.exit(0);
}
for(const [row] of target)ws.getRange("A"+row+":AO"+row).clear({applyTo:"contents"});
// The original five pictures correspond to rows 7–11; only row 9 remains.
ws.deleteAllDrawings();
const imageBase64=(await fs.readFile(root+"/artifact_work/keep_row9_image.b64","utf8")).trim();
ws.images.add({dataUrl:"data:image/jpeg;base64,"+imageBase64,anchor:{from:{row:8,col:6},extent:{widthPx:200,heightPx:200}}});
wb.recalculate();
const check=await wb.inspect({kind:"table",sheetId:"产品库_ASIN模板",range:"A7:O17",include:"values,formulas",tableMaxRows:11,tableMaxCols:15,maxChars:5000});
console.log(check.ndjson);
const blob=await wb.render({sheetName:"产品库_ASIN模板",range:"A6:V17",scale:1,format:"png"});
await fs.writeFile(root+"/artifact_work/margin_cleanup_after.png",new Uint8Array(await blob.arrayBuffer()));
const output=await SpreadsheetFile.exportXlsx(wb);
await output.save(path);
console.log(JSON.stringify({output:path,removed:target.map(x=>x[1]),remaining:93,backup:root+"/artifact_work/product-db-before-margin-cleanup-20261008.xlsx"}));
