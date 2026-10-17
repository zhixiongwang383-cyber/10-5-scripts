import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";
const path = "E:/10.5-脚本/shared-direction-database-us-working.xlsx";
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load(path));
function nonblank(v){ return v !== null && v !== undefined && String(v).trim() !== ""; }
const product = wb.worksheets.getItem("产品库_ASIN模板");
const supply = wb.worksheets.getItem("供应链信息-二筛");
const prod = product.getRange("A7:AN303").values;
const sup = supply.getRange("A5:T615").values;
const pFields = {id:0,name:1,asin:4,price:6,monthly:7,source:8,purchase:9,margin:10,L:11,W:12,H:13,weight:14,chargeable:16,purchaseUSD:17,head:18,fba:19,commission:20,returnReserve:21,profit:24,netMargin:25,status:37,notes:38,sourceNotes:39};
const sFields = {id:0,name:1,supplier:4,link:5,type:6,unit:7,moq:8,sample:9,packFreight:10,cost:11,lead:12,quality:13,compliance:14,score:15,risk:16,next:17,conclusion:18,date:19};
const pSummary={rows:prod.length, distinctIds:new Set(prod.filter(r=>nonblank(r[0])).map(r=>r[0])).size, status:{}, missing:{}};
for(const r of prod){const st=String(r[pFields.status]??'').trim()||'(blank)'; pSummary.status[st]=(pSummary.status[st]||0)+1;}
for(const [k,c] of Object.entries(pFields)){pSummary.missing[k]=prod.filter(r=>!nonblank(r[c])).length;}
const sSummary={rows:sup.length, byNext:{}, byConclusion:{}, missing:{}, byId:{}};
for(const r of sup){const n=String(r[sFields.next]??'').trim()||'(blank)'; sSummary.byNext[n]=(sSummary.byNext[n]||0)+1; const c=String(r[sFields.conclusion]??'').trim()||'(blank)'; sSummary.byConclusion[c]=(sSummary.byConclusion[c]||0)+1; const id=String(r[sFields.id]??'').trim()||'(blank)'; sSummary.byId[id]=(sSummary.byId[id]||0)+1;}
for(const [k,c] of Object.entries(sFields)){sSummary.missing[k]=sup.filter(r=>!nonblank(r[c])).length;}
console.log(JSON.stringify({pSummary,sSummary},null,2));
