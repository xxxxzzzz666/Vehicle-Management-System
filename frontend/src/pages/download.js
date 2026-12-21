import { strToU8, zipSync } from 'fflate'

const escape = value => String(value).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
function workbook(rows) {
  const ns='http://schemas.openxmlformats.org/'
  const rel=ns+'officeDocument/2006/relationships'
  const sheet=ns+'spreadsheetml/2006/main'
  const mime='application/vnd.openxmlformats-officedocument.spreadsheetml.'
  const relationships=(type,target)=>`<Relationships xmlns="${ns}package/2006/relationships"><Relationship Id="rId1" Type="${rel}/${type}" Target="${target}"/></Relationships>`
  const contents=rows.map(row=>'<row>'+row.map(v=>typeof v==='number'?`<c><v>${v}</v></c>`:`<c t="inlineStr"><is><t>${escape(v)}</t></is></c>`).join('')+'</row>').join('')
  return zipSync({
    '[Content_Types].xml':strToU8(`<Types xmlns="${ns}package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Override PartName="/xl/workbook.xml" ContentType="${mime}sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="${mime}worksheet+xml"/></Types>`),
    '_rels/.rels':strToU8(relationships('officeDocument','xl/workbook.xml')),
    'xl/workbook.xml':strToU8(`<workbook xmlns="${sheet}" xmlns:r="${rel}"><sheets><sheet name="用车统计" sheetId="1" r:id="rId1"/></sheets></workbook>`),
    'xl/_rels/workbook.xml.rels':strToU8(relationships('worksheet','worksheets/sheet1.xml')),
    'xl/worksheets/sheet1.xml':strToU8(`<worksheet xmlns="${sheet}"><cols><col min="1" max="7" width="20" customWidth="1"/></cols><sheetData>${contents}</sheetData></worksheet>`),
  })
}
export function download({period,vehicle_usage},action) {
  const rows=[['编号','品牌车型','车牌号','使用次数','占比（%）','开始日期','结束日期'],
    ...vehicle_usage.vehicles.map(v=>[v.vehicle_id,v.model,v.plate_no,v.count,v.share_percent,period.start,period.end])]
  if(action==='usage.xlsx')return new Response(workbook(rows),{headers:{'Content-Type':'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'}})
  const field=value=>'"'+String(value).replace(/^(?=\s*[=+@-])/,"'").replaceAll('"','""')+'"'
  return new Response('\ufeff'+rows.map(r=>r.map(field).join(',')).join('\r\n'),{headers:{'Content-Type':'text/csv;charset=utf-8'}})
}
