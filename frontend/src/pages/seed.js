export const dateCN = (time = Date.now()) => new Date(+time + 28800000).toISOString().slice(0, 10)
export const day = n => dateCN(Date.now() + n * 86400000)
const at = hours => new Date(Date.now() + hours * 3600000).toISOString()

// Dates are relative to the first visit, so the same scenarios stay reproducible after reset.
export function seed() {
  const vehicles = [
    ['小米','SU7','纯电轿车',5,32600], ['宝马','X5','SUV',5,48600],
    ['极氪','009','纯电 MPV',7,21800], ['奔驰','威霆','商务车',9,73500],
    ['小米','YU7','纯电 SUV',5,12500], ['宝马','X3','SUV',5,29600],
    ['问界','M9','增程 SUV',6,15600], ['理想','L6','增程 SUV',5,8200],
    ['奔驰','V 300 L','商务车',7,52600], ['极氪','7X','纯电 SUV',5,24800],
    ['理想','L9 六座版','增程 SUV',6,1200], ['小鹏','X9 七座版','纯电 MPV',7,2100],
  ].map(([brand,model,vehicle_type,seat_count,current_mileage],i) => ({
    id:i+1,brand,model,vehicle_type,seat_count,current_mileage,plate_no:'鄂A'+
      ['12345','23456','34567','45678','56789','67890','13579','24680','36912','25814','601X9','602X9'][i],
    status:({2:'使用中',3:'维修中',5:'停用'})[i] || '空闲', purchase_date:day(-400+i*21),
  }))
  const accounts = [
    {id:1,username:'qian',role:'驾驶员',driver:1,name:'钱志强'},
    {id:2,username:'dept-review-01',role:'部门审批人员',name:'林晓'},
    {id:3,username:'admin',role:'管理员',name:'陈宁'},
  ].map(a=>({...a,enabled:true,email:a.username+'@example.com',gender:a.id===1?'男':'女',phone:'000-00000000'}))
  const applications = [
    [1,1,1,'客户接送',-144,-140],[2,2,2,'资料交接',-98,-94],[3,11,1,'会务接待',-48,-46],
    [4,3,2,'外勤走访',-2,6],[5,1,1,'园区接送',-1,4],
    [6,5,1,'资料交接',24,26],[7,2,1,'设备取送',27,29],
  ].map(([id,vehicle,driver,purpose,start,end])=>({
    id,vehicle,driver,purpose,department:1,destination:['园区东门','行政楼','会展中心'][id%3],people:4,
    plan_start:at(start),plan_end:at(end),apply_status:id<6?'已通过':'待审批',
    approval_comment:id<6?'同意，请按时归还。':'',cancellations:id===6?[{id:1,reason:'资料改为线上交接',status:'待确认'}]:[],
    trip:id<=4?{actual_start:at(start),actual_end:id===4?null:at(end),start_mileage:vehicles[vehicle-1].current_mileage-(id===4?0:36),end_mileage:id===4?null:vehicles[vehicle-1].current_mileage}:null,
  }))
  const drivers = ['钱志强','周佳','李文','王丽','吴刚'].map((name,i)=>({
    name,id:i+1,department:i<2?1:2,license_no:'SAMPLE-00'+(i+1),license_type:i?'C1':'B1',gender:i%2?'女':'男',phone:'000-00000000',
  }))
  const insurance = vehicles.map(v=>({
    id:v.id,vehicle:v.id,company:'安行保险',insurance_type:'综合车险',policy_no:'CAR-2026-'+String(v.id).padStart(3,'0'),
    start_date:day(-320),end_date:day(v.id===1?9:v.id===4?20:v.id===6?-8:100+v.id*13),premium:2400+v.id*45,
  }))
  const maintenance = vehicles.slice(0,6).map(v=>({
    id:v.id,vehicle:v.id,maintenance_type:'常规保养',maintenance_date:day(-45-v.id),vendor:'车队服务中心',cost:300,
    mileage_at_service:v.current_mileage-500,next_service_mileage:v.current_mileage+(v.id===2?0:4500),description:'轮胎与制动检查',
  }))
  const violations = [1,5,2,11].map((vehicle,i)=>({
    id:i+1,vehicle,driver:i===2?2:1,violation_type:'【测试】'+(i%2?'违规变道':'违规停车'),location:i%2?'滨江大道':'园区东门',
    violation_time:at(-150-i*50),fine_amount:i%2?'200.00':'100.00',handle_status:i%2?'已处理':'未处理',handle_date:i%2?day(-3):null,
  }))
  return {epoch:crypto.randomUUID(),vehicles,applications,accounts,drivers,insurance,maintenance,violations,
    departments:[{id:1,name:'行政管理部',manager:'林晓',approver:2},{id:2,name:'车队运营部',manager:'周明'}]}
}
