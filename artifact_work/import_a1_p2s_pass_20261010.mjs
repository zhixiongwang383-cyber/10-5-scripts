import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const root = "E:/10.5-脚本";
const workbookPath = `${root}/shared-direction-database-us-working.xlsx`;
const backupPath = `${root}/artifact_work/shared-direction-database-us-working.pre-a1-p2s-pass-import-20261010.xlsx`;
const auditDate = "2026-10-10";

const products = [
  {asin:"B0H2CS3CTQ", title:"A1加热组件｜0.4mm不锈钢热端套件", direction:"a1 nozzle", keyword:"A1 nozzle", price:35.99, sales:73, age:2.2, margin:.657, fba:3.93, dims:[9.50,6.20,3.40], weight:.059, batch:"上一批 A1/P2S nozzle"},
  {asin:"B0HC44XGJL", title:"P2S多规格喷头｜热端套件", direction:"p2s nozzle", keyword:"P2S nozzle", price:34.99, sales:118, age:2.0, margin:.656, fba:3.73, dims:[5.08,5.08,2.54], weight:.113, batch:"上一批 A1/P2S nozzle"},
  {asin:"B0H1D85QSD", title:"P2S防堵喷头｜耐磨热端", direction:"p2s nozzle", keyword:"P2S nozzle", price:32.99, sales:244, age:6.3, margin:.648, fba:3.92, dims:[9.09,5.08,3.20], weight:.054, batch:"上一批 A1/P2S nozzle"},
  {asin:"B0GZYYC4Q3", title:"P2S五件套热端组件", direction:"p2s nozzle", keyword:"P2S nozzle", price:35.99, sales:126, age:4.1, margin:.645, fba:4.17, dims:[10.11,7.70,4.70], weight:.150, batch:"上一批 A1/P2S nozzle"},
  {asin:"B0GYMY1DDK", title:"P2S/A1防漏热端", direction:"p2s nozzle", keyword:"P2S nozzle", price:24.99, sales:737, age:5.5, margin:.609, fba:3.92, dims:[6.20,6.20,3.20], weight:.050, batch:"上一批 A1/P2S nozzle"},
  {asin:"B0G922LVP6", title:"P2S多规格热端组件", direction:"p2s nozzle", keyword:"P2S nozzle", price:23.39, sales:174, age:9.7, margin:.576, fba:4.17, dims:[13.11,7.11,3.20], weight:.159, batch:"上一批 A1/P2S nozzle"},
  {asin:"B0GZYNLWXS", title:"P2S/A1 0.6mm热端", direction:"p2s nozzle", keyword:"P2S nozzle", price:15.59, sales:358, age:5.1, margin:.511, fba:3.92, dims:[6.20,6.20,3.10], weight:.050, batch:"上一批 A1/P2S nozzle"},
  {asin:"B0GJF3914J", title:"A1 0.4mm硬化钢热端", direction:"a1 nozzle", keyword:"A1 nozzle", price:14.95, sales:213, age:7.3, margin:.505, fba:3.92, dims:[6.40,6.20,3.20], weight:.018, batch:"上一批 A1/P2S nozzle"},
  {asin:"B0GMGBRS9Y", title:"A1 0.4mm硬化钢喷头", direction:"a1 nozzle", keyword:"A1 nozzle", price:14.99, sales:1420, age:8.0, margin:.498, fba:3.92, dims:[9.30,5.00,2.90], weight:.068, batch:"上一批 A1/P2S nozzle"},
  {asin:"B0GH5HKMDH", title:"P2S进料缓冲器替换件", direction:"bambu lab p2s accessories", keyword:"Bambu Lab P2S accessories", price:36.89, sales:50, age:8.5, margin:.761, fba:4.18, dims:[13.41,10.11,4.70], weight:.091, batch:"本批 A1/P2S关联配件"},
  {asin:"B0HCB1D6TH", title:"A1/P2S双面纹理PEI打印平台", direction:"bambu lab a1/p2s accessories", keyword:"Bambu Lab A1/P2S accessories", price:16.99, sales:89, age:2.5, margin:.607, fba:3.95, dims:[31.09,27.00,1.60], weight:.372, batch:"本批 A1/P2S关联配件"},
  {asin:"B0H2WVB4W3", title:"P2S硬化钢挤出齿轮", direction:"bambu lab p2s parts", keyword:"Bambu Lab P2S parts", price:14.88, sales:59, age:4.3, margin:.616, fba:3.92, dims:[6.50,6.30,3.20], weight:.032, batch:"本批 A1/P2S关联配件"},
  {asin:"B0H9KK6HY9", title:"P2S多规格热端替换件", direction:"bambu lab p2s accessories", keyword:"Bambu Lab P2S accessories", price:17.99, sales:95, age:2.5, margin:.540, fba:3.93, dims:[10.59,6.91,3.71], weight:.091, batch:"本批 A1/P2S关联配件", note:"详情接口未返回；毛利率按搜索字段和V4.0公式重算"},
];

const wb = await SpreadsheetFile.importXlsx(await FileBlob.load(workbookPath));
const ws = wb.worksheets.getItem("产品库_ASIN模板");
const used = ws.getUsedRange();
const lastRow = used.rowCount;
const existing = new Set();
for (let r=7; r<=lastRow; r++) {
  const v = ws.getCell(r-1,1).values?.[0]?.[0];
  if (v) existing.add(String(v).trim().toUpperCase());
}
const skipped = products.filter(p => existing.has(p.asin));
const rows = products.filter(p => !existing.has(p.asin));
const serials=[];
for (let r=7; r<=lastRow; r++) { const n=Number(ws.getCell(r-1,0).values?.[0]?.[0]); if(Number.isFinite(n)) serials.push(n); }
const nextSerial = Math.max(...serials,0)+1;
const startRow = lastRow + 1;
const templateRow = ws.getRange(`A${lastRow}:AO${lastRow}`);
if (rows.length) ws.getRangeByIndexes(startRow-1,0,rows.length,41).copyFrom(templateRow,"all");

const identity = rows.map((p,i)=>[
  nextSerial+i,p.asin,p.title,p.direction,p.keyword,`https://www.amazon.com/dp/${p.asin}`,
  "待补主图",null,p.price,p.sales,p.age,p.margin,"待复核",
  `利润选品 PASS；${p.note ? p.note+"；" : ""}供应商采购价与采购链接待询价；当前毛利为筛选毛利，未扣采购成本。`,
  `Amazon US；${p.batch}；Sorftime search/detail；核验时间 ${auditDate} Asia/Shanghai；月销量不设上限。`,
  null,null,null,p.dims[0],p.dims[1],p.dims[2],p.weight
]);
if (rows.length) ws.getRangeByIndexes(startRow-1,0,rows.length,22).values=identity;
if (rows.length) ws.getRangeByIndexes(startRow-1,26,rows.length,1).values=rows.map(p=>[p.fba]); // AA: FBA
for(let i=0;i<rows.length;i++){
  const row=startRow+i;
  ws.getRange(`W${row}:AO${row}`).copyFrom(ws.getRange(`W${lastRow}:AO${lastRow}`),"formulas");
  ws.getRange(`L${row}`).values=[[rows[i].margin]];
  ws.getRange(`M${row}`).values=[["待复核"]];
}

wb.recalculate();
const inspect=await wb.inspect({kind:"table",sheetId:"产品库_ASIN模板",range:`A${startRow}:AO${Math.max(startRow+rows.length-1,startRow)}`,include:"values,formulas",tableMaxRows:20,tableMaxCols:41,maxChars:24000});
console.log(inspect.ndjson);
const errors=await wb.inspect({kind:"match",searchTerm:"#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!",options:{useRegex:true,maxResults:200},summary:"A1 P2S import formula error scan"});
console.log(errors.ndjson);
await fs.copyFile(workbookPath,backupPath);
const output=await SpreadsheetFile.exportXlsx(wb);
await output.save(workbookPath);
console.log(JSON.stringify({added:rows.length,skipped:skipped.length,startRow,endRow:startRow+rows.length-1,addedAsins:rows.map(p=>p.asin),skippedAsins:skipped.map(p=>p.asin),backupPath,workbookPath}));
