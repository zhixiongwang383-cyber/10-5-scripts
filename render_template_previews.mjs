import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";
const outDir = "E:/10.5-脚本/outputs/Amazon_精铺_领星ERP本地工作流包_20261017/校验与预览";
const path = "E:/10.5-脚本/outputs/Amazon_精铺_领星ERP本地工作流包_20261017/04_FBA采购发货人工填写模板.xlsx";
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load(path));
await fs.mkdir(outDir, { recursive: true });
for (const sh of wb.worksheets.items) {
  const safe = sh.name.replace(/[\\/:*?"<>|]/g, "_");
  const png = await wb.render({ sheetName: sh.name, autoCrop: "all", scale: 1, format: "png" });
  await fs.writeFile(`${outDir}/${safe}.png`, new Uint8Array(await png.arrayBuffer()));
  console.log(`rendered ${sh.name}`);
}
