import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";
const p = "E:/10.5-脚本/shared-direction-database-us-working_rebuilt.xlsx";
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load(p));
const s = wb.worksheets.getItem("产品库_ASIN模板_重建");
const tables = (s.tables?.items ?? []).map(t => ({name:t.name, address:t.getRange?.()?.address ?? null, style:t.style}));
const all = await wb.inspect({kind:"table", sheetId:"产品库_ASIN模板_重建", maxChars:8000, tableMaxRows:3, tableMaxCols:8});
const errs = await wb.inspect({kind:"match", searchTerm:"#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!", options:{useRegex:true,maxResults:20}, summary:"full error scan"});
console.log(JSON.stringify({sheet:s.name, used:s.getUsedRange()?.address, tables, inspect:all.ndjson, errors:errs.ndjson},null,2));
