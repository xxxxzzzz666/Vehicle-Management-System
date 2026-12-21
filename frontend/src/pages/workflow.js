import { day, dateCN } from './seed.js'

export function check(ok, message = '当前身份无法执行该操作。') {
  if (!ok) throw new Error(message)
}
export const byId = (list,id) => list.find(r=>r.id===Number(id))
export function get(list,id) {
  const row = byId(list,id)
  check(row,'找不到这条记录，请刷新。')
  return row
}
export const next = list => Math.max(0,...list.map(x=>x.id))+1
export const pending = row => row.cancellations.find(c=>c.status==='待确认')
export const model = v => [v.brand,v.model].filter(Boolean).join(' ')
export function labels(db,row) {
  const v=byId(db.vehicles,row.vehicle)
  return {...row,vehicle_name:v?.plate_no,vehicle_model_name:v && model(v),driver_name:byId(db.drivers,row.driver)?.name,
    department_name:byId(db.departments,row.department)?.name,approver_name:byId(db.accounts,row.approver)?.username}
}
export function applications(db,user) {
  return db.applications.filter(a=>user.role==='管理员'||(user.role==='驾驶员'?a.driver===user.driver:
    get(db.departments,a.department).approver===user.id))
}
export function fits(db,v,a) {
  return v.status==='空闲' && v.seat_count>=Number(a.people) && !db.applications.some(b=>
    b!==a && b.vehicle===v.id && b.apply_status==='已通过' && !b.trip?.actual_end &&
    Date.parse(b.plan_start)<Date.parse(a.plan_end) && Date.parse(b.plan_end)>Date.parse(a.plan_start))
}
export function candidates(db,a) {
  check(Date.parse(a.plan_start)>Date.now() && Date.parse(a.plan_end)>Date.parse(a.plan_start),'请选择未来时段，归还时间应晚于出车时间。')
  check(Number.isInteger(+a.people)&&a.people>0,'用车人数须为正整数。')
  return db.vehicles.filter(v=>fits(db,v,a)).sort((x,y)=>x.seat_count-y.seat_count||x.current_mileage-y.current_mileage||x.id-y.id)
}
export function act(db,user,[id,action,cid],data) {
  const driver=user.role==='驾驶员', reviewer=user.role==='部门审批人员'
  if (!id) {
    check(driver)
    const d=get(db.drivers,user.driver)
    check(data.purpose?.trim() && data.destination?.trim(),'请填写事由和目的地。')
    check(byId(candidates(db,data),data.vehicle),'该车辆已不可用，请重新查找。')
    const row={...data,id:next(db.applications),driver:d.id,department:d.department,apply_status:'待审批',trip:null,cancellations:[]}
    db.applications.push(row)
    return row
  }
  const a=get(applications(db,user),id)
  const v=get(db.vehicles,a.vehicle)
  const now=new Date().toISOString()
  const note=data.comment?.trim()
  if (action==='cancel' && cid) {
    const c=pending(a)
    check(reviewer && c?.id===+cid)
    check(data.decision==='confirm'||note,'请填写拒绝原因。')
    c.status=data.decision==='confirm'?'已确认':'已拒绝'
    c.comment=note
    if(c.status==='已确认') a.apply_status='已取消'
    return a
  }
  check(!pending(a),'取消申请待确认。')
  if(action==='cancel'){
    check(driver&&!a.trip&&['待审批','已通过'].includes(a.apply_status))
    check(data.reason?.trim(),'请填写取消原因。')
    a.cancellations.push({id:next(a.cancellations),reason:data.reason,status:'待确认'})
  } else if(action==='review'){
    check(reviewer&&a.apply_status==='待审批')
    if(data.decision==='approve'){
      check(Date.parse(a.plan_end)>Date.now()&&fits(db,v,a),'用车时段已过或车辆已被占用。')
      a.apply_status='已通过'
    } else {
      check(note,'请填写拒绝原因。')
      a.apply_status='已拒绝'
    }
    a.approval_comment=note
  } else {
    check(driver&&a.apply_status==='已通过')
    if(action==='depart'){
      check(!a.trip && Date.parse(a.plan_start)<=Date.now() && Date.now()<Date.parse(a.plan_end),'请在获批时段内登记出车。')
      check(fits(db,v,a),'车辆不可用。')
      v.status='使用中'
      a.trip={actual_start:now,start_mileage:v.current_mileage}
      return a.trip
    }
    check(action==='return'&&a.trip&&!a.trip.actual_end)
    const end=Number(data.end_mileage)
    check(Number.isFinite(end)&&end>=a.trip.start_mileage,'归还读数不能低于出车里程。')
    Object.assign(a.trip,{actual_end:now,end_mileage:end,use_remark:data.remark})
    v.current_mileage=Math.max(v.current_mileage,end)
    v.status='空闲'
  }
  return a
}
export function coverage(db,v) {
  const policies=db.insurance.filter(p=>p.vehicle===v.id).sort((a,b)=>a.start_date.localeCompare(b.start_date))
  const today=day(0), limit=day(30)
  let last
  for(const p of policies){
    if(p.end_date<today) continue
    if(last ? Date.parse(p.start_date)-Date.parse(last.end_date)>86400000 : p.start_date>today) break
    if(!last||last.end_date<p.end_date) last=p
  }
  const next_start=policies.find(p=>p.start_date>today)?.start_date
  const coverage_status=last?(last.end_date<=limit?'临期':'在保'):!policies.length?'未投保':policies.some(p=>p.end_date<today)?'已过期':'未生效'
  return {...v,coverage_status,covered_until:last?.end_date,next_start,last,policies:policies.map(p=>({
    ...labels(db,p),coverage:p.end_date<today?'已过期':p.start_date>today?'未生效':p.end_date<=limit?'临近到期':'在保'
  }))}
}
function reminder(db,row){
  const v=get(db.vehicles,row.vehicle)
  return {...row,vehicle__brand:v.brand,vehicle__model:v.model,vehicle__plate_no:v.plate_no,
    driver__name:byId(db.drivers,row.driver)?.name,department__name:byId(db.departments,row.department)?.name}
}
export const due=db=>db.vehicles.map(v=>coverage(db,v)).filter(v=>v.coverage_status==='临期')
  .map(v=>reminder(db,v.last)).sort((a,b)=>a.end_date.localeCompare(b.end_date))
export function reminders(db,u) {
  const groups=[]
  const add=(kind,items)=>groups.push({kind,count:items.length,items})
  const apps=applications(db,u)
  if(u.role==='驾驶员'){
    add('driver_violations',db.violations.filter(r=>r.driver===u.driver&&r.handle_status!=='已处理').map(r=>reminder(db,r)))
    add('driver_departures',apps.filter(r=>r.apply_status==='已通过'&&!r.trip&&!pending(r)&&Date.parse(r.plan_end)>Date.now()).map(r=>reminder(db,r)))
  }else if(u.role==='部门审批人员'){
    add('application_review',apps.filter(a=>a.apply_status==='待审批'&&!pending(a)).map(a=>reminder(db,a)))
    add('cancellation_review',apps.filter(pending).map(a=>{
      const v=get(db.vehicles,a.vehicle)
      return {id:a.id,application_id:a.id,reason:pending(a).reason,application__vehicle__brand:v.brand,application__vehicle__model:v.model,
        application__vehicle__plate_no:v.plate_no,application__driver__name:get(db.drivers,a.driver).name}
    }))
  }else{
    add('insurance_due',due(db))
    add('service_due',db.vehicles.flatMap(v=>{
      const m=db.maintenance.filter(r=>r.vehicle===v.id&&r.next_service_mileage!=null)
        .sort((a,b)=>b.maintenance_date.localeCompare(a.maintenance_date)||b.id-a.id)[0]
      return m&&+v.current_mileage>=+m.next_service_mileage?[{...v,schedule_id:m.id,service_mileage:m.next_service_mileage}]:[]
    }))
  }
  return {groups,count:groups.reduce((n,g)=>n+g.count,0)}
}
export function dashboard(db,q){
  const start=q.start||day(-29),end=q.end||day(0)
  check(start<=end,'结束日期不能早于开始日期。')
  const trips=db.applications.filter(a=>a.trip&&dateCN(Date.parse(a.trip.actual_start))>=start&&dateCN(Date.parse(a.trip.actual_start))<=end)
  const vehicles=db.vehicles.map(v=>{
    const count=trips.filter(a=>a.vehicle===v.id).length
    return {vehicle_id:v.id,plate_no:v.plate_no,model:model(v),count,share_percent:trips.length?Number((count*100/trips.length).toFixed(2)):0}
  }).sort((a,b)=>b.count-a.count)
  const items=due(db)
  return {period:{start,end},snapshot_date:day(0),vehicle_usage:{total:trips.length,vehicles},
    fleet:{total:vehicles.length,by_status:Object.fromEntries(['空闲','使用中','维修中','停用'].map(s=>[s,db.vehicles.filter(v=>v.status===s).length]))},
    pending_applications:db.applications.filter(a=>a.apply_status==='待审批'&&!pending(a)).length,
    pending_cancellations:db.applications.filter(pending).length,open_violations:db.violations.filter(v=>v.handle_status!=='已处理').length,
    expiring_insurance:{count:items.length,items:items.slice(0,10)}}
}
