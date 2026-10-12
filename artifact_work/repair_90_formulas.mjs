import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";
const path="E:/10.5-脚本/shared-direction-database-us-working.xlsx";
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(path));
const s=wb.worksheets.getItem("产品库_ASIN模板");
const formulas={
  L:r=>`=IF(ISNUMBER(AH${r}),AH${r},"")`,
  W:r=>`=IF(COUNT(S${r}:U${r})=3,S${r}*T${r}*U${r}/6000,"")`,
  X:r=>`=IF(ISNUMBER(V${r}),MAX(V${r},IF(ISNUMBER(W${r}),W${r},0)),"")`,
  Y:r=>`=IF(AND(ISNUMBER(Q${r}),Q${r}>0),Q${r}/$B$3,"")`,
  Z:r=>`=IF(ISNUMBER(X${r}),X${r}*$D$3/$B$3,"")`,
  AB:r=>`=IF(ISNUMBER(I${r}),I${r}*$F$3,"")`,
  AC:r=>`=IF(ISNUMBER(I${r}),I${r}*$H$3,"")`,
  AD:r=>`=IF(AND(ISNUMBER(I${r}),I${r}>0),I${r}*1%,"")`,
  AE:r=>`=IF(AND(ISNUMBER(I${r}),ISNUMBER(AF${r})),I${r}*AF${r},"")`,
  AF:r=>`=IF(AND(ISNUMBER(I${r}),I${r}>0),$J$3,"")`,
  AG:r=>`=IF(AND(ISNUMBER(I${r}),I${r}>0,ISNUMBER(Y${r}),ISNUMBER(Z${r}),ISNUMBER(AA${r}),ISNUMBER(AB${r}),ISNUMBER(AC${r}),ISNUMBER(AD${r})),I${r}-Y${r}-Z${r}-AA${r}-AB${r}-AC${r}-AD${r},"")`,
  AH:r=>`=IF(AND(ISNUMBER(AG${r}),ISNUMBER(I${r}),I${r}>0),AG${r}/I${r},"")`,
  AI:r=>`=IF(AND(ISNUMBER(AG${r}),ISNUMBER(AE${r})),AG${r}-AE${r},"")`,
  AJ:r=>`=IF(AND(ISNUMBER(AI${r}),ISNUMBER(I${r}),I${r}>0),AI${r}/I${r},"")`,
  AK:r=>`=IF(AND(ISNUMBER(AI${r}),ISNUMBER(Y${r}),ISNUMBER(Z${r})),IF(Y${r}+Z${r}>0,AI${r}/(Y${r}+Z${r}),""),"")`,
  AL:r=>`=IF(AND(ISNUMBER(I${r}),I${r}>0),$L$3,"")`,
  AM:r=>`=IF(AND(ISNUMBER(AH${r}),ISNUMBER(AL${r})),AH${r}-AL${r},"")`,
  AN:r=>`=IF(AND(ISNUMBER(AG${r}),ISNUMBER(I${r}),ISNUMBER(AL${r}),ISNUMBER(Y${r}),ISNUMBER(Z${r})),IF(Y${r}+Z${r}>0,(AG${r}-I${r}*AL${r})/(Y${r}+Z${r}),""),"")`,
  AO:r=>`=IF(AND(ISNUMBER(AH${r}),AH${r}>=0),AH${r},"")`,
};
for(const [col,make] of Object.entries(formulas)){
  const start=["AK","AN"].includes(col) ? 18 : 57;
  s.getRange(`${col}${start}:${col}107`).formulas=Array.from({length:108-start},(_,i)=>[make(i+start)]);
}
const chk=await wb.inspect({kind:"formula",sheetId:"产品库_ASIN模板",range:"W57:Z57",maxChars:2000,options:{maxResults:10}});
console.log(chk.ndjson);
wb.recalculate();
const out=await SpreadsheetFile.exportXlsx(wb);
await out.save(path);
console.log(JSON.stringify({repairedRows:"57:107",formulaColumns:Object.keys(formulas).length,output:path}));
