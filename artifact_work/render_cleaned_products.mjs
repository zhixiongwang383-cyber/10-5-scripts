import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const root = "E:/10.5-脚本";
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load(root + "/shared-direction-database-us-working.xlsx"));
const blob = await wb.render({sheetName:"产品库_ASIN模板",range:"A6:V17",scale:1,format:"png"});
const output = root + "/artifact_work/margin_cleanup_verified.png";
await fs.writeFile(output, new Uint8Array(await blob.arrayBuffer()));
console.log(output);
