import {seed,day,dateCN} from './seed.js'
import {act,applications,byId,candidates,check,coverage,dashboard,get,labels,next,pending,reminders} from './workflow.js'

const key='vehicle-management-system:pages:v1'
const error403=()=>Object.assign(new Error('请重新选择体验角色。'),{status:403})
const publicUser=({id,username,role,driver,enabled})=>({id,username,role,driver,enabled})
const starter=a=>a.id<=3
const relations={vehicles:'vehicle',drivers:'driver',departments:'department',accounts:'approver'}
const kinds=['accounts','vehicles','departments','drivers','violations','insurance','maintenance']

function page(rows,q,url) {
  const term=(q.search||'').toLowerCase().replaceAll(' ','')
  rows=rows.filter(r=>(!q.id||r.id===+q.id)&&(!term||Object.values(r).join(' ').toLowerCase().replaceAll(' ','').includes(term)))
  const size=Math.max(1,Math.min(100,+q.page_size||10))
  const total_pages=Math.max(1,Math.ceil(rows.length/size))
  const n=Math.max(1,Math.min(+q.page||1,total_pages))
  function link(i){
    if(i<1||i>total_pages)return null
    url.searchParams.set('page',i)
    return url.pathname+url.search
  }
  return {count:rows.length,total_pages,page:n,results:rows.slice((n-1)*size,n*size),previous:link(n-1),next:link(n+1)}
}
async function digest(password,salt) {
  const en=new TextEncoder()
  const k=await crypto.subtle.importKey('raw',en.encode(password),'PBKDF2',false,['deriveBits'])
  const bits=await crypto.subtle.deriveBits({name:'PBKDF2',hash:'SHA-256',iterations:200000,salt:en.encode(salt)},k,256)
  return btoa(String.fromCharCode(...new Uint8Array(bits)))
}
async function setPassword(a,password) {
  check(password?.length>=8,'请使用至少 8 位的虚构密码。')
  a.salt=crypto.randomUUID()
  a.hash=await digest(password,a.salt)
}
async function valid(a,pw) {
  return a.hash ? a.hash===await digest(pw,a.salt) : starter(a)&&pw==='FleetDemo!'
}
async function manage(db,user,kind,id,action,data,method){
  const list=db[kind], old=id?get(list,id):null
  if(method==='DELETE'){
    check(kind!=='accounts'||!starter(old),'保留三个预置体验账号。')
    const field=relations[kind]
    if(field)check(![...kinds,'applications'].some(k=>db[k].some(x=>x[field]===old.id)),'已有记录关联，无法删除。')
    list.splice(list.indexOf(old),1)
    return
  }
  if(action==='access'){
    check(kind==='accounts'&&old.id!==user.id,'不能停用当前账号。')
    old.enabled=data.enabled
    old.version=(old.version||0)+1
    return
  }
  const row={...old,...data,id:old?.id||next(list)}
  for(const name of ['driver','vehicle','department','approver','seat_count','current_mileage','mileage_at_service','next_service_mileage']){
    if(row[name]!=null)row[name]=Number(row[name])
  }
  for(const [k,f] of Object.entries(relations))if(row[f]!=null)get(db[k],row[f])
  const unique={accounts:'username',vehicles:'plate_no',drivers:'license_no',departments:'name',insurance:'policy_no'}[kind]
  if(unique)check(row[unique]?.trim()&&!list.some(x=>x!==old&&x[unique].toLowerCase()===row[unique].toLowerCase()),'唯一标识不能为空或与已有记录重复。')
  if(kind==='accounts'){
    check(!old||!starter(old)||(old.role===row.role&&(old.driver??null)===(row.driver??null)),'预置角色与驾驶员绑定不可更换。')
    if(row.role==='驾驶员')check(row.driver&&!list.some(x=>x!==old&&x.driver===row.driver),'请选择尚未绑定的驾驶员。')
    else row.driver=null
    if(row.role!=='部门审批人员')check(!db.departments.some(d=>d.approver===row.id),'请先更换部门审批人员。')
    if(!old||row.password)await setPassword(row,row.password)
    delete row.password
    row.enabled??=true
    row.version=(old?.version||0)+(old?.id===user.id?0:1)
  }
  if(kind==='vehicles')row.current_mileage??=0
  if(kind==='insurance')check(row.start_date<=row.end_date,'保单结束日期不能早于生效日。')
  if(kind==='violations'){
    if(row.handle_status==='已处理')row.handle_date ||= day(0)
    else row.handle_date=null
  }
  if(old)Object.assign(old,row)
  else list.push(row)
}
async function route(db,session,url,data,method){
  const [section,id,action,...rest]=url.pathname.split('/').filter(Boolean).slice(1)
  const q=Object.fromEntries(url.searchParams)
  const list=rows=>page(rows,q,url)
  if(section==='demo')return {mode:'pages',accounts:db.accounts.filter(starter).map(publicUser)}
  if(section==='auth'&&id==='login'){
    const a=db.accounts.find(x=>x.username===data.username)
    check(a?.enabled,'账号不存在或已停用。可重置体验数据。')
    check((data.quick&&starter(a))||await valid(a,data.password),'体验密码不正确。')
    sessionStorage.setItem(session,JSON.stringify({epoch:db.epoch,id:a.id,version:a.version||0}))
    return {user:publicUser(a)}
  }
  if(section==='auth'&&id==='logout'){sessionStorage.removeItem(session);return}
  const token=JSON.parse(sessionStorage.getItem(session)||'{}')
  const u=byId(db.accounts,token.id)
  if(!u?.enabled||token.epoch!==db.epoch||token.version!==(u.version||0))throw error403()
  const driver=u.role==='驾驶员'
  if(section==='auth'){
    if(id==='me')return publicUser(u)
    if(id==='change-password'){
      check(await valid(u,data.current_password),'当前体验密码不正确。')
      await setPassword(u,data.new_password)
      return
    }
    if(id==='profile'){
      const d=byId(db.drivers,u.driver)
      if(data){
        for(const k of ['name','gender','phone','email'])if(k in data){
          if(d&&k!=='email')d[k]=data[k]
          else u[k]=data[k]
        }
      }
      return {...publicUser(u),name:d?.name||u.name,phone:d?d.phone:u.phone,gender:d?d.gender:u.gender,
        email:u.email,license_type:d?.license_type,departments:db.departments.filter(x=>d?x.id===d.department:x.approver===u.id).map(x=>x.name)}
    }
  }
  if(section==='vehicles')return id?get(db.vehicles,id):list(db.vehicles.filter(v=>!q.status||q.status===v.status))
  if(section==='reminders')return reminders(db,u)
  if(section==='applications'){
    if(id==='recommendations'){check(driver);return candidates(db,q)}
    if(method!=='GET')return act(db,u,[id,action,...rest],data)
    return list(applications(db,u).filter(a=>!q.status||(q.status==='cancel_pending'?pending(a):a.apply_status===q.status))
      .reverse().map(a=>{const r=labels(db,a);return {...r,plate:r.vehicle_name,applicant:r.driver_name}}))
  }
  if(section==='trip-history'){
    check(driver||u.role==='管理员')
    return list(applications(db,u).filter(a=>a.trip).map(a=>{
      const t=labels(db,a)
      return {...t,...a.trip,application_id:a.id,plate_no:t.vehicle_name}
    }).filter(t=>{
      const when=dateCN(Date.parse(t.actual_start))
      return (!q.start||when>=q.start)&&(!q.end||when<=q.end)&&(!q.status||(t.actual_end?'returned':'open')===q.status)
    }).sort((a,b)=>Date.parse(b.actual_start)-Date.parse(a.actual_start)))
  }
  if(section==='accounts'&&id==='my-violations'){
    check(driver)
    const records=db.violations.filter(v=>v.driver===u.driver)
    if(action){
      const r=get(records,action)
      check(rest[0]==='simulate-payment'&&r.handle_status!=='已处理'&&r.violation_type?.startsWith('【测试】'),'仅允许模拟处理未办结的测试记录。')
      r.handle_status='已处理'
      r.handle_date=day(0)
      return labels(db,r)
    }
    return list(records.map(r=>labels(db,r)).sort((a,b)=>Date.parse(b.violation_time)-Date.parse(a.violation_time)))
  }
  check(section==='manage'&&u.role==='管理员')
  if(id==='dashboard'){
    const report=dashboard(db,q)
    if(action)return (await import('./download.js')).download(report,action)
    return report
  }
  check(kinds.includes(id))
  if(id==='insurance'&&action==='by-vehicle'){
    const rows=db.vehicles.map(v=>coverage(db,v)).filter(v=>
      (!q.policy||byId(v.policies,q.policy))&&(!q.search||JSON.stringify(v).toLowerCase().includes(q.search.toLowerCase())))
    delete q.search
    return list(rows)
  }
  if(method!=='GET')return manage(db,u,id,action,rest[0],data,method)
  const rows=db[id].map(r=>labels(db,id==='accounts'?publicUser(r):r))
  if(action)return get(rows,action)
  return list(rows.reverse())
}

// All tabs share records. Serialize read-modify-write so simultaneous approvals cannot overwrite each other.
export async function localRequest(path,data,method,tab){
  const run=async()=>{
    const raw=localStorage.getItem(key)
    let db=raw?JSON.parse(raw):seed()
    if(path==='/reset/'){
      localStorage.setItem(key,JSON.stringify(seed()))
      return
    }
    const result=await route(db,key+':'+tab,new URL(path,location.origin),data,method)
    if(!raw||method!=='GET')localStorage.setItem(key,JSON.stringify(db))
    return result
  }
  return navigator.locks?navigator.locks.request(key,run):run()
}
