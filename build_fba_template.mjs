import fs from "node:fs/promises";
import { Workbook, SpreadsheetFile } from "@oai/artifact-tool";

const outDir = "E:/10.5-脚本/outputs/Amazon_精铺_领星ERP本地工作流包_20261017";
await fs.mkdir(outDir, { recursive: true });
const wb = Workbook.create();
const font = "Aptos";
const navy = "#1F4E78";
const blue = "#DDEBF7";
const paleBlue = "#EAF3F8";
const yellow = "#FFF2CC";
const gray = "#F2F2F2";
const red = "#FCE4D6";
const green = "#E2F0D9";
const border = "#D9E1F2";

function colLetter(n) {
  let s = "";
  while (n > 0) { const r = (n - 1) % 26; s = String.fromCharCode(65 + r) + s; n = Math.floor((n - 1) / 26); }
  return s;
}
function setup(name, title, note, headers, tableName, rows=50) {
  const sh = wb.worksheets.add(name);
  const last = colLetter(headers.length);
  sh.showGridLines = false;
  sh.mergeCells(`A1:${last}1`);
  sh.getRange("A1").values = [[title]];
  sh.getRange(`A1:${last}1`).format = { fill: navy, font: { name: font, size: 14, bold: true, color: "#FFFFFF" }, horizontalAlignment: "left", verticalAlignment: "center" };
  sh.getRange(`A1:${last}1`).format.rowHeight = 28;
  sh.mergeCells(`A2:${last}2`);
  sh.getRange("A2").values = [[note]];
  sh.getRange(`A2:${last}2`).format = { fill: paleBlue, font: { name: font, size: 10, color: "#404040" }, wrapText: true, verticalAlignment: "center" };
  sh.getRange(`A2:${last}2`).format.rowHeight = 36;
  sh.getRange(`A4:${last}4`).values = [headers];
  sh.getRange(`A4:${last}4`).format = { fill: navy, font: { name: font, size: 10, bold: true, color: "#FFFFFF" }, wrapText: true, horizontalAlignment: "center", verticalAlignment: "center", borders: { preset: "all", style: "thin", color: border } };
  sh.getRange(`A4:${last}4`).format.rowHeight = 32;
  const blank = Array.from({length: rows}, () => Array(headers.length).fill(null));
  sh.getRange(`A5:${last}${4+rows}`).values = blank;
  sh.getRange(`A5:${last}${4+rows}`).format = { fill: blue, font: { name: font, size: 10, color: "#203040" }, wrapText: true, verticalAlignment: "center", borders: { preset: "all", style: "thin", color: border } };
  sh.tables.add(`A4:${last}${4+rows}`, true, tableName);
  sh.freezePanes.freezeRows(4);
  return sh;
}
function applyWidths(sh, widths) {
  widths.forEach((w, i) => sh.getRange(`${colLetter(i+1)}:${colLetter(i+1)}`).format.columnWidth = w);
}
function addValidation(sh, col, values, start=5, end=54) {
  sh.getRange(`${col}${start}:${col}${end}`).dataValidation = { rule: { type: "list", values } };
}
function setFormats(sh, ranges) { for (const [range, fmt] of Object.entries(ranges)) sh.getRange(range).format.numberFormat = fmt; }
function addStatusColor(sh, range) {
  sh.getRange(range).conditionalFormats.add("containsText", { text: "阻塞", format: { fill: red, font: { color: "#9C0006", bold: true } } });
  sh.getRange(range).conditionalFormats.add("containsText", { text: "异常", format: { fill: red, font: { color: "#9C0006", bold: true } } });
  sh.getRange(range).conditionalFormats.add("containsText", { text: "完成", format: { fill: green, font: { color: "#006100", bold: true } } });
}

// Usage sheet
const use = wb.worksheets.add("使用说明");
use.showGridLines = false;
use.mergeCells("A1:H1"); use.getRange("A1").values = [["FBA采购发货人工填写模板"]];
use.getRange("A1:H1").format = { fill: navy, font: { name: font, size: 16, bold: true, color: "#FFFFFF" }, verticalAlignment: "center" }; use.getRange("A1:H1").format.rowHeight = 32;
use.mergeCells("A3:H3"); use.getRange("A3").values = [["使用范围：产品筛选、供应商核价、领星ERP采购、质检收货、装箱、FBA交接、物流跟踪和异常留痕。原始商品工作簿只读，领星ERP保存执行记录，本模板保存计划、审批、回执和对账。"]];
use.getRange("A3:H3").format = { fill: paleBlue, font: { name: font, size: 10 }, wrapText: true, verticalAlignment: "center" }; use.getRange("A3:H3").format.rowHeight = 42;
use.getRange("A5:B5").values = [["填写顺序", "动作"]]; use.getRange("A5:B5").format = { fill: navy, font: { name: font, bold: true, color: "#FFFFFF" }, borders: { preset: "all", style: "thin", color: border } };
use.getRange("A6:B14").values = [
  [1, "从产品库筛选状态为“通过”的产品，建立商品与ERP档案。"],
  [2, "从供应链信息表选择供应商，补齐锁价、MOQ、包装运费、交期、品质和合规。"],
  [3, "样品通过后填写采购单，在领星ERP建立采购单并回填ERP编号。"],
  [4, "领星收货或人工收货后填写质检结果，质检通过才进入装箱。"],
  [5, "用仓库实测数据填写装箱清单，生成FBA手工交接资料。"],
  [6, "在领星或Seller Central完成货件操作，将计划ID、货件ID、标签和运输信息回填。"],
  [7, "物流过程按事件追加记录，收货后核对发出数量、接收数量和差异。"],
  [8, "异常记录必须关联到PO、shipment、箱号或tracking，不覆盖原记录。"],
  [9, "完成任务后保留ERP导出、照片、标签和签收证据，并将run目录归档。"],
];
use.getRange("A6:B14").format = { font: { name: font, size: 10 }, wrapText: true, verticalAlignment: "center", borders: { preset: "all", style: "thin", color: border } };
use.getRange("A6:A14").format.fill = blue;
use.getRange("A16:B16").values = [["颜色", "含义"]]; use.getRange("A16:B16").format = { fill: navy, font: { name: font, bold: true, color: "#FFFFFF" }, borders: { preset: "all", style: "thin", color: border } };
use.getRange("A17:B20").values = [["蓝色", "人工填写或从领星/源文件回填"], ["灰色", "Codex计算或只读字段"], ["黄色", "待补资料或需要人工确认"], ["红色", "阻塞或异常，不能进入下一阶段"]];
use.getRange("A17:B20").format = { font: { name: font, size: 10 }, borders: { preset: "all", style: "thin", color: border } }; use.getRange("A17").format.fill=blue; use.getRange("A18").format.fill=gray; use.getRange("A19").format.fill=yellow; use.getRange("A20").format.fill=red;
use.mergeCells("D5:H5"); use.getRange("D5").values = [["数据归属"]]; use.getRange("D5:H5").format = { fill: navy, font: { name: font, bold: true, color: "#FFFFFF" } };
use.getRange("D6:H10").values = [
  ["Codex", "读取文件、计算、校验、生成计划、版本和异常报告", null, null, null],
  ["现有MCP", "补充市场或供应商原始资料，保留查询时间和来源", null, null, null],
  ["领星ERP", "商品、供应商、采购、库存、物流和执行状态", null, null, null],
  ["人工", "确认产品事实、供应商、采购预算、ERP操作和回执", null, null, null],
  ["状态原则", "计划状态与ERP执行成功分开记录，缺回执时保持待回执", null, null, null],
];
use.getRange("D6:H10").format = { font: { name: font, size: 10 }, wrapText: true, verticalAlignment: "center", borders: { preset: "all", style: "thin", color: border } };
use.mergeCells("A23:H23"); use.getRange("A23").values = [["关键门禁：产品状态通过、供应商资料完整、样品通过、采购单已确认、ERP收货与质检已回填、外箱数据实测、装箱数量闭合、货件和物流回执齐全。"]]; use.getRange("A23:H23").format = { fill: yellow, font: { name: font, size: 10, bold: true }, wrapText: true }; use.getRange("A23:H23").format.rowHeight = 36;
applyWidths(use, [12, 36, 4, 16, 20, 20, 20, 20]);
use.freezePanes.freezeRows(5);

// Status board
const board = setup("状态看板", "FBA采购发货状态看板", "一行代表一个商品批次或一个run_id。只保留当前状态和下一步，详细记录放在对应工作表。", ["run_id","产品编号","ASIN","店铺","站点","当前阶段","状态","负责人","下一步","截止日期","ERP对象编号","最后更新时间","阻塞原因","证据路径","版本"], "StatusBoard", 80);
applyWidths(board, [22,12,16,14,12,18,14,12,30,14,22,18,28,30,10]);
addValidation(board,"F",["产品建档","供应商核价","样品确认","采购审批","采购执行","质检收货","装箱准备","FBA人工交接","物流跟踪","收货核对","已关闭"]);
addValidation(board,"G",["待资料","待计划","待复核","待领星执行","已执行待回执","进行中","完成","异常","阻塞","取消"]);
setFormats(board,{"J5:J84":"yyyy-mm-dd","L5:L84":"yyyy-mm-dd hh:mm"}); addStatusColor(board,"G5:G84");

// Product/ERP master
const item = setup("商品与ERP档案", "商品与领星ERP档案", "从现有产品库和供应链表合并后填写。规格来源必须区分实测、估算、换算和人工确认。原始工作簿只读。", ["record_id","product_id","product_name","ASIN","amazon_url","store","marketplace","seller_sku","fnsku","barcode_type","pack_qty","material_color_spec","unit_L_cm","unit_W_cm","unit_H_cm","unit_weight_kg","spec_source","prep_requirement","label_requirement","hazmat_expiry","filter_status","supplier_id","supplier_name","supplier_currency","supplier_unit_cost","pack_freight_per_unit","MOQ","lead_days","quality_compliance_status","ERP_product_id","ERP_product_status","source_file","source_updated_at","revision_no","updated_by","updated_at","remarks"], "ItemMaster", 80);
applyWidths(item, [18,12,22,16,32,14,12,18,18,16,10,28,12,12,12,14,14,18,18,18,14,18,24,14,16,18,10,10,20,18,18,34,18,10,14,18,28]);
addValidation(item,"Q",["实测","估算","换算","人工确认","未知"]); addValidation(item,"U",["通过","待复核","不通过","待补资料"]); addValidation(item,"AC",["待确认","合格","部分合格","不合格"]); addValidation(item,"AE",["待建档","已建档","暂停","已停用"]);
setFormats(item,{"M5:O84":"0.00","P5:P84":"0.000","Y5:Z84":"0.00","AA5:AB84":"0","AG5:AG84":"yyyy-mm-dd hh:mm"}); addStatusColor(item,"U5:U84");

// Supplier quotes
const quote = setup("供应商核价", "供应商核价与定标", "一行代表一个产品和一家供应商。报价、MOQ、包装运费、交期、品质和合规未确认时，不得进入采购单。", ["quote_id","product_id","product_name","supplier","supplier_type","1688_link","sku_spec_confirmed","unit_price","currency","MOQ","sample_fee","pack_freight_per_unit","estimated_unit_cost","lead_days","quality_after_sales","compliance_us_experience","score_1_5","risk_notes","next_step","conclusion","quote_date","valid_until","sample_status","selected_flag","evidence_path","reviewer","reviewed_at","remarks"], "SupplierQuotes", 100);
applyWidths(quote, [18,12,22,24,14,36,18,12,10,10,12,18,18,10,24,24,12,30,14,14,14,14,14,12,32,14,18,28]);
for(let r=5;r<=104;r++) quote.getRange(`M${r}`).formulas = [[`=IF(H${r}="","",H${r}+L${r})`]];
addValidation(quote,"I",["CNY","USD"]); addValidation(quote,"S",["核价","索样","要资料","待复核","完成"]); addValidation(quote,"T",["待确认","样品待确认","可定标","不通过"]); addValidation(quote,"W",["未索样","已索样","已收到","通过","不通过","不适用"]); addValidation(quote,"X",["是","否"]);
setFormats(quote,{"H5:H104":"0.00","K5:M104":"0.00","Q5:Q104":"0.0","U5:V104":"yyyy-mm-dd","AA5:AA104":"yyyy-mm-dd hh:mm"}); quote.getRange("M5:M104").format = { fill: gray, font: { name: font, size: 10, color: "#404040" }, numberFormat: "0.00", borders: { preset: "all", style: "thin", color: border } };

// Purchase orders
const po = setup("采购单", "采购单与领星ERP执行回执", "一行代表一条采购单明细。下单后必须回填供应商确认号、领星采购单号和原始状态。公式列只读。", ["po_id","po_version","run_id","product_id","ASIN","seller_sku","supplier","supplier_confirm_ref","order_date","promised_date","warehouse","order_qty","confirmed_qty","received_qty","rejected_qty","unit_cost","currency","pack_freight_per_unit","sample_fee","goods_value","total_purchase_cost","short_qty","MOQ","erp_po_id","erp_status_raw","purchase_status","qc_status","actual_received_date","source_quote_id","evidence_path","owner","updated_at","remarks"], "PurchaseOrders", 80);
applyWidths(po, [18,10,20,12,16,18,24,24,14,14,18,12,14,14,14,12,10,18,12,16,18,12,10,18,22,16,14,18,18,30,14,18,28]);
for(let r=5;r<=84;r++) { po.getRange(`T${r}`).formulas = [[`=IF(L${r}="","",L${r}*P${r})`]]; po.getRange(`U${r}`).formulas = [[`=IF(L${r}="","",T${r}+L${r}*R${r}+S${r})`]]; po.getRange(`V${r}`).formulas = [[`=IF(L${r}="","",MAX(L${r}-N${r}-O${r},0))`]]; }
addValidation(po,"Q",["CNY","USD"]); addValidation(po,"Z",["待确认","已下单","生产中","待收货","已收货","取消","异常"]); addValidation(po,"AA",["未检","待检","合格","部分合格","不合格"]);
setFormats(po,{"I5:J84":"yyyy-mm-dd","L5:O84":"0","P5:P84":"0.00","R5:V84":"0.00","W5:W84":"0","AB5:AB84":"yyyy-mm-dd","AF5:AF84":"yyyy-mm-dd hh:mm"}); po.getRange("T5:V84").format = { fill: gray, font: { name: font, size: 10, color: "#404040" }, borders: { preset: "all", style: "thin", color: border } };
addStatusColor(po,"Z5:AA84");

// QC
const qc = setup("质检验收", "质检与到货验收", "一行代表一个采购批次的汇总检查。缺陷明细和照片路径必须在不合格或部分合格时补齐。", ["qc_id","po_id","product_id","lot_id","seller_sku","received_qty","inspect_qty","accept_qty","reject_qty","pending_qty","balance_check","inspection_date","inspector","conclusion","defect_category","defect_description","defect_qty","evidence_path","qc_status","updated_at","remarks"], "QCRecords", 80);
applyWidths(qc, [18,18,12,18,18,14,14,14,14,14,14,16,14,16,18,34,12,30,14,18,28]);
for(let r=5;r<=84;r++) qc.getRange(`K${r}`).formulas = [[`=IF(F${r}="","",F${r}-H${r}-I${r}-J${r})`]];
addValidation(qc,"N",["合格","部分合格","不合格","待确认"]); addValidation(qc,"S",["待检","进行中","已完成","异常"]);
setFormats(qc,{"F5:K84":"0","L5:L84":"yyyy-mm-dd","Q5:Q84":"0","T5:T84":"yyyy-mm-dd hh:mm"}); qc.getRange("K5:K84").format = { fill: gray, font: { name: font, size: 10 }, numberFormat: "0", borders: { preset: "all", style: "thin", color: border } }; addStatusColor(qc,"S5:S84");

// Packing
const pack = setup("装箱清单", "仓库实测装箱清单", "一行代表一个箱内SKU行。多SKU混箱时重复 carton_id。所有尺寸和重量必须来自实测或人工确认。", ["packing_id","shipment_id","carton_id","carton_seq","product_id","ASIN","seller_sku","fnsku","lot_id","units","outer_L_cm","outer_W_cm","outer_H_cm","gross_weight_kg","net_weight_kg","measurement_source","mixed_carton","label_file","label_photo_path","seal_time","reviewer","reviewed_at","packing_status","remarks"], "PackingList", 120);
applyWidths(pack, [18,18,18,10,12,16,18,18,18,10,14,14,14,16,16,14,12,28,32,18,14,18,14,28]);
addValidation(pack,"P",["实测","人工确认","估算"]); addValidation(pack,"Q",["是","否"]); addValidation(pack,"W",["待装箱","装箱中","待复核","已确认","异常"]);
setFormats(pack,{"J5:J124":"0","K5:O124":"0.00","T5:V124":"yyyy-mm-dd hh:mm"}); addStatusColor(pack,"W5:W124");

// Handoff
const hand = setup("FBA人工交接", "FBA货件人工交接与领星回执", "一行代表一次货件交接。领星或Seller Central计划、货件、目的仓和官方标签由人工执行后回填。", ["handoff_id","shipment_id","run_id","store","marketplace","product_id","seller_sku","planned_units","packed_units","qty_gap","carton_count","packing_manifest_path","erp_plan_id","erp_shipment_id","sc_plan_id","destination_warehouse","split_plan","transport_mode","official_label_files","carrier_or_forwarder","pickup_time","handoff_time","handoff_by","receiver","tracking_no","currency","freight_cost","handoff_status","evidence_path","change_reason","updated_at","remarks"], "FBAHandoff", 80);
applyWidths(hand, [18,18,20,14,12,12,18,14,14,12,12,32,18,18,18,18,18,16,30,24,18,18,14,14,24,10,14,18,30,28,18,28]);
for(let r=5;r<=84;r++) hand.getRange(`J${r}`).formulas = [[`=IF(H${r}="","",H${r}-I${r})`]];
addValidation(hand,"Z",["CNY","USD"]); addValidation(hand,"AB",["待准备","待领星执行","已交接待确认","已确认","退回","异常"]); setFormats(hand,{"H5:J84":"0","U5:V84":"yyyy-mm-dd hh:mm","AA5:AA84":"0.00","AE5:AE84":"yyyy-mm-dd hh:mm"}); hand.getRange("J5:J84").format = { fill: gray, font: { name: font, size: 10 }, numberFormat: "0", borders: { preset: "all", style: "thin", color: border } }; addStatusColor(hand,"AB5:AB84");

// Tracking
const track = setup("物流追踪", "物流追踪与收货核对", "一行代表一个运输单或运输腿。物流事件按时间追加，不覆盖历史。无接口时人工粘贴状态和证据路径。", ["tracking_id","shipment_id","handoff_id","carrier","service_type","tracking_no","origin","destination","ship_date","eta","latest_event_time","latest_location","current_status","ship_cartons","ship_units","received_cartons","received_units","damage_units","qty_gap","last_checked_at","source_note","screenshot_path","exception_id","next_action_date","owner","updated_at","remarks"], "TrackingRecords", 100);
applyWidths(track, [18,18,18,20,16,24,18,18,14,14,18,20,16,14,14,16,16,14,12,18,30,32,18,18,14,18,28]);
for(let r=5;r<=104;r++) track.getRange(`S${r}`).formulas = [[`=IF(O${r}="","",O${r}-Q${r}-R${r})`]];
addValidation(track,"M",["待发运","已发运","运输中","到仓待收","部分收货","已收货","异常"]); setFormats(track,{"I5:J104":"yyyy-mm-dd","K5:K104":"yyyy-mm-dd hh:mm","N5:S104":"0","T5:T104":"yyyy-mm-dd hh:mm","X5:X104":"yyyy-mm-dd","Z5:Z104":"yyyy-mm-dd hh:mm"}); track.getRange("S5:S104").format = { fill: gray, font: { name: font, size: 10 }, numberFormat: "0", borders: { preset: "all", style: "thin", color: border } }; addStatusColor(track,"M5:M104");

// Exceptions
const ex = setup("异常记录", "采购发货异常记录", "一行代表一个异常。P1必须停止相关任务并指定负责人、截止时间和证据。异常关闭前不能把任务标记为完成。", ["exception_id","related_type","related_id","product_id","po_id","shipment_id","category","severity","found_at","found_by","description","affected_qty","evidence_path","containment_action","owner","due_date","status","root_cause","corrective_action","verification_result","closed_at","closed_by","remarks"], "Exceptions", 100);
applyWidths(ex, [18,16,20,12,18,18,20,14,18,14,36,14,32,30,14,14,18,28,30,28,18,14,28]);
addValidation(ex,"G",["资料缺失","数量差异","QC缺陷","标签箱规","交接退回","物流延误","FBA收货差异","价格/交期变化","其它"]); addValidation(ex,"H",["P1停止","P2待处理","P3记录"]); addValidation(ex,"Q",["open","investigating","action_pending","resolved","waived"]); setFormats(ex,{"I5:I104":"yyyy-mm-dd hh:mm","P5:P104":"yyyy-mm-dd","U5:U104":"yyyy-mm-dd hh:mm"}); addStatusColor(ex,"Q5:Q104");

// Dictionary
const dict = setup("字段字典", "字段字典与数据来源", "先看字段字典，再填写人工模板。source_system 用于区分产品工作簿、MCP、领星ERP和人工实测。", ["field_name","sheet","type","required_at","source_system","write_rule","validation","lingxing_concept","notes"], "FieldDictionary", 60);
applyWidths(dict, [28,22,14,18,18,36,36,26,40]);
const dictRows = [
  ["product_id","商品与ERP档案","text","建档","产品工作簿","只读关联键","不能为空且唯一","内部SKU/商品编码","不要用图片公式结果作为主键"],
  ["ASIN","商品与ERP档案","text","建档","产品工作簿","只读或人工核对","与商品编号对应","Amazon商品/ASIN","必须与店铺和站点一起核对"],
  ["seller_sku","商品与ERP档案","text","建档","人工/领星","回填领星商品","不能为空","Seller SKU","源工作簿缺失时必须人工补齐"],
  ["spec_source","商品与ERP档案","enum","装箱前","人工","选择来源","实测/估算/换算/人工确认","包装规格来源","最终装箱必须为实测或人工确认"],
  ["supplier_unit_cost","商品与ERP档案","number","采购审批","供应链表/人工","锁价后回填","金额和币种齐全","采购单价","产品库采购价仅用于初筛"],
  ["po_id","采购单","text","下单","人工/领星","追加记录","唯一","采购单号","变更生成新版本"],
  ["erp_po_id","采购单","text","下单后","领星ERP","回填","有ERP回执才推进","领星采购单号","保留原始状态"],
  ["packing units","装箱清单","integer","装箱","仓库实测","人工填写","非负整数","装箱数量","总量必须与计划一致"],
  ["outer dimensions","装箱清单","number","装箱","仓库实测","人工填写","cm且大于0","外箱规格","不能直接使用竞品推断"],
  ["erp_shipment_id","FBA人工交接","text","交接后","领星/人工","回填","需证据","FBA货件号","没有回执保持待回执"],
  ["tracking_no","物流追踪","text","出库","领星/货代/人工","追加记录","同一货件不重复","运单号","状态时间不得倒序"],
  ["exception_id","异常记录","text","异常","Codex/人工","唯一编号","关联ID存在","异常单","未关闭异常阻塞相关任务"],
];
dict.getRange("A5:I16").values = dictRows; dict.getRange("A5:I16").format = { fill: blue, font: { name: font, size: 10 }, wrapText: true, verticalAlignment: "center", borders: { preset: "all", style: "thin", color: border } };

// Global styles and row heights
for (const sh of wb.worksheets.items) {
  const used = sh.getUsedRange();
  if (used) used.format.font = { name: font, size: 10 };
}

wb.recalculate();
const check = await wb.inspect({ kind: "workbook,sheet,table", maxChars: 12000, tableMaxRows: 4, tableMaxCols: 8 });
await fs.writeFile(`${outDir}/校验与预览/template_inspect.ndjson`, check.ndjson ?? String(check));
const out = await SpreadsheetFile.exportXlsx(wb);
await out.save(`${outDir}/04_FBA采购发货人工填写模板.xlsx`);
console.log(JSON.stringify({ output: `${outDir}/04_FBA采购发货人工填写模板.xlsx`, sheets: wb.worksheets.items.map(s=>s.name) }, null, 2));
