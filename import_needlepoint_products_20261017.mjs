import fs from "node:fs/promises";
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const { FileBlob, SpreadsheetFile } = require("@oai/artifact-tool");

const inputPath = "E:\\10.5-脚本\\shared-direction-database-us-working.xlsx";
const outputPath = "E:\\10.5-脚本\\artifact_runtime\\needlepoint_candidate.xlsx";
const previewPath = "E:\\10.5-脚本\\artifact_runtime\\needlepoint_preview.png";

const products = [
  {asin:"B0H33WRGBY", title:"XunYee 18 Mesh Needlepoint Kit for Beginners Adults But First Coffee", keyword:"coffee needlepoint kit", direction:"coffee needlepoint kit", price:25.99, sales:null, age:4.7, margin:0.524, dims:[25.50,25.30,3.99], weight:0.168, fba:5.44, image:"https://images-na.ssl-images-amazon.com/images/I/81E8N+Wx34L._AC_UL600_SR600,400_.jpg", status:"待复核", note:"ASIN详情月销缺失；搜索结果曾返回720件；筛选毛利率52.4%；采购报价待询价。"},
  {asin:"B0GTV5WS6T", title:"XunYee 18 Mesh Needlepoint Kit for Beginners Adults Starters Sardine Squad", keyword:"sardine needlepoint kit", direction:"sardine needlepoint kit", price:25.99, sales:669, age:6.7, margin:0.573, dims:[21.49,21.01,3.71], weight:0.209, fba:4.49, image:"https://m.media-amazon.com/images/I/411t8cWvKDL.jpg", status:"待复核", note:"V4.0筛选毛利率57.3%；采购报价待询价；评价量较少。"},
  {asin:"B0H6JQ1K4Y", title:"Irenare 3 Sets Fall Needlepoint Kit, 18 Mesh Needlepoint Canvas Kit", keyword:"fall needlepoint kit", direction:"fall needlepoint kit", price:23.99, sales:170, age:3.6, margin:0.532, dims:[24.89,20.32,3.81], weight:0.227, fba:5.00, image:"https://m.media-amazon.com/images/I/81kl0L12geL.jpg", status:"待复核", note:"V4.0筛选毛利率53.2%；秋季季节性；采购报价待询价。"},
  {asin:"B0H9S641SQ", title:"CATEARED Self Finishing Needlepoint Key Fob, DIY PU Leather Keychain with Double-Sided Clear Window", keyword:"self-finishing needlepoint key fob kit", direction:"self-finishing needlepoint key fob kit", price:9.90, sales:122, age:2.7, margin:0.507, dims:[16.00,10.69,1.19], weight:0.050, fba:2.49, image:"https://m.media-amazon.com/images/I/41A2N0XROrL.jpg", status:"待复核", note:"V4.0筛选毛利率50.7%；配件化形态；采购报价待询价。"},
  {asin:"B0H3GQMNX8", title:"HejVulkan Needlepoint Kit for Beginners, All-in-One Needlepoint Starter Set", keyword:"all-in-one needlepoint starter set", direction:"all-in-one needlepoint starter set", price:19.99, sales:90, age:3.5, margin:0.536, dims:[20.29,20.29,0.20], weight:0.549, fba:3.44, image:"https://images-na.ssl-images-amazon.com/images/I/81mlwL9YlqL._AC_UL300_SR300,200_.jpg", status:"待复核", note:"V4.0筛选毛利率53.6%；详情接口上架日期存在冲突；采购报价待询价。"},
  {asin:"B0H998KV2Z", title:"Rivvlive 26 Pcs New York 18 Mesh Needlepoint Ornament Kit Beginner", keyword:"New York needlepoint ornament kit", direction:"New York needlepoint ornament kit", price:24.99, sales:81, age:2.4, margin:0.619, dims:[18.01,18.01,1.60], weight:0.068, fba:3.58, image:"https://images-na.ssl-images-amazon.com/images/I/81Q5mtJsV+L._AC_UL600_SR600,400_.jpg", status:"待复核", note:"V4.0筛选毛利率61.9%；节日挂饰主题；评价量较少；采购报价待询价。"},
  {asin:"B0H85S3PCL", title:"Nutcracker Soldier Needlepoint Ornament Kit 4 Inch Christmas Needlepoint Kits", keyword:"Nutcracker needlepoint ornament kit", direction:"Nutcracker needlepoint ornament kit", price:12.99, sales:71, age:3.1, margin:0.276, dims:[11.99,11.99,0.99], weight:0.499, fba:5.30, image:"https://images-na.ssl-images-amazon.com/images/I/814-6VS4iUL._AC_UL600_SR600,400_.jpg", status:"不通过", note:"V4.0筛选毛利率27.6%，低于40%硬门槛；不导入采购后利润结论。"},
  {asin:"B0H688Y5N3", title:"niurenmaoyi Funny Embroidery Kit for Beginner, Needlepoint Kit for Adult", keyword:"funny beginner needlepoint kit", direction:"funny beginner needlepoint kit", price:6.99, sales:105, age:3.7, margin:0.369, dims:[25.40,5.08,1.27], weight:0.100, fba:2.58, image:"https://m.media-amazon.com/images/I/51wE38SbVzL.jpg", status:"不通过", note:"V4.0筛选毛利率36.9%，低于40%硬门槛；评分2.8；淘汰。"},
  {asin:"B0H8CNGL2M", title:"Needlepoint Project Bag, Nylon PVC Needlepoint Kit Organizer with Strap", keyword:"needlepoint project bag", direction:"needlepoint project bag", price:9.99, sales:96, age:2.0, margin:0.471, dims:[33.02,22.86,0.25], weight:0.132, fba:2.69, image:"https://m.media-amazon.com/images/I/41D5nevzUkL.jpg", status:"待复核", note:"筛选毛利率47.1%；属于针线收纳配件而非完整套装；采购报价待询价。"},
  {asin:"B0GZNGZZ8K", title:"12 Pcs Needlepoint Stretcher Bars, Wooden Splicing Canvas Frame Kit", keyword:"wooden needlepoint stretcher bars", direction:"wooden needlepoint stretcher bars", price:11.99, sales:263, age:4.2, margin:0.124, dims:[42.80,11.20,5.59], weight:0.748, fba:6.07, image:"https://m.media-amazon.com/images/I/41TzfRGXreL.jpg", status:"不通过", note:"V4.0筛选毛利率12.4%，FBA及头程费用高；淘汰。"},
];

const nowText = "2026-10-17 16:46 CST";
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load(inputPath));
const sheet = wb.worksheets.getItem("产品库_ASIN模板");
const last = 303;
const formulaCols = ["C","P","Q","R","S","U","V","W","X","Y","Z","AA","AB","AE","AF","AG","AH","AI","AJ"];
const source = sheet.getRange(`A${last}:AO${last}`);
for (let i=0;i<products.length;i++) {
  const row = last + 1 + i;
  sheet.getRange(`A${row}:AO${row}`).copyFrom(source, "all");
  const p = products[i];
  const values = {
    A: 298+i, B:p.title, D:p.image, E:p.asin, F:`https://www.amazon.com/dp/${p.asin}`,
    G:p.price, H:p.sales, I:null, J:null, K:p.margin, L:p.dims[0], M:p.dims[1], N:p.dims[2], O:p.weight,
    T:p.fba, AC:p.direction, AD:p.keyword, AK:p.age, AL:p.status,
    AM:p.note, AN:`Sorftime product_search/product_detail US；核验 ${nowText}；筛选毛利率为V4.0预采购筛选值，采购价待询价。`, AO:null
  };
  for (const [col,val] of Object.entries(values)) sheet.getRange(`${col}${row}`).values = [[val]];
  for (const col of formulaCols) {
    const srcFormula = sheet.getRange(`${col}${last}`).formulas[0][0];
    if (typeof srcFormula === "string" && srcFormula) sheet.getRange(`${col}${row}`).formulas = [[srcFormula.replaceAll(String(last), String(row))]];
  }
}
sheet.getRange(`AL7:AL${last+products.length}`).dataValidation = {rule:{type:"list",values:["通过","待复核","不通过"]}};
wb.recalculate();
const check = await wb.inspect({kind:"table",range:`产品库_ASIN模板!A${last+1}:AN${last+products.length}`,include:"values,formulas",tableMaxRows:20,tableMaxCols:40,maxChars:18000});
await fs.writeFile(previewPath.replace(/\\/g,"/"), new Uint8Array(await (await wb.render({sheetName:"产品库_ASIN模板",range:`A${last+1}:AN${last+products.length}`,scale:1,format:"png"})).arrayBuffer()));
const exported = await SpreadsheetFile.exportXlsx(wb);
await exported.save(outputPath);
console.log(check.ndjson);
console.log(JSON.stringify({outputPath,previewPath,rows:products.length,asins:products.map(x=>x.asin)}));
