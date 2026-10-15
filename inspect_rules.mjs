import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load("E:/10.5-脚本/shared-direction-database-us-working.xlsx"));
const s = wb.worksheets.getItem("产品库_ASIN模板");
const dv = s.dataValidations?.items ?? [];
const cf = s.conditionalFormattings?.items ?? [];
const out = { dv: [], cf: [] };
for (const x of dv) { try { out.dv.push({ range: x.range, rule: x.rule, ...x }); } catch (e) { out.dv.push({error:e.message}); } }
for (const x of cf) { try { out.cf.push(x); } catch (e) { out.cf.push({error:e.message}); } }
console.log(JSON.stringify(out, null, 2));
