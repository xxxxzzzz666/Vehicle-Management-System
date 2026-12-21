<script setup>
import { computed, onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import { request, pages } from './api'
import fleetWordmark from './fleet-wordmark.png?inline'
import paymentCode from './payment-demo.svg?inline'
import Directory from './Directory.vue'
import Dashboard from './Dashboard.vue'
import AccountMenu from './AccountMenu.vue'

const endpoints = { vehicles: '/api/vehicles/', applications: '/api/applications/', reminders: '/api/reminders/', trips: '/api/trip-history/', violations: '/api/accounts/my-violations/' }
const names = { vehicles: '车辆查询', applications: '用车申请', reminders: '我的提醒', trips: '用车记录', violations: '我的违章', directory: '基础资料管理', dashboard: '管理仪表盘' }
const user = ref(null)
const loadingSession = ref(true)
const demo = ref(null)
const auth = reactive({ username: '', password: '' })
const authError = ref('')
const authBusy = ref(false)
const logoutError = ref('')
const tab = ref('home')
const page = ref(null)
const reminders = ref(null)
const applicationId = ref(null)
const details = ref(null)
const detailDialog = ref(null)
function reminderVehicle(kind, row) {
  const prefix = kind === 'service_due' ? '' : kind === 'cancellation_review' ? 'application__vehicle__' : 'vehicle__'
  return [row[prefix + 'brand'], row[prefix + 'model']].filter(Boolean).join(' ')
}
const reminderTypes = {
  insurance_due: ['保单临近到期', r => r.vehicle__plate_no + ' · ' + r.policy_no + ' · ' + r.end_date + ' 到期'],
  service_due: ['已到保养里程', r => r.plate_no + ' · 当前 ' + r.current_mileage + ' km · 保养里程 ' + r.service_mileage + ' km'],
  application_review: ['待审批用车申请', r => r.vehicle__plate_no + ' · ' + r.driver__name + ' · ' + r.department__name + ' · ' + r.purpose],
  cancellation_review: ['待确认取消请求', r => r.application__vehicle__plate_no + ' · ' + r.application__driver__name + ' · ' + r.reason],
  driver_violations: ['未结违章', r => r.vehicle__plate_no + ' · ' + (r.violation_type || '违章') + ' · ' + r.handle_status],
  driver_departures: ['近期用车安排', r => r.vehicle__plate_no + ' · ' + r.purpose + ' · ' + formatDate(r.plan_start)],
}
const directoryTarget = ref(null)
const applicationReminder = kind => ['application_review', 'cancellation_review', 'driver_departures'].includes(kind)
const statusClass = state => ({
  空闲: 'state-idle', 使用中: 'state-active', 维修中: 'state-service', 停用: 'state-disabled',
})[state]
const pending = ref(false)
const error = ref('')
const notice = ref('')
const departureFeedback = ref(null)
const currentTime = ref(Date.now())

function departureRestriction(row) {
  if (currentTime.value < Date.parse(row.plan_start)) {
    return '可登记出车时间：' + formatDate(row.plan_start) + '（北京时间）'
  }
  if (currentTime.value >= Date.parse(row.plan_end)) return '获批用车时段已结束。'
  return ''
}
const filters = reactive({ search: '', status: '', start: '', end: '' })
const draft = reactive({ plan_start: '', plan_end: '', people: 5, purpose: '', destination: '' })
const choices = ref([])
const vehicle = ref('')
const searchMessage = ref('')
const looking = ref(false)
const mutating = ref(false)
const reviewNote = reactive({})
const actions = reactive({})
const blankAction = () => ({ reason: '', comment: '', mileage: '', remark: '' })
const isDriver = computed(() => user.value?.role === '驾驶员')
const isApprover = computed(() => user.value?.role === '部门审批人员')
const tabs = computed(() => Object.entries(names).filter(([key]) => {
  if (key === 'trips') return ['管理员', '驾驶员'].includes(user.value?.role)
  if (key === 'directory' || key === 'dashboard') return user.value?.role === '管理员'
  if (key === 'violations') return isDriver.value
  return true
}))
const tiles = {
  vehicles: ['M3 16v-4l3-7h12l3 7v4H3Zm1-6h16M5 16v3m14-3v3M6 13h2m8 0h2', '查找车辆与查看状态'],
  applications: ['M8 5H5v16h14V5h-3M8 3h8v5H8zM8 12h8m-8 4h5', '办理用车申请与审批'],
  reminders: ['M18 8a6 6 0 0 0-12 0c0 7-3 8-3 8h18s-3-1-3-8Zm-8 12h4', '查看待办和业务提醒'],
  trips: ['M4 19h16M6 15l4-5 4 2 4-7M15 5h3v3', '查看出车与归还记录'],
  violations: ['M12 3 2 20h20L12 3zm0 6v5m0 3v.1', '查看个人交通违章'],
  directory: ['M3 6h7l2 2h9v12H3zM3 11h18', '维护车辆、人员和业务档案'],
  dashboard: ['M3 3h8v8H3zM13 3h8v5h-8zM13 10h8v11h-8zM3 13h8v8H3z', '查看车辆和用车统计'],
}
const searchPlaceholder = {
  vehicles: '车牌、品牌或型号',
  applications: '品牌、车型、车牌、驾驶员或事由',
  trips: '品牌、车型、车牌或驾驶员',
  violations: '品牌、车型、车牌、违章类型或地点',
}
function openReminder(kind, item) {
  if (applicationReminder(kind)) navigate('applications', item.application_id ?? item.id)
  else if (kind === 'driver_violations') navigate('violations', item.id)
  else openDirectory(kind === 'insurance_due' ? 'insurance' : 'maintenance', item.schedule_id ?? item.id)
}
function openDirectory(section, id) {
  navigate('directory')
  directoryTarget.value = { section, id }
}
const vehicleStates = ['空闲', '使用中', '维修中', '停用']
const applicationStates = ['待审批', '已通过', '已拒绝', '已取消']
const date = new Intl.DateTimeFormat('zh-CN', { timeZone: 'Asia/Shanghai', dateStyle: 'short', timeStyle: 'short', hour12: false })
const formatDate = value => date.format(new Date(value))
const vehicleName = row => [row.brand, row.model].filter(Boolean).join(' ') || '—'
let pageVersion = 0
let lastListUrl = ''
let refreshing = false
let timer
const refreshTick = ref(0)

function refreshVisible() {
  currentTime.value = Date.now()
  if (!user.value || document.hidden || authBusy.value || mutating.value) return
  if (['directory', 'dashboard'].includes(tab.value)) refreshTick.value++
  else if (endpoints[tab.value] && !pending.value && !refreshing && !detailDialog.value?.open) {
    if (tab.value === 'reminders' || lastListUrl) load(lastListUrl, true)
  }
}

function refreshOnFocus() {
  if (!document.hidden) refreshVisible()
}

onUnmounted(() => {
  window.removeEventListener('storage', syncDemo)
  window.clearInterval(timer)
  document.removeEventListener('visibilitychange', refreshOnFocus)
})
let choiceVersion = 0

async function load(link, background = false) {
  const version = ++pageVersion
  if (background) refreshing = true
  else {
    pending.value = true
    error.value = ''
    page.value = null
    lastListUrl = ''
  }
  try {
    if (tab.value === 'reminders') {
      const result = await request(endpoints.reminders)
      if (version === pageVersion) reminders.value = result
      return
    }
    const params = new URLSearchParams(Object.entries(filters).filter(([, value]) => value.trim()))
    if (['applications', 'violations'].includes(tab.value) && applicationId.value) params.set('id', applicationId.value)
    const url = link ? new URL(link, location.origin) : null
    const target = url ? url.pathname + url.search : endpoints[tab.value] + '?' + params
    const result = await request(target)
    if (version === pageVersion) {
      if (tab.value === 'applications') {
        for (const row of result.results) actions[row.id] ??= blankAction()
      }
      lastListUrl = target
      page.value = result
    }
  } catch (problem) {
    if (!background && version === pageVersion) error.value = problem.message
  } finally {
    if (background) refreshing = false
    else if (version === pageVersion) pending.value = false
  }
}

function navigate(target, id = null, search = '') {
  directoryTarget.value = null
  applicationId.value = id
  departureFeedback.value = null
  currentTime.value = Date.now()
  tab.value = target
  Object.assign(filters, { search, status: '', start: '', end: '' })
  notice.value = ''
  if (!endpoints[target]) {
    ++pageVersion
    pending.value = false
    error.value = ''
    return
  }
  load()
}

function openSample() {
  applicationId.value = null
  filters.status = ''
  filters.search = demo.value?.mode === 'mysql-test' ? 'MySQL 联调取消样例' : '待审批提醒验收'
  load()
}

async function showDetails(row) {
  error.value = ''
  try {
    details.value = await request(endpoints.vehicles + row.id + '/')
    if (tab.value === 'vehicles' && detailDialog.value && !detailDialog.value.open) detailDialog.value.showModal()
  } catch (problem) {
    error.value = problem.message
  }
}

const roleNotes = ['选车、申请、归还和模拟缴款','处理部门申请和取消请求','维护档案、续保和导出报表']
async function resetDemo() {
  if (!confirm('重置本浏览器所有演示标签页的数据并退出登录？此操作无法撤销。')) return
  await request('/reset/', {})
  location.reload()
}
function syncDemo(event) {
  if (event.key !== 'vehicle-management-system:pages:v1') return
  const db = JSON.parse(event.newValue || 'null')
  if (!db || (event.oldValue && JSON.parse(event.oldValue).epoch !== db.epoch)) return location.reload()
  if (user.value) request('/api/auth/me/').then(refreshVisible).catch(() => location.reload())
  else request('/api/demo/accounts/').then(result => { demo.value = result })
}
function exampleTrip() {
  const local = minutes => new Date(Date.now()+28800000+minutes*60000).toISOString().slice(0,16)
  Object.assign(draft,{plan_start:local(2),plan_end:local(62),people:6,purpose:'园区接送',destination:'园区东门'})
  clearChoices()
}
async function login(quickAccount = null) {
  authBusy.value = true
  authError.value = ''
  try {
    const result = await request('/api/auth/login/', pages && quickAccount ? { username: quickAccount.username, quick: true } : { ...auth })
    auth.password = ''
    user.value = result.user
    navigate('home')
  } catch (problem) {
    authError.value = problem.message
  } finally {
    authBusy.value = false
  }
}

async function logout() {
  authBusy.value = true
  logoutError.value = ''
  try {
    await request('/api/auth/logout/', {})
    ++pageVersion
    resetDraft()
    Object.keys(reviewNote).forEach(key => delete reviewNote[key])
    Object.keys(actions).forEach(key => delete actions[key])
    user.value = page.value = null
  } catch (problem) {
    logoutError.value = problem.message
  } finally {
    authBusy.value = false
  }
}

function clearChoices() {
  ++choiceVersion
  choices.value = []
  vehicle.value = ''
  searchMessage.value = ''
  looking.value = false
}
watch(() => [draft.plan_start, draft.plan_end, draft.people], clearChoices, { flush: 'sync' })

function resetDraft() {
  Object.assign(draft, { plan_start: '', plan_end: '', people: 5, purpose: '', destination: '' })
  clearChoices()
}
function criteria() {
  return { plan_start: draft.plan_start + ':00+08:00', plan_end: draft.plan_end + ':00+08:00', people: draft.people }
}

async function findVehicles() {
  clearChoices()
  if (!draft.plan_start || !draft.plan_end || !Number.isInteger(draft.people) || draft.people < 1) {
    searchMessage.value = '请填写计划出车时间、归还时间和有效的用车人数。'
    return
  }
  const version = choiceVersion
  looking.value = true
  try {
    const result = await request('/api/applications/recommendations/?' + new URLSearchParams(criteria()))
    if (version !== choiceVersion) return
    choices.value = result
    if (pages && result.length) vehicle.value = result[0].id
    searchMessage.value = result.length ? '找到 ' + result.length + ' 辆车，请从下方选择。' : '该时段没有符合条件的车辆。'
  } catch (problem) {
    if (version === choiceVersion) searchMessage.value = problem.message
  } finally {
    if (version === choiceVersion) looking.value = false
  }
}

async function submitApplication() {
  if (!vehicle.value || mutating.value) return
  mutating.value = true
  notice.value = ''
  try {
    await request('/api/applications/', { ...criteria(), vehicle: vehicle.value, purpose: draft.purpose, destination: draft.destination })
    resetDraft()
    filters.search = filters.status = ''
    applicationId.value = null
    notice.value = '用车申请已提交。'
    await load()
  } catch (problem) {
    notice.value = problem.message
  } finally {
    mutating.value = false
  }
}

function pendingCancellation(row) {
  return row.cancellations?.find(item => item.status === '待确认')
}

function canCancel(row) {
  return isDriver.value && !row.trip && !pendingCancellation(row)
    && ['待审批', '已通过'].includes(row.apply_status)
}

async function depart(row) {
  if (mutating.value) return
  currentTime.value = Date.now()
  if (departureRestriction(row)) return
  mutating.value = true
  departureFeedback.value = null
  ++pageVersion // Discard a list response that was started before the departure.
  try {
    const trip = await request(endpoints.applications + row.id + '/depart/', {})
    row.trip = trip
    departureFeedback.value = { id: row.id, message: '出车已登记，可以在此登记归还。' }
  } catch (problem) {
    departureFeedback.value = { id: row.id, message: problem.message, error: true }
  } finally {
    mutating.value = false
  }
}

async function recordAction(row, endpoint, data, success) {
  if (mutating.value) return
  mutating.value = true
  notice.value = ''
  try {
    await request(endpoints.applications + row.id + '/' + endpoint, data)
    actions[row.id] = blankAction()
    notice.value = success
    await load()
  } catch (problem) {
    notice.value = problem.message
  } finally {
    mutating.value = false
  }
}

function decideCancellation(row, decision) {
  const pending = pendingCancellation(row)
  if (!pending) return
  recordAction(row, 'cancel/' + pending.id + '/review/', {
    decision, comment: actions[row.id].comment,
  }, decision === 'confirm' ? '已确认取消。' : '已拒绝取消。')
}

function canReview(row) {
  return isApprover.value && row.apply_status === '待审批' && !pendingCancellation(row)
}
async function review(row, decision) {
  if (mutating.value || !canReview(row)) return
  mutating.value = true
  notice.value = ''
  try {
    await request('/api/applications/' + row.id + '/review/', { decision, comment: reviewNote[row.id] || '' })
    delete reviewNote[row.id]
    notice.value = decision === 'approve' ? '申请已通过。' : '申请已拒绝。'
    await load()
  } catch (problem) {
    notice.value = problem.message
  } finally {
    mutating.value = false
  }
}


const paymentDialog = ref(null)
const paymentRecord = ref(null)
const paymentError = ref('')
const paymentSucceeded = ref(false)

function openPayment(row) {
  paymentRecord.value = row
  paymentError.value = ''
  paymentSucceeded.value = false
  paymentDialog.value.showModal()
}

async function confirmPayment() {
  if (mutating.value || !paymentRecord.value || paymentSucceeded.value) return
  const id = paymentRecord.value.id
  mutating.value = true
  paymentError.value = ''
  try {
    const result = await request(endpoints.violations + id + '/simulate-payment/', {})
    const visibleRow = page.value?.results.find(row => row.id === id)
    if (visibleRow) Object.assign(visibleRow, result)
    paymentSucceeded.value = true
  } catch (problem) {
    paymentError.value = problem.message
  } finally {
    mutating.value = false
  }
}

onMounted(async () => {
  if (pages) window.addEventListener('storage', syncDemo)
  const [account, sandbox] = await Promise.allSettled([request('/api/auth/me/'), request('/api/demo/accounts/')])
  if (sandbox.status === 'fulfilled') demo.value = sandbox.value
  if (account.status === 'fulfilled') {
    user.value = account.value
    navigate('home')
  } else if (account.reason.status !== 403) {
    authError.value = pages ? '请允许浏览器在本站存储演示数据后刷新。' : account.reason.message
  }
  loadingSession.value = false
  timer = window.setInterval(refreshVisible, 3000)
  document.addEventListener('visibilitychange', refreshOnFocus)
})
</script>

<template>
  <header class="topbar">
    <div class="top-inner">
      <div class="brand">
        <span class="mark fleet-mark" aria-hidden="true">
          <svg viewBox="0 0 36 24" width="31" height="22" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
            <path d="M3 16v-3l4-1 6-5 9-.5 6 4.5 4 1.5 1 3.5-3 1.5h-2m-5 0H12m-5 0H4l-1-1.5"/>
            <path d="m9 12 5-3h7l4 3H9ZM2 9h5m-5 2h3"/>
            <circle cx="9.5" cy="17.5" r="2.5"/><circle cx="25.5" cy="17.5" r="2.5"/>
          </svg>
        </span>
        <img class="fleet-wordmark" :src="fleetWordmark" width="154" alt="车辆管理系统">
      </div>
      <AccountMenu v-if="user" :user="user" :busy="authBusy || mutating" @logout="logout" />
      <button v-else-if="pages" type="button" class="quiet" @click="resetDemo">重置演示</button>
      <div v-else-if="demo" class="environment"><span>本机验收</span><span class="demo-badge">{{ demo.mode === 'mysql-test' ? 'MySQL 测试库' : '模拟数据' }}</span></div>
    </div>
  </header>

  <main v-if="loadingSession" class="center"><p role="status">正在读取登录状态…</p></main>
  <main v-else-if="!user" class="login-page">
    <div class="login-card">
      <section class="login-feature" aria-label="车辆管理系统简介">
        <div class="login-feature-copy">
          <p class="login-kicker">公务车队管理</p>
          <h2>车辆管理系统</h2>
          <p>用车申请、部门审批与出车归还</p>
        </div>
    <svg class="login-art" viewBox="0 0 480 286" aria-hidden="true" fill="none">
    <defs>
    <linearGradient id="login-sky" x2="0" y2="1"><stop stop-color="#94cfff" stop-opacity=".34"/><stop offset="1" stop-color="#94cfff" stop-opacity=".06"/></linearGradient>
    <linearGradient id="login-body" x2="0" y2="1"><stop stop-color="#fff"/><stop offset=".66" stop-color="#e1f0ff"/><stop offset="1" stop-color="#95bdf1"/></linearGradient>
    </defs>
    <path d="M0 184V92H45V123H84V72H126V172H144V100H186V156H214V118H262V47H312V146H354V82H389V108H430V63H480V210H0Z" fill="url(#login-sky)"/>
    <g stroke="#acd4ff" stroke-width="4" stroke-dasharray="5 6" opacity=".4">
    <path d="M92 83h26M92 96h26M92 109h26M272 58h32M272 71h32M272 84h32M366 96h18M442 77h32M442 90h32M442 103h32M442 116h32"/>
    </g>
    <path d="M0 182h480v104H0Z" fill="#0b2c76" opacity=".36"/>
    <path d="M0 185h480M0 244h480" stroke="#a0c4fd" opacity=".3"/>
    <path d="M-12 229h510" stroke="#94c0ff" stroke-width="4" stroke-dasharray="46 33" opacity=".65"/>
    <path d="M2 130h49l91-89h59q9 0 9 9v25q0 9 9 9h47q9 0 19-10l63-55h46" stroke="#9ae3fe" stroke-dasharray="6 7" stroke-width="2"/>
    <circle cx="394" cy="19" r="13" fill="#9beaff" opacity=".21"/><circle cx="394" cy="19" r="5" fill="#96f5fd"/>
    <circle cx="143" cy="41" r="4" fill="#b3edff"/>
    <circle cx="220" cy="84" r="4" fill="#b3edff"/>
    <ellipse cx="238" cy="207" rx="177" ry="11" fill="#09265e" opacity=".6"/>
    <path d="M74 165l9-38-6-6h23q31-15 78-15h53q32 0 57 17l39 27 52 11q15 4 19 15l4 16-15 8H85l-12-12Z" fill="url(#login-body)"/>
    <path d="m116 128 25-9q13-4 35-4h58q26 1 44 14l31 22-191-9Z" fill="#17366c"/>
    <path d="M205 115h28q19 0 42 15l20 15-80-3Z" fill="#3e75b4"/>
    <path d="M185 112l7 35M136 117l10 27" stroke="#d8eaff" stroke-width="5"/>
    <path d="m151 149 38 1 5 39m102-35-8 35m-122-1h128" stroke="#89acdc" stroke-width="1.6"/>
    <path d="M76 152h17l16 7H75Z" fill="#f36358"/>
    <path d="m361 162 28 4 6 7-27-3Z" fill="#ffe698"/>
    <path d="M82 197h302" stroke="#0f2857" stroke-width="6"/>
    <g fill="#102953" stroke="#dbe9ff" stroke-width="2"><circle cx="133" cy="191" r="24"/><circle cx="336" cy="191" r="24"/></g>
    <g fill="#bdd4f2" stroke="#628cc6" stroke-width="4"><circle cx="133" cy="191" r="11"/><circle cx="336" cy="191" r="11"/></g>
    <path d="M212 156h11M164 154h10" stroke="#7096c9" stroke-width="3" stroke-linecap="round"/>
    </svg>
      </section>
      <section v-if="pages" class="login playground">
        <div class="login-heading">
          <h1>选择体验角色</h1>
          <p>无需注册，点击角色直接进入工作台。</p>
        </div>
        <button v-for="a in demo?.accounts" :key="a.id" type="button" class="role-choice"
          :disabled="authBusy || !a.enabled" @click="login(a)">
          <span class="role-symbol"><svg width="24" height="24" viewBox="0 0 24 24" stroke="currentColor" fill="none" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path :d="tiles[['vehicles','applications','dashboard'][a.id-1]][0]" /></svg></span>
          <span><strong>{{ a.role === '部门审批人员' ? '部门审批员' : a.role }}</strong>
            <small>{{ a.enabled ? roleNotes[a.id-1] : '已停用，请由管理员恢复' }}</small></span>
          <span aria-hidden="true">→</span>
        </button>
        <small>演示数据仅保存在当前浏览器。请勿填写真实个人信息或常用密码。</small>
        <details><summary>使用自建演示账号登录</summary>
          <form class="local-login" @submit.prevent="login()">
            <label>用户名<input v-model="auth.username" autocomplete="off" required></label>
            <label>演示密码<input v-model="auth.password" type="password" autocomplete="off" required></label>
            <button class="primary" :disabled="authBusy">登录</button>
          </form>
        </details>
        <p v-if="authError" class="error" role="alert">{{ authError }}</p>
      </section>
      <form v-else class="login" aria-labelledby="login-title" @submit.prevent="login()">
        <div class="login-heading">
          <h1 id="login-title">账号登录</h1>
          <p>使用车辆管理系统账号登录</p>
        </div>
        <label>用户名<input v-model="auth.username" autocomplete="username" placeholder="请输入用户名" required maxlength="50"></label>
        <label>密码<input v-model="auth.password" type="password" autocomplete="current-password" placeholder="请输入密码" required maxlength="256"></label>
        <p v-if="authError" class="error" role="alert">{{ authError }}</p>
        <button type="submit" class="primary" :disabled="authBusy">{{ authBusy ? '正在登录…' : '登录' }}</button>
        <div v-if="demo" class="demo">
          <p>{{ demo.mode === 'mysql-test' ? '填入联调账号' : '填入模拟账号' }}</p>
          <div class="buttons">
            <button v-for="account in demo.accounts" :key="account.username" type="button" class="quiet"
              @click="auth.username = account.username; auth.password = demo.password; authError = ''">{{ account.role }}</button>
          </div>
        </div>
      </form>
    </div>
  </main>

  <main v-else class="workspace">
    <aside v-if="pages" class="sandbox-tools">
      <span><b>在线演示</b>　仅本浏览器共享数据，请使用虚构信息</span>
      <div class="buttons">
        <a href="./" target="_blank" rel="noopener">新标签页体验</a>
        <button class="link-button" :disabled="mutating" @click="logout">切换角色</button>
        <button class="link-button" :disabled="mutating" @click="resetDemo">重置演示</button>
      </div>
    </aside>
    <p v-if="logoutError" class="error" role="alert">{{ logoutError }}</p>
    <template v-if="tab === 'home'">
      <div class="workspace-heading">
        <h1>工作台</h1>
      </div>
      <nav class="workspace-grid" aria-label="业务功能">
        <button v-for="[key, name] in tabs" :key="key" type="button" class="workspace-tile"
          :class="'tile-' + key" :disabled="mutating" @click="navigate(key)">
          <span class="tile-icon" aria-hidden="true">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65"
              stroke-linecap="round" stroke-linejoin="round"><path :d="tiles[key][0]" /></svg>
          </span>
          <strong>{{ name }}</strong>
          <span class="tile-description">{{ tiles[key][1] }}</span>
          <span class="tile-arrow" aria-hidden="true">→</span>
        </button>
      </nav>
    </template>
    <div v-else class="workspace-heading">
      <button type="button" class="quiet" :disabled="mutating" @click="navigate('home')">← 返回工作台</button>
      <h1>{{ tab === 'vehicles' ? '车辆列表' : names[tab] }}</h1>
    </div>

    <Dashboard :refresh-tick="refreshTick" @open-policy="id => openDirectory('insurance', id)" v-if="tab === 'dashboard' && user.role === '管理员'" />
    <Directory :refresh-tick="refreshTick" :target="directoryTarget" v-if="tab === 'directory' && user.role === '管理员'" />
    <section v-if="tab === 'reminders'" class="panel">
      <div class="profile-top">
        <p role="status">{{ pending ? '正在查询…' : reminders ? '共 ' + reminders.count + ' 项提醒' : '' }}</p>
        <button class="quiet" :disabled="pending" @click="load()">刷新提醒</button>
      </div>
      <p v-if="error" class="error" role="alert">{{ error }}</p>
      <div v-else-if="!pending && reminders" class="reminder-grid">
        <article v-for="group in reminders.groups" :key="group.kind" :class="'reminder-' + group.kind">
          <div class="record-heading"><h2>{{ reminderTypes[group.kind][0] }}</h2><span class="tag">{{ group.count }}</span></div>
          <p v-if="!group.count" class="muted">暂无记录</p>
          <ul v-else>
            <li v-for="item in group.items" :key="item.id">
              <button type="button" class="link-button" @click="openReminder(group.kind, item)">
                <strong v-if="reminderVehicle(group.kind, item)" class="reminder-model">{{ reminderVehicle(group.kind, item) }} · </strong>{{ reminderTypes[group.kind][1](item) }} <span aria-hidden="true">→</span>
              </button>
            </li>
          </ul>
          <small v-if="group.count > group.items.length">显示前 {{ group.items.length }} 项</small>
        </article>
      </div>
    </section>

    <form v-if="tab === 'applications' && isDriver" class="panel draft" @submit.prevent="submitApplication">
      <h2>新建申请</h2>
      <div v-if="pages" class="buttons"><button class="quiet" type="button" @click="exampleTrip">填入六人接送示例</button>
        <small>也可在下方已通过的申请中直接体验出车和归还。</small></div>
      <fieldset :disabled="mutating">
        <div class="fields">
          <label>计划出车（北京时间）<input v-model="draft.plan_start" type="datetime-local" required></label>
          <label>计划归还（北京时间）<input v-model="draft.plan_end" type="datetime-local" required></label>
          <label>用车人数（含驾驶员）<input v-model.number="draft.people" type="number" min="1" max="2147483647" required></label>
          <label>用车事由<input v-model="draft.purpose" maxlength="255" required></label>
          <label>目的地<input v-model="draft.destination" maxlength="255"></label>
          <button type="button" class="quiet" :disabled="looking" @click="findVehicles">查找车辆</button>
        </div>
        <p v-if="looking || searchMessage" role="status">{{ looking ? '正在查找…' : searchMessage }}</p>
        <ul v-if="choices.length" class="choices">
          <li v-for="(row, index) in choices" :key="row.id">
            <label class="choice"><input v-model="vehicle" type="radio" name="vehicle" :value="row.id">
              <span><strong>{{ vehicleName(row) }}</strong><small>{{ row.plate_no }} · {{ row.seat_count }} 座</small></span>
              <span v-if="index === 0" class="tag">优先推荐</span>
            </label>
          </li>
        </ul>
      </fieldset>
      <button class="primary" :disabled="!vehicle || mutating">提交申请</button>
    </form>

    <section v-if="endpoints[tab] && tab !== 'reminders'" class="panel listing">
      <div v-if="tab === 'applications'" class="profile-top">
        <h2>申请记录</h2>
        <button v-if="demo && !pages && (isDriver || isApprover)" class="quiet" :disabled="mutating" @click="openSample">查找取消验收样例</button>
      </div>
      <p v-if="applicationId">正在查看{{ tab === 'violations' ? '违章' : '申请' }} #{{ applicationId }}</p>
      <form class="filters" @submit.prevent="applicationId = null; load()">
        <label>关键词<input v-model="filters.search" maxlength="100" :placeholder="searchPlaceholder[tab]"></label>
        <template v-if="tab === 'trips'">
          <label>出车起始日期<input v-model="filters.start" type="date"></label>
          <label>出车结束日期<input v-model="filters.end" type="date"></label>
        </template>
        <label v-if="tab !== 'violations'">状态<select v-model="filters.status" aria-label="状态">
          <option value="">全部</option>
          <template v-if="tab === 'trips'">
            <option value="open">使用中</option><option value="returned">已归还</option>
          </template>
          <option v-else v-for="status in tab === 'vehicles' ? vehicleStates : applicationStates" :key="status">{{ status }}</option>
          <option v-if="tab === 'applications'" value="cancel_pending">取消待确认</option>
        </select></label>
        <button type="submit" class="primary">查询</button>
        <button type="button" class="quiet" @click="navigate(tab)">重置</button>
      </form>
      <p v-if="notice" role="status">{{ notice }}</p>
      <p v-if="error" class="error" role="alert">{{ error }}</p>
      <p v-else-if="pending" role="status">正在查询…</p>
      <p v-else-if="page && !page.count" class="muted">暂无符合条件的记录。</p>
      <div v-if="page?.count && tab === 'vehicles'" class="scroll">
        <table><thead><tr><th>编号</th><th>品牌</th><th>型号 / 类型</th><th>车牌号</th><th>座位</th><th>购置日期</th><th>累计里程（km）</th><th>车辆状态</th><th>操作</th></tr></thead>
          <tbody><tr v-for="row in page.results" :key="row.id">
            <td>{{ row.id }}</td><td><strong>{{ row.brand || '—' }}</strong></td>
            <td>{{ [row.model, row.vehicle_type].filter(Boolean).join(' / ') || '—' }}</td><td>{{ row.plate_no }}</td>
            <td>{{ row.seat_count ?? '—' }}</td><td>{{ row.purchase_date || '—' }}</td>
            <td>{{ Number(row.current_mileage).toLocaleString('zh-CN', { minimumFractionDigits: 1 }) }}</td>
            <td><span class="vehicle-state" :class="statusClass(row.status)">{{ row.status }}</span></td>
            <td><button class="link-button" :aria-label="'查看 ' + row.plate_no + ' 详情'" @click="showDetails(row)">详情</button></td>
          </tr></tbody>
        </table>
      </div>
      <div v-if="page?.count && tab === 'applications'" class="records">
        <article v-for="row in page.results" :key="row.id">
          <div class="record-heading"><strong>{{ row.vehicle_model_name || row.plate }}</strong><span v-if="row.vehicle_model_name" class="muted">{{ row.plate }}</span><span class="muted">#{{ row.id }}</span><span class="tag" :data-state="row.apply_status">{{ row.apply_status }}</span></div>
          <p>{{ row.applicant }} · {{ row.department_name }} · {{ row.purpose }}<template v-if="row.destination"> · {{ row.destination }}</template></p>
          <p class="muted">{{ formatDate(row.plan_start) }} 至 {{ formatDate(row.plan_end) }}（北京时间）</p>
          <p v-if="row.approval_comment">审批意见 · {{ row.approval_comment }}</p>
          <p v-for="item in row.cancellations" :key="item.id">
            取消{{ item.status }} · {{ item.reason }}<template v-if="item.comment"> · {{ item.comment }}</template>
          </p>
          <p v-if="row.trip">实际出车 · {{ formatDate(row.trip.actual_start) }} · {{ row.trip.start_mileage }} km</p>
          <p v-if="row.trip?.actual_end">
            实际归还 · {{ formatDate(row.trip.actual_end) }} · {{ row.trip.end_mileage }} km<template v-if="row.trip.use_remark"> · {{ row.trip.use_remark }}</template>
          </p>
          <form v-if="canCancel(row)" class="buttons review"
            @submit.prevent="recordAction(row, 'cancel/', { reason: actions[row.id].reason }, '取消申请已提交。')">
            <input v-model.trim="actions[row.id].reason" aria-label="取消原因" placeholder="取消原因" maxlength="500" required>
            <button class="quiet" :disabled="mutating">申请取消</button>
          </form>
          <div v-if="isApprover && pendingCancellation(row)" class="buttons review">
            <input v-model.trim="actions[row.id].comment" aria-label="取消处理意见" placeholder="取消处理意见（拒绝时必填）" maxlength="500">
            <button class="primary" :disabled="mutating" @click="decideCancellation(row, 'confirm')">确认取消</button>
            <button class="quiet" :disabled="mutating" @click="decideCancellation(row, 'reject')">拒绝取消</button>
          </div>
          <div v-if="isDriver && row.apply_status === '已通过' && !pendingCancellation(row) && !row.trip" class="buttons">
            <button type="button" class="primary" :disabled="pending || mutating || !!departureRestriction(row)" @click="depart(row)">登记出车</button>
            <span v-if="departureRestriction(row)" class="muted">{{ departureRestriction(row) }}</span>
          </div>
          <p v-if="departureFeedback?.id === row.id" :class="{ error: departureFeedback.error }"
            :role="departureFeedback.error ? 'alert' : 'status'">{{ departureFeedback.message }}</p>
          <form v-if="isDriver && row.trip && !row.trip.actual_end" class="buttons review"
            @submit.prevent="recordAction(row, 'return/', { end_mileage: actions[row.id].mileage, remark: actions[row.id].remark }, '归还已登记。')">
            <input v-model="actions[row.id].mileage" type="number" :min="row.trip.start_mileage" max="999999999.9" step="0.1"
              aria-label="归还里程" placeholder="归还里程（km）" required>
            <input v-model.trim="actions[row.id].remark" aria-label="用车备注" placeholder="用车备注（选填）" maxlength="500">
            <button class="primary" :disabled="mutating">确认归还</button>
          </form>
          <div v-if="canReview(row)" class="buttons review">
            <input v-model="reviewNote[row.id]" aria-label="审批意见" placeholder="审批意见（拒绝时必填）" maxlength="500">
            <button class="primary" :disabled="mutating" @click="review(row, 'approve')">通过</button>
            <button class="quiet" :disabled="mutating" @click="review(row, 'reject')">拒绝</button>
          </div>
        </article>
      </div>
      <div v-if="page?.count && tab === 'trips'" class="scroll">
        <table>
          <thead><tr><th>品牌车型</th><th>车牌</th><th>驾驶员</th><th>实际出车</th><th>实际归还</th><th>出车里程</th><th>归还里程</th><th>状态</th><th>申请</th><th>备注</th></tr></thead>
          <tbody><tr v-for="row in page.results" :key="row.id">
            <td><strong>{{ row.vehicle_model_name || "—" }}</strong></td><td>{{ row.plate_no }}</td><td>{{ row.driver_name }}</td>
            <td>{{ formatDate(row.actual_start) }}</td><td>{{ row.actual_end ? formatDate(row.actual_end) : '—' }}</td>
            <td>{{ row.start_mileage }} km</td><td>{{ row.end_mileage == null ? '—' : row.end_mileage + ' km' }}</td>
            <td>{{ row.actual_end ? '已归还' : '使用中' }}</td>
            <td><button v-if="row.application_id" class="link-button" :aria-label="'查看申请 ' + row.application_id"
              @click="navigate('applications', row.application_id)">#{{ row.application_id }}</button><span v-else>—</span></td>
            <td>{{ row.use_remark || '—' }}</td>
          </tr></tbody>
        </table>
      </div>
      <p v-if="tab === 'violations'" class="violation-guide">测试记录支持模拟扫码支付。模拟支付成功后，系统内的记录会显示为已办理。</p>
      <div v-if="page?.count && tab === 'violations'" class="scroll">
        <table>
          <thead><tr><th>品牌车型</th><th>车牌</th><th>违章时间</th><th>类型</th><th>地点</th><th>罚款金额</th><th>状态</th><th>处理日期</th><th>办理</th></tr></thead>
          <tbody><tr v-for="row in page.results" :key="row.id">
            <td><strong>{{ row.vehicle_model_name || "—" }}</strong></td><td>{{ row.vehicle_name }}</td><td>{{ formatDate(row.violation_time) }}</td>
            <td>{{ row.violation_type || '—' }}</td><td>{{ row.location || '—' }}</td>
            <td>{{ row.fine_amount }} 元</td>
            <td><span class="tag" :data-state="row.handle_status">{{ row.handle_status === '已处理' ? '已办理' : row.handle_status }}</span></td>
            <td>{{ row.handle_date || '—' }}</td>
            <td>
              <button v-if="row.handle_status !== '已处理' && row.violation_type?.startsWith('【测试】')"
                type="button" class="primary" :disabled="mutating" @click="openPayment(row)">模拟扫码支付</button>
              <span v-else-if="row.handle_status === '已处理'" class="muted">已办结</span>
              <span v-else class="muted">—</span>
            </td>
          </tr></tbody>
        </table>
      </div>
      <footer v-if="page?.count">
        <span>共 {{ page.count }} 条 · 第 {{ page.page }} / {{ page.total_pages }} 页</span>
        <div class="buttons"><button class="quiet" :disabled="!page.previous || mutating" @click="load(page.previous)">上一页</button>
          <button class="quiet" :disabled="!page.next || mutating" @click="load(page.next)">下一页</button></div>
      </footer>
    </section>
    <dialog ref="paymentDialog" class="account-dialog payment-dialog" aria-labelledby="payment-title"
      @cancel="mutating && $event.preventDefault()">
      <div class="account-dialog-heading">
        <h2 id="payment-title">模拟扫码支付</h2>
        <button type="button" class="quiet" :disabled="mutating" @click="paymentDialog.close()">关闭</button>
      </div>
      <template v-if="paymentRecord">
        <p>{{ [paymentRecord.vehicle_model_name, paymentRecord.vehicle_name].filter(Boolean).join(" · ") }} · 违章 #{{ paymentRecord.id }}</p>
        <p class="payment-amount">{{ paymentRecord.fine_amount }} 元</p>
        <p v-if="paymentSucceeded" role="status" class="account-success">模拟支付成功，已办理。</p>
        <template v-else>
          <img class="payment-code" :src="paymentCode" width="160" height="160" alt="模拟支付二维码，扫码仅显示演示文字">
          <p class="muted">演示二维码不收款。点击下方按钮模拟支付成功。</p>
          <p v-if="paymentError" role="alert" class="error">{{ paymentError }}</p>
          <button type="button" class="primary" :disabled="mutating" @click="confirmPayment">模拟支付成功</button>
        </template>
      </template>
    </dialog>
    <dialog ref="detailDialog" class="detail" aria-labelledby="vehicle-title">
      <div class="profile-top"><h2 id="vehicle-title">车辆详情</h2><button class="quiet" @click="detailDialog.close()">关闭</button></div>
      <dl v-if="details">
        <div><dt>车牌号</dt><dd>{{ details.plate_no }}</dd></div>
        <div><dt>品牌型号</dt><dd>{{ vehicleName(details) }}</dd></div>
        <div><dt>车辆类型</dt><dd>{{ details.vehicle_type || '—' }}</dd></div>
        <div><dt>座位数</dt><dd>{{ details.seat_count ?? '—' }}</dd></div>
        <div><dt>购置日期</dt><dd>{{ details.purchase_date || '—' }}</dd></div>
        <div><dt>累计里程</dt><dd>{{ details.current_mileage }} km</dd></div>
        <div><dt>状态</dt><dd>{{ details.status }}</dd></div>
      </dl>
    </dialog>
  </main>
</template>
