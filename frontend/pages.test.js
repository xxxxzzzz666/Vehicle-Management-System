import {test} from 'node:test'
import assert from 'node:assert/strict'
import {day,seed} from './src/pages/seed.js'
import {act,coverage,dashboard,reminders} from './src/pages/workflow.js'
import {localRequest} from './src/pages/store.js'

test('overlapping requests are checked again at approval',()=>{
  const db=seed(), [driver,reviewer]=db.accounts
  const form={vehicle:11,people:6,purpose:'接送',destination:'东门',plan_start:day(3)+'T08:00:00+08:00',plan_end:day(3)+'T10:00:00+08:00'}
  const a=act(db,driver,[],form), b=act(db,driver,[],form)
  act(db,reviewer,[a.id,'review'],{decision:'approve'})
  assert.throws(()=>act(db,reviewer,[b.id,'review'],{decision:'approve'}))
  assert.throws(()=>act(db,driver,[a.id,'depart'],{}))
  assert.equal(dashboard(db,{}).vehicle_usage.total,4)
})
test('departure and return update the odometer once',()=>{
  const db=seed(), [driver]=db.accounts
  act(db,driver,[5,'depart'],{})
  assert.throws(()=>act(db,driver,[5,'depart'],{}))
  assert.throws(()=>act(db,driver,[5,'return'],{end_mileage:1}))
  act(db,driver,[5,'return'],{end_mileage:32625})
  assert.equal(db.vehicles[0].status,'空闲')
  assert.equal(db.vehicles[0].current_mileage,32625)
  assert.equal(dashboard(db,{}).vehicle_usage.total,5)
})
test('a gap keeps the reminder, contiguous renewal clears it',()=>{
  const db=seed(), vehicle=db.vehicles[0]
  const renewal={vehicle:1,start_date:day(11),end_date:day(376)}
  db.insurance.push(renewal)
  assert.equal(coverage(db,vehicle).coverage_status,'临期')
  renewal.start_date=day(10)
  assert.equal(coverage(db,vehicle).coverage_status,'在保')
  assert.equal(reminders(db,db.accounts[2]).groups[0].count,1)
})
test('per-tab permissions, profile, CRUD, cancellation, payment, reset', async()=>{
  function storage(){
    const map=new Map()
    return {getItem:k=>map.get(k),setItem:(k,v)=>map.set(k,v),removeItem:k=>map.delete(k)}
  }
  for(const k of ['localStorage','sessionStorage']) Object.defineProperty(globalThis,k,{value:storage(),configurable:true})
  globalThis.location={origin:'http://localhost'}
  const call=(tab,path,data,method=data?'POST':'GET')=>localRequest('/api/'+path,data,method,tab)
  for(const name of ['qian','dept-review-01','admin'])await call(name,'auth/login/',{username:name,quick:true})
  await assert.rejects(call('qian','manage/accounts/'))
  await call('qian','auth/profile/',{name:'测试姓名'},'PATCH')
  assert.equal((await call('qian','auth/profile/')).name,'测试姓名')
  await call('admin','manage/vehicles/',{plate_no:'新车',status:'空闲'})
  await call('admin','manage/vehicles/13/',{model:'X'},'PATCH')
  assert.equal((await call('qian','vehicles/13/')).model,'X')
  await call('admin','manage/vehicles/13/',undefined,'DELETE')
  await assert.rejects(call('admin','manage/vehicles/1/',undefined,'DELETE'))
  await call('dept-review-01','applications/6/cancel/1/review/',{decision:'confirm'})
  assert.equal((await call('qian','applications/?id=6')).results[0].apply_status,'已取消')
  const pay='accounts/my-violations/1/simulate-payment/'
  await call('qian',pay,{})
  await assert.rejects(call('qian',pay,{}))
  assert.equal((await call('admin','manage/violations/1/')).handle_status,'已处理')
  await localRequest('/reset/',{},'POST','admin')
  await assert.rejects(call('qian','auth/me/'))
})
