import fs from "node:fs/promises";
import { SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const outputDir = "E:/10.5-脚本/outputs/a1-p2s-two-batches-20261010";
await fs.mkdir(outputDir, { recursive: true });

const headers = [
  "批次","状态","调研类型","核心关键词","中文方向","产品形态","ASIN","Amazon链接","一级类目",
  "售价USD","上架月数","月销","FBA USD","包装实重kg","尺寸cm (L×W×H)","计费重kg","头程USD/件",
  "最终毛利率","选品理由","淘汰理由","数据来源与时间","下一步"
];

const baseReason = "售价在10–40美元；利润率达到筛选门槛；A1/P2S关联明确；本轮不设置月销量上限";
const ageFail = "上架超过10个月，未通过新品时效门槛";

const rows = [
  ["上一批：A1/P2S nozzle","PASS","利润选品","A1 nozzle","A1 喷头","A1 加热组件","B0H2CS3CTQ","https://www.amazon.com/dp/B0H2CS3CTQ","Industrial & Scientific · 3D Printer Extruders",35.99,2.2,73,3.93,0.059,"9.50×6.20×3.40",0.059,0.13,65.7,baseReason,"—","Sorftime search/detail · 2026-10-10","供应商比价"],
  ["上一批：A1/P2S nozzle","PASS","利润选品","P2S nozzle","P2S 喷头","多规格喷头","B0HC44XGJL","https://www.amazon.com/dp/B0HC44XGJL","Industrial & Scientific · 3D Printer Extruders",34.99,2.0,118,3.73,0.113,"5.08×5.08×2.54",0.113,0.25,65.6,baseReason,"—","Sorftime search/detail · 2026-10-10","供应商比价"],
  ["上一批：A1/P2S nozzle","PASS","利润选品","P2S nozzle","P2S 喷头","防堵喷头","B0H1D85QSD","https://www.amazon.com/dp/B0H1D85QSD","Industrial & Scientific · 3D Printer Extruders",32.99,6.3,244,3.92,0.054,"9.09×5.08×3.20",0.054,0.12,64.8,baseReason,"—","Sorftime search/detail · 2026-10-10","供应商比价"],
  ["上一批：A1/P2S nozzle","PASS","利润选品","P2S nozzle","P2S 喷头","5件套热端","B0GZYYC4Q3","https://www.amazon.com/dp/B0GZYYC4Q3","Industrial & Scientific · 3D Printer Extruders",35.99,4.1,126,4.17,0.150,"10.11×7.70×4.70",0.150,0.34,64.5,baseReason,"—","Sorftime search/detail · 2026-10-10","供应商比价"],
  ["上一批：A1/P2S nozzle","PASS","利润选品","P2S nozzle","P2S/A1 喷头","防漏热端","B0GYMY1DDK","https://www.amazon.com/dp/B0GYMY1DDK","Industrial & Scientific · 3D Printer Extruders",24.99,5.5,737,3.92,0.050,"6.20×6.20×3.20",0.050,0.11,60.9,baseReason,"—","Sorftime search/detail · 2026-10-10","供应商比价"],
  ["上一批：A1/P2S nozzle","PASS","利润选品","P2S nozzle","P2S 喷头","多规格热端","B0G922LVP6","https://www.amazon.com/dp/B0G922LVP6","Industrial & Scientific · 3D Printer Extruders",23.39,9.7,174,4.17,0.159,"13.11×7.11×3.20",0.159,0.36,57.6,baseReason,"—","Sorftime search/detail · 2026-10-10","供应商比价"],
  ["上一批：A1/P2S nozzle","PASS","利润选品","P2S nozzle","P2S 喷头","0.4mm 热端套件","B0H2CX5XNC","https://www.amazon.com/dp/B0H2CX5XNC","Industrial & Scientific · 3D Printer Extruders",19.99,3.2,288,3.93,0.050,"9.70×6.40×3.51",0.050,0.11,56.8,baseReason,"—","Sorftime search/detail · 2026-10-10","供应商比价"],
  ["上一批：A1/P2S nozzle","PASS","利润选品","P2S nozzle","P2S/A1 喷头","0.6mm 热端","B0GZYNLWXS","https://www.amazon.com/dp/B0GZYNLWXS","Industrial & Scientific · 3D Printer Accessories",15.59,5.1,358,3.92,0.050,"6.20×6.20×3.10",0.050,0.11,51.1,baseReason,"—","Sorftime search/detail · 2026-10-10","供应商比价"],
  ["上一批：A1/P2S nozzle","PASS","利润选品","A1 nozzle","A1 喷头","0.4mm 硬化钢热端","B0GJF3914J","https://www.amazon.com/dp/B0GJF3914J","Industrial & Scientific · 3D Printer Accessories",14.95,7.3,213,3.92,0.018,"6.40×6.20×3.20",0.021,0.05,50.5,baseReason,"—","Sorftime search/detail · 2026-10-10","供应商比价"],
  ["上一批：A1/P2S nozzle","PASS","利润选品","A1 nozzle","A1 喷头","0.4mm 硬化钢喷头","B0GMGBRS9Y","https://www.amazon.com/dp/B0GMGBRS9Y","Industrial & Scientific · 3D Printer Extruders",14.99,8.0,1420,3.92,0.068,"9.30×5.00×2.90",0.068,0.15,49.8,baseReason,"—","Sorftime search/detail · 2026-10-10","供应商比价"],
  ["上一批：A1/P2S nozzle","FAIL","利润选品","P2S nozzle","P2S 喷头","多规格热端","B0F7HD872M","https://www.amazon.com/dp/B0F7HD872M","Industrial & Scientific · 3D Printer Accessories",26.59,16.9,1795,3.93,0.082,"9.60×5.51×3.61",0.082,0.18,61.5,"价格与利润率较好，月销高",""+ageFail,"Sorftime search/detail · 2026-10-10","淘汰，保留竞品参考"],
  ["上一批：A1/P2S nozzle","FAIL","利润选品","A1 nozzle","A1 喷头","不锈钢热端","B0DY17GM37","https://www.amazon.com/dp/B0DY17GM37","Industrial & Scientific · 3D Printer Accessories",25.49,19.6,651,3.92,0.032,"6.40×6.30×3.20",0.032,0.07,61.3,"价格与利润率较好，月销稳定",""+ageFail,"Sorftime search/detail · 2026-10-10","淘汰，保留竞品参考"],
  ["上一批：A1/P2S nozzle","FAIL","利润选品","A1 nozzle","A1 喷头","多规格 A1 热端","B0HDMZ5VZB","https://www.amazon.com/dp/B0HDMZ5VZB","Industrial & Scientific · 3D Printer Extruders",23.99,24.6,2410,3.93,0.082,"10.69×6.71×3.71",0.082,0.18,59.9,"月销高且利润率达标",""+ageFail,"Sorftime search/detail · 2026-10-10","淘汰，保留竞品参考"],
  ["上一批：A1/P2S nozzle","FAIL","利润选品","A1 nozzle","A1 喷头","A1 不锈钢热端","B0G48R7Q42","https://www.amazon.com/dp/B0G48R7Q42","Industrial & Scientific · 3D Printer Accessories",22.99,10.4,350,3.92,0.018,"6.30×6.10×3.20",0.020,0.05,59.7,"利润率高，月销稳定",""+ageFail,"Sorftime search/detail · 2026-10-10","淘汰，保留竞品参考"],
  ["上一批：A1/P2S nozzle","FAIL","利润选品","P2S nozzle","P2S/A1 喷头","多规格热端","B0GQR7D7QS","https://www.amazon.com/dp/B0GQR7D7QS","Industrial & Scientific · 3D Printer Parts & Accessories",23.99,17.0,964,4.17,0.132,"10.69×6.81×3.71",0.132,0.30,58.4,"利润率较好，月销稳定",""+ageFail,"Sorftime search/detail · 2026-10-10","淘汰，保留竞品参考"],
  ["上一批：A1/P2S nozzle","FAIL","利润选品","A1 nozzle","A1 喷头","多规格 A1 热端","B0HFV9262D","https://www.amazon.com/dp/B0HFV9262D","Industrial & Scientific · 3D Printer Extruders",17.44,13.7,196,3.25,0.009,"5.99×5.00×0.51",0.009,0.02,58.2,"价格低，利润率合格",""+ageFail,"Sorftime search/detail · 2026-10-10","淘汰，保留竞品参考"],
  ["上一批：A1/P2S nozzle","FAIL","利润选品","A1 nozzle","A1 喷头","硬化钢热端","B0F83SK1CT","https://www.amazon.com/dp/B0F83SK1CT","Industrial & Scientific · 3D Printer Accessories",20.74,15.5,586,3.92,0.050,"6.20×6.20×3.40",0.050,0.11,57.6,"利润率合格，月销稳定",""+ageFail,"Sorftime search/detail · 2026-10-10","淘汰，保留竞品参考"],
  ["上一批：A1/P2S nozzle","FAIL","利润选品","A1 nozzle","A1 喷头","加热组件","B0FR2J2HRL","https://www.amazon.com/dp/B0FR2J2HRL","Industrial & Scientific · 3D Printer Extruders",18.99,12.6,63,3.92,0.032,"10.21×5.11×3.00",0.032,0.07,56.0,"利润率合格，仍有细分销量",""+ageFail,"Sorftime search/detail · 2026-10-10","淘汰，保留竞品参考"],
  ["上一批：A1/P2S nozzle","FAIL","利润选品","A1 nozzle","A1 喷头","不锈钢热端","B0F6Y38GZK","https://www.amazon.com/dp/B0F6Y38GZK","Industrial & Scientific · 3D Printer Accessories",13.59,17.5,1081,3.92,0.032,"6.50×6.20×3.20",0.032,0.07,47.6,"月销高，利润率仍达标",""+ageFail,"Sorftime search/detail · 2026-10-10","淘汰，保留竞品参考"],
  ["上一批：A1/P2S nozzle","FAIL","利润选品","A1 nozzle","A1 喷头","加热组件","B0FG7VF7W1","https://www.amazon.com/dp/B0FG7VF7W1","Industrial & Scientific · 3D Printer Accessories",11.99,38.1,428,3.93,0.018,"12.60×9.50×2.21",0.044,0.10,43.4,"价格低，利润率接近门槛",""+ageFail,"Sorftime search/detail · 2026-10-10","淘汰，保留竞品参考"],

  ["本批：A1/P2S关联配件","PASS","关键词选品","Bambu Lab P2S accessories","P2S 进料缓冲器","Feed Buffer","B0GH5HKMDH","https://www.amazon.com/dp/B0GH5HKMDH","Industrial & Scientific",36.89,8.5,50,4.18,0.091,"13.41×10.11×4.70",0.106,0.24,76.1,"新品；P2S专用；利润率最高；月销达到验证阈值","","Sorftime 详情 · 2026-10-10","核验供应商与变体"],
  ["本批：A1/P2S关联配件","PASS","关键词选品","Bambu Lab A1/P2S accessories","A1/P2S PEI打印平台","Textured PEI Build Plate","B0HCB1D6TH","https://www.amazon.com/dp/B0HCB1D6TH","Industrial & Scientific",16.99,2.5,89,3.95,0.372,"31.09×27.00×1.60",0.372,0.83,60.7,"新品；双机型适配；体积和售价适中","","Sorftime 详情 · 2026-10-10","核验材质、尺寸和识别码"],
  ["本批：A1/P2S关联配件","PASS","关键词选品","Bambu Lab P2S parts","P2S挤出传动件","Hardened Steel Extruder Gear","B0H2WVB4W3","https://www.amazon.com/dp/B0H2WVB4W3","Industrial & Scientific",14.88,4.3,59,3.92,0.032,"6.50×6.30×3.20",0.032,0.07,61.6,"新品；细分维修件；利润率达标","","Sorftime 详情 · 2026-10-10","核验材质和耐磨性能"],
  ["本批：A1/P2S关联配件","PASS","关键词选品","Bambu Lab P2S accessories","P2S热端组件","Hotend Replacement","B0H9KK6HY9","https://www.amazon.com/dp/B0H9KK6HY9","Industrial & Scientific",17.99,2.5,95,3.93,0.091,"10.59×6.91×3.71",0.091,0.20,54.0,"新品；P2S专用；按搜索字段重算利润率","","Sorftime 搜索 · 2026-10-10","详情返回后再入库"],
  ["本批：A1/P2S关联配件","FAIL","关键词选品","Bambu Lab A1/P2S build plate","A1/P2S光滑PEI平台","Smooth PEI Build Plate","B0FHQDKZJJ","https://www.amazon.com/dp/B0FHQDKZJJ","Industrial & Scientific",24.95,40.3,356,3.91,0.408,"29.49×28.80×1.50",0.408,0.91,72.3,"毛利率高；月销稳定",""+ageFail,"Sorftime 详情 · 2026-10-10","仅作竞品参考"],
  ["本批：A1/P2S关联配件","FAIL","关键词选品","Bambu Lab A1 accessories","A1不锈钢热端组件","Stainless Hotend Kit","B0G48R7Q42","https://www.amazon.com/dp/B0G48R7Q42","Industrial & Scientific",22.99,10.4,350,3.92,0.018,"6.30×6.10×3.20",0.020,0.05,59.7,"利润率高；月销稳定",""+ageFail,"Sorftime 详情 · 2026-10-10","仅作竞品参考"],
  ["本批：A1/P2S关联配件","FAIL","关键词选品","Bambu Lab A1/P2S build plate","A1/P2S冷打印平台","Cold Build Plate","B0GYFHJJLJ","https://www.amazon.com/dp/B0GYFHJJLJ","Industrial & Scientific",24.99,18.1,258,3.90,0.399,"28.80×27.31×1.40",0.399,0.89,68.5,"月销稳定；多机型适配",""+ageFail,"Sorftime 详情 · 2026-10-10","仅作竞品参考"],
  ["本批：A1/P2S关联配件","FAIL","关键词选品","Bambu Lab A1/P2S accessories","Bambu刮刀工具","3D Printer Scraper","B0H8YLVCCG","https://www.amazon.com/dp/B0H8YLVCCG","Industrial & Scientific",19.99,18.5,207,3.93,0.109,"19.71×5.69×3.20",0.109,0.24,68.3,"高毛利；工具类配件",""+ageFail,"Sorftime 详情 · 2026-10-10","仅作竞品参考"],
  ["本批：A1/P2S关联配件","FAIL","关键词选品","Bambu Lab A1/P2S build plate","P2S/A1双纹理平台","Dual-Textured PEI Plate","B0G1L7X2R5","https://www.amazon.com/dp/B0G1L7X2R5","Industrial & Scientific",15.97,29.0,222,3.76,0.322,"28.91×27.79×0.99",0.322,0.72,61.8,"月销稳定；利润率合格",""+ageFail,"Sorftime 详情 · 2026-10-10","仅作竞品参考"],
  ["本批：A1/P2S关联配件","FAIL","关键词选品","Bambu Lab P2S accessories","P2S多路进料转接件","4-in-1 PTFE Adapter","B0FWQD4MPN","https://www.amazon.com/dp/B0FWQD4MPN","Industrial & Scientific",14.99,11.8,105,3.92,0.018,"6.60×6.20×2.90",0.018,0.04,61.0,"P2S多材料进料场景；利润率达标",""+ageFail,"Sorftime 详情 · 2026-10-10","仅作竞品参考"]
];

const wb = Workbook.create();
const summary = wb.worksheets.add("汇总");
const detail = wb.worksheets.add("两批明细");
const font = "Arial";

summary.showGridLines = false;
summary.getRange("A1").values = [["A1/P2S 两批利润选品汇总"]];
summary.getRange("A2").values = [["数据时间：2026-10-10；Amazon US；售价范围：10–40 USD；月销量不设上限。"]];
summary.getRange("A4:D8").values = [
  ["批次","总数","PASS","FAIL"],
  ["上一批：A1/P2S nozzle",20,10,10],
  ["本批：A1/P2S关联配件",10,4,6],
  ["合计",30,14,16],
  ["淘汰口径","","","上架超过10个月"],
];
summary.getRange("F4:F8").values = [["导出说明"],["PASS：价格、利润率、关联性与上架时效满足本轮筛选"],["FAIL：记录保留，淘汰理由写在明细表"],["上一批含 A1/P2S nozzle；本批排除了 nozzle 关键词"],["月销只展示，不作为上限淘汰条件"]];

detail.showGridLines = false;
detail.getRange("A1").values = [["两批产品明细（通过与淘汰均保留）"]];
detail.getRange("A2").values = [["说明：选品理由和淘汰理由均按 2026-10-10 的 Sorftime 结果整理；上架月数按 listing_date 计算。"]];
detail.getRange("A4:V4").values = [headers];
detail.getRange(`A5:V${rows.length+4}`).values = rows;

summary.getRange("A1:F1").format = { font: { name: font, size: 14, bold: true, color: "#1F2937" } };
summary.getRange("A2:F2").format = { font: { name: font, size: 10, italic: true, color: "#4B5563" } };
summary.getRange("A4:D4").format = { fill: "#1F4E78", font: { name: font, size: 10, bold: true, color: "#FFFFFF" }, horizontalAlignment: "center", verticalAlignment: "center" };
summary.getRange("A5:D8").format = { font: { name: font, size: 10 }, verticalAlignment: "center" };
summary.getRange("F4:F4").format = { fill: "#1F4E78", font: { name: font, size: 10, bold: true, color: "#FFFFFF" } };
summary.getRange("F5:F8").format = { font: { name: font, size: 10, color: "#374151" }, wrapText: true };
summary.getRange("A4:D8").format.borders = { preset: "all", style: "thin", color: "#D9E2F3" };
summary.getRange("A1:F8").format.font = { name: font, size: 10 };
summary.getRange("A1:F1").format.font = { name: font, size: 14, bold: true, color: "#1F2937" };
summary.getRange("A4:D4").format.font = { name: font, size: 10, bold: true, color: "#FFFFFF" };
summary.getRange("F4").format.font = { name: font, size: 10, bold: true, color: "#FFFFFF" };
summary.getRange("A1:F8").format.verticalAlignment = "center";
summary.getRange("A1:F8").format.autofitColumns();
summary.getRange("A1:F8").format.autofitRows();
summary.getRange("A1").format.columnWidth = 24;
summary.getRange("B1:D1").format.columnWidth = 12;
summary.getRange("F1:F8").format.columnWidth = 58;

detail.getRange("A1:V1").format = { font: { name: font, size: 14, bold: true, color: "#1F2937" } };
detail.getRange("A2:V2").format = { font: { name: font, size: 10, italic: true, color: "#4B5563" } };
detail.getRange("A4:V4").format = { fill: "#1F4E78", font: { name: font, size: 9, bold: true, color: "#FFFFFF" }, horizontalAlignment: "center", verticalAlignment: "center", wrapText: true };
detail.getRange(`A5:V${rows.length+4}`).format = { font: { name: font, size: 9 }, verticalAlignment: "center", wrapText: true };
detail.getRange(`J5:J${rows.length+4}`).format.numberFormat = "$#,##0.00";
detail.getRange(`K5:K${rows.length+4}`).format.numberFormat = "0.0";
detail.getRange(`L5:L${rows.length+4}`).format.numberFormat = "#,##0";
detail.getRange(`M5:M${rows.length+4}`).format.numberFormat = "$#,##0.00";
detail.getRange(`N5:N${rows.length+4}`).format.numberFormat = "0.000";
detail.getRange(`P5:P${rows.length+4}`).format.numberFormat = "0.000";
detail.getRange(`Q5:Q${rows.length+4}`).format.numberFormat = "$#,##0.00";
detail.getRange(`R5:R${rows.length+4}`).format.numberFormat = "0.0%";
// Stored margins are percentages such as 65.7, so use a custom display format rather than converting values.
detail.getRange(`R5:R${rows.length+4}`).format.numberFormat = "0.0\"%\"";
detail.getRange(`A4:V${rows.length+4}`).format.borders = { preset: "all", style: "thin", color: "#D9E2F3" };
detail.getRange(`B5:B${rows.length+4}`).conditionalFormats.add("containsText", { text: "PASS", format: { fill: "#E2F0D9", font: { color: "#1B5E20", bold: true } } });
detail.getRange(`B5:B${rows.length+4}`).conditionalFormats.add("containsText", { text: "FAIL", format: { fill: "#FCE4D6", font: { color: "#9C0006", bold: true } } });
detail.getRange("A4:V4").format.autofitRows();
detail.getRange(`A5:V${rows.length+4}`).format.autofitRows();
const widths = [22,9,12,20,18,20,14,31,34,11,10,10,10,12,21,10,12,12,36,32,28,24];
for (let i=0;i<widths.length;i++) detail.getRangeByIndexes(0,i,rows.length+4,1).format.columnWidth = widths[i];
detail.freezePanes.freezeRows(4);
detail.tables.add(`A4:V${rows.length+4}`, true, "TwoBatchSelectionTable");

wb.recalculate();
const inspect = await wb.inspect({kind:"table",sheetId:"两批明细",range:`A4:V12`,include:"values,formulas",tableMaxRows:10,tableMaxCols:22,maxChars:12000});
console.log(inspect.ndjson);
const errors = await wb.inspect({kind:"match",searchTerm:"#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!",options:{useRegex:true,maxResults:100},summary:"two batch export formula error scan"});
console.log(errors.ndjson);
const preview = await wb.render({sheetName:"汇总",range:"A1:F8",scale:1,format:"png"});
await fs.writeFile(`${outputDir}/summary.png`, new Uint8Array(await preview.arrayBuffer()));
const output = await SpreadsheetFile.exportXlsx(wb);
await output.save(`${outputDir}/A1_P2S_两批选品_含淘汰_20261010.xlsx`);
console.log(`${outputDir}/A1_P2S_两批选品_含淘汰_20261010.xlsx`);
