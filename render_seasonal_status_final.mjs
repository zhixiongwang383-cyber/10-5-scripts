import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load("E:/10.5-脚本/shared-direction-database-us-working_rebuilt.xlsx"));
const p = await wb.render({sheetName:"产品库_ASIN模板_重建", range:"A6:O15", scale:1, format:"png"});
await fs.writeFile("E:/10.5-脚本/inspect_output/product_seasonal_status_final.png", new Uint8Array(await p.arrayBuffer()));
console.log("rendered");
