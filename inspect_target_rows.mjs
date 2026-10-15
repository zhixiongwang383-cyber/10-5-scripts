import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load("E:/10.5-脚本/shared-direction-database-us-working_rebuilt.xlsx"));
const s=wb.worksheets.getItem("产品库_ASIN模板_重建");
const rows=s.getRange("A7:AO303").values;
const asins=["B0F2F3MC7X","B0HH9J6QQS","B0HHDYXB74","B0HJ1GFM8W","B0HFMHS5F6","B0GSDHP3XS","B0HDTF3B5J","B0HLL562LL","B0DCN3362C","B0HG4VD84K","B0GYRCZV4M","B0HJVWPKTZ","B0HBWTJY9N","B0GRJ75SYG"];
const out=[];
for(let i=0;i<rows.length;i++) if(asins.includes(rows[i][1])) out.push({row:i+7, no:rows[i][0], asin:rows[i][1], name:rows[i][2], price:rows[i][8], status:rows[i][12], S:rows[i][18],T:rows[i][19],U:rows[i][20],V:rows[i][21],W:rows[i][22],X:rows[i][23],Y:rows[i][24],Z:rows[i][25],AA:rows[i][26],AB:rows[i][27],AC:rows[i][28],AD:rows[i][29],note:rows[i][13]});
console.log(JSON.stringify(out,null,2));
