import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createRequire} from 'node:module';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const work=path.resolve(root,'..','..','work','database_workbook');
await fs.mkdir(work,{recursive:true});
const bundledModules=process.env.DATABASE_ARTIFACT_NODE_MODULES??path.resolve(path.dirname(process.execPath),'..','node_modules');
await fs.symlink(bundledModules,path.join(work,'node_modules'),'junction').catch(error=>{if(error.code!=='EEXIST')throw error;});
const {Workbook,SpreadsheetFile}=createRequire(path.join(work,'artifact-loader.cjs'))('@oai/artifact-tool');
const input=JSON.parse(await fs.readFile(path.join(work,'workbook_input.json'),'utf8'));
const previewDir=path.join(work,'workbook_previews');
await fs.mkdir(previewDir,{recursive:true});
const wb=Workbook.create();
const summary=wb.worksheets.add('Summary');
for(const source of input.sources) wb.worksheets.add(source.name);
const letters=n=>{let s='';for(let x=n;x>0;x=Math.floor((x-1)/26))s=String.fromCharCode(65+(x-1)%26)+s;return s;};
const sourceNames=new Map(input.sources.map(s=>[s.name,s]));
const settings={font:'Helvetica Neue',dark:'#233B50',light:'#D9E5EB'};
const hyperlinkMap=[];
const layout=[];

function base(sheet,title,endCol,lastRow){
  const extent=sheet.getRange(`A1:${endCol}${Math.max(lastRow,6)}`);
  extent.format.font={name:settings.font,size:10,color:'#222222'};
  extent.format.verticalAlignment='center';
  extent.format.rowHeight=14;
  sheet.showGridLines=false;
  sheet.getRange('A:A').format.columnWidth=2.83203125;
  sheet.getRange(`B2:${endCol}2`).format.borders={bottom:{style:'thin',color:settings.light}};
  sheet.getRange('B2').values=[[title]];
  sheet.getRange('B2').format.font={name:settings.font,size:14,color:settings.dark,bold:true};
  sheet.getRange('B2').format.rowHeight=22;
  sheet.getRange('B3').values=[[sheet.name]];
  sheet.getRange('B3').format.font={name:settings.font,size:10,color:'#777777'};
  sheet.getRange('A5').values=[['x']];
  sheet.getRange('A5').format.font={name:settings.font,size:10,color:'#CCCCCC'};
}

for(const source of input.sources){
  const sheet=wb.worksheets.getItem(source.name);
  const endCol=letters(source.columns.length+1),last=source.rows.length+5;
  base(sheet,source.title,endCol,last);
  const data=[source.columns,...source.rows.map(row=>source.columns.map(c=>row[c]??'NA'))];
  sheet.getRange(`B5:${endCol}${last}`).values=data;
  const header=sheet.getRange(`B5:${endCol}5`);
  header.format={fill:'#F2F2F2',font:{name:settings.font,size:10,bold:true,color:'#233B50'},horizontalAlignment:'center',verticalAlignment:'center',wrapText:true};
  header.format.rowHeight=30;
  const widths=[];
  source.columns.forEach((column,index)=>{
    const col=letters(index+2);
    let width=/^(?:Paper_ID|Sample_ID|Image_ID|Figure_ID|Measurement_ID|Structure_ID|Chemistry_ID|Fabrication_ID|Spectrum_ID|Provenance_ID|entity_id|split_group|dependence_group)$/.test(column)?31:/(?:evidence|description|caption|notes|extra_json|value_original_json|value_standard_json)/.test(column)?75:/(?:url|path)/.test(column)?62:/(?:json|reason|definition|condition|locator)/.test(column)?50:column==='title'?90:column==='field'||column==='parameter'||column==='property'?35:column==='review_status'?26:column.length>20?30:23;
    if(source.name==='Dictionary' && column==='description_zh')width=95;
    widths.push(width);
    sheet.getRange(`${col}5:${col}${Math.max(6,last)}`).format.columnWidth=width;
    if(source.rows.length){
      const body=sheet.getRange(`${col}6:${col}${last}`);
      body.format.wrapText=true;
      const numeric=source.rows.some(r=>typeof r[column]==='number');
      body.format.horizontalAlignment=numeric||['training_ready','model_input_allowed'].includes(column)?'right':'left';
      if(numeric){
        body.setNumberFormat(column==='missing_rate'?'0.0%':'0');
        if(column!=='missing_rate')source.rows.forEach((row,i)=>{
          const v=row[column];
          if(typeof v==='number' && !Number.isInteger(v)){
            const digits=Math.min(12,Math.max(1,(String(v).split('.')[1]??'').length,/e-(\d+)/i.test(String(v))?Number(String(v).match(/e-(\d+)/i)[1]):0));
            sheet.getRange(`${col}${i+6}`).setNumberFormat('0.'+'0'.repeat(digits));
          }
        });
      }
      if(/(?:url)$/.test(column)){
        for(let i=0;i<source.rows.length;i++){
          const value=source.rows[i][column];
          if(typeof value==='string' && /^https?:\/\/\S+$/.test(value))hyperlinkMap.push({sheet:source.name,cell:`${col}${i+6}`,url:value});
        }
        body.format.font={name:settings.font,size:10,color:'#336B87',underline:'single'};
      }
    }
  });
  // Fit final row heights to actual wrapped text at the final column widths.
  source.rows.forEach((row,index)=>{
    let lines=1;
    source.columns.forEach((column,j)=>{
      const value=String(row[column]??'NA');
      const weighted=[...value].reduce((sum,c)=>sum+(c.charCodeAt(0)>255?2:1),0);
      lines=Math.max(lines,...value.split('\n').map(x=>Math.ceil([...x].reduce((sum,c)=>sum+(c.charCodeAt(0)>255?2:1),0)/Math.max(10,widths[j]-2))));
    });
    sheet.getRange(`B${index+6}:${endCol}${index+6}`).format.rowHeight=Math.min(409,Math.max(14,lines*14));
  });
  sheet.freezePanes.freezeRows(5);
  sheet.freezePanes.freezeColumns(Math.min(source.columns.length+1,source.name==='Dictionary'?3:5));
  if(source.rows.length){
    const table=sheet.tables.add(`B5:${endCol}${last}`,true,`Data_${source.name}`);
    table.style='TableStyleLight1';
    table.showFilterButton=true;
    table.showBandedColumns=false;
    // Neutral plain header styling remains explicit after table creation.
    header.format.fill='#F2F2F2';
    header.format.font={name:settings.font,size:10,bold:true,color:'#233B50'};
  }
  layout.push({name:source.name,role:source.role,lastRow:last,lastColumn:endCol,columns:source.columns,rows:source.rows.length});
}

base(summary,'透明超疏水材料数据库','D',32);
summary.getRange('B5:B32').format.columnWidth=38;
summary.getRange('C5:C32').format.columnWidth=16;
summary.getRange('D5:D32').format.columnWidth=85;
summary.getRange('B5:D5').values=[['指标','记录数','范围与状态']];
summary.getRange('B5:D5').format={fill:'#F2F2F2',font:{name:settings.font,size:10,bold:true,color:settings.dark},horizontalAlignment:'center'};
const range=(name,column)=>{
  const source=sourceNames.get(name),col=letters(source.columns.indexOf(column)+2);
  return `'${name}'!${col}6:${col}${Math.max(6,source.rows.length+5)}`;
};
const metrics=[
  ['论文',`=COUNTA(${range('papers','Paper_ID')})`,'本轮已选原始研究，搜索候选另存文献目录'],
  ['样品/材料配方',`=COUNTA(${range('samples','Sample_ID')})`,'配方或材料记录数，不等同于独立物理试件数'],
  ['性能测量',`=COUNTA(${range('optical_properties','Measurement_ID')})+COUNTA(${range('wetting_properties','Measurement_ID')})`,'不同状态、波长及测试条件独立保留'],
  ['图像索引',`=COUNTA(${range('images','Image_ID')})`,'包含远程图像引用，不能当作已取得像素数量'],
  ['关联本地文件的图像索引',`=COUNTIFS(${range('images','asset_status')},"local_file")`,'多样品可引用同一完整图，索引不是文件数'],
  ['数值光谱',`=COUNTIFS(${range('spectra','point_count')},">0")`,'数字化点为B类，定义歧义保留在来源说明'],
  ['可直接正式训练的记录',`=COUNTIFS(${range('ML_master','training_ready')},TRUE)`,'全部待人工审核，本阶段未训练模型']
];
for(let i=0;i<metrics.length;i++){
  const row=i+6;summary.getRange(`B${row}`).values=[[metrics[i][0]]];summary.getRange(`C${row}`).formulas=[[metrics[i][1]]];summary.getRange(`D${row}`).values=[[metrics[i][2]]];
}
summary.getRange('C6:C12').setNumberFormat('0');summary.getRange('C6:C12').format.horizontalAlignment='right';
summary.getRange('B14:D14').values=[['审核状态','待人工审核','全部数据保持needs_human_review，不能视为人工确认。']];
summary.getRange('B14:D14').format.fill='#FFF2CC';
summary.getRange('B16:D16').values=[['候选指标','数值记录数','不做条件平均或缺失插补']];
summary.getRange('B16:D16').format={fill:'#F2F2F2',font:{name:settings.font,size:10,bold:true,color:settings.dark},horizontalAlignment:'center'};
const outputs=[['水静态接触角','water_contact_angle','wetting_properties'],['绝对透过率','transmittance','optical_properties'],['可见光平均透过率','visible_mean_transmittance','optical_properties'],['雾度','haze','optical_properties'],['滚动/滑动角','sliding_angle','wetting_properties']];
for(let i=0;i<outputs.length;i++){
  const row=i+17,[label,property,table]=outputs[i];summary.getRange(`B${row}`).values=[[label]];
  summary.getRange(`C${row}`).formulas=[[`=COUNTIFS(${range(table,'property')},"${property}",${range(table,'value_standard')},"<>NA")`]];
  summary.getRange(`D${row}`).values=[['未经人工验证，原始值与限定符在对应性能表']];
}
summary.getRange('C17:C21').format.horizontalAlignment='right';summary.getRange('C17:C21').setNumberFormat('0');
summary.getRange('B23:D23').values=[['本地已索引图像文件',input.quality.local_image_files,'原图与子图去重后的实际存在文件数量']];
summary.getRange('B24:D24').values=[['长字段外置数量',input.externalized.length,'Excel中给出完整文件路径，原文与SQLite仍保留全部内容']];
summary.getRange('B26:D26').values=[['切分规则','Paper_ID','后续按论文分组，避免同文献相似样品跨训练集与测试集']];
summary.getRange('B27:D27').values=[['图像输入','默认禁止','表征图与性能照片分开，核对许可和样品映射后再启用']];
summary.getRange('B28:D28').values=[['缺失值','NA','真实零值保留为数值0，未知或未报告不填补']];
summary.getRange('B30:D30').values=[['更新方法','重新构建','原始证据更新后运行建库、验证及Excel导出，详见README']];
summary.getRange('B31:D31').values=[['当前阶段','第一批试运行','论文、配方及性能仅覆盖本轮检索来源，尚需继续扩充']];
summary.getRange('B5:D31').format.rowHeight=14;
summary.getRange('D6:D31').format.wrapText=true;
summary.getRange('D6:D31').format.rowHeight=28;
layout.unshift({name:'Summary',role:'output',lastRow:31,lastColumn:'D',rows:0,columns:[]});

wb.recalculate();
console.log((await wb.inspect({kind:'table',range:'Summary!B5:D12',include:'values,formulas',tableMaxRows:8,tableMaxCols:3,maxChars:3500})).ndjson);
const errors=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:30},summary:'formula errors'});
console.log(errors.ndjson);
const xlsx=await SpreadsheetFile.exportXlsx(wb);
await xlsx.save(path.join(root,'processed_data','transparent_superhydrophobic_database.xlsx'));
await fs.rename(path.join(root,'processed_data','transparent_superhydrophobic_database.xlsx.inspect.ndjson'),path.join(work,'workbook.inspect.ndjson')).catch(error=>{if(error.code!=='ENOENT')throw error;});
for(const item of layout){
  const range=item.name==='Summary'?'B2:D31':`B2:${letters(Math.min(item.columns.length+1,7))}${Math.min(item.lastRow,10)}`;
  try{
    const image=await wb.render({sheetName:item.name,range,scale:1,format:'png'});
    await fs.writeFile(path.join(previewDir,item.name+'.png'),new Uint8Array(await image.arrayBuffer()));
  }catch(error){console.log(JSON.stringify({renderFailed:item.name,error:String(error)}));throw error;}
}
await fs.writeFile(path.join(work,'workbook_layout.json'),JSON.stringify({layout,hyperlinkMap},null,2));
console.log(JSON.stringify({status:'exported',sheets:layout.length,hyperlinks:hyperlinkMap.length,previewDir}));
