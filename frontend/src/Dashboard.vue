<script setup>
const emit = defineEmits(['open-policy'])
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { request, vehicleFetch } from './api'

const props = defineProps({ refreshTick: Number })
let revision = 0
let refreshing = false
const endpoint = '/api/manage/dashboard/'
const period = reactive({ start: '', end: '' })
const report = ref(null)
const loading = ref(false)
const error = ref('')
const showUnused = ref(false)
const unusedCount = computed(() => report.value?.vehicle_usage.vehicles.filter(row => row.count === 0).length ?? 0)
const fleetStates = { 空闲: 'idle', 使用中: 'active', 维修中: 'service', 停用: 'disabled' }
const downloading = ref('')
const downloadError = ref('')

async function downloadReport(format) {
  if (downloading.value || !report.value) return
  downloading.value = format
  downloadError.value = ''
  const selected = report.value.period
  try {
    const response = await vehicleFetch(endpoint + 'usage.' + format + '?' + new URLSearchParams(selected), {
      credentials: 'same-origin',
      cache: 'no-store',
    })
    if (response.status === 404 && format === 'xlsx') {
      throw new Error('当前后端尚未提供 Excel 导出，请打开新版验收地址。')
    }
    if (response.status === 403) throw new Error('请重新登录管理员账号后再下载。')
    const media = response.headers.get('Content-Type') || ''
    const expected = format === 'xlsx' ? 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' : 'text/csv'
    if (!response.ok || !media.startsWith(expected)) throw new Error('报表下载失败，请稍后重试。')
    const file = await response.blob()
    if (!file.size) throw new Error('服务器返回空文件，请重新查询后再下载。')
    const url = URL.createObjectURL(file)
    const link = document.createElement('a')
    link.href = url
    link.download = ['vehicle-usage', selected.start, selected.end].join('-') + '.' + format
    document.body.append(link)
    link.click()
    link.remove()
    setTimeout(() => URL.revokeObjectURL(url), 1000)
  } catch (problem) {
    downloadError.value = problem instanceof TypeError ? '无法连接报表服务，请刷新页面后重试。' : problem.message
  } finally {
    downloading.value = ''
  }
}

const totals = computed(() => {
  if (!report.value) return []
  const data = report.value
  return [
    ['车辆总数', data.fleet.total, 'fleet'],
    ['待审批申请', data.pending_applications, 'approval'],
    ['待确认取消', data.pending_cancellations, 'cancellation'],
    ['待处理违章', data.open_violations, 'violation'],
    ['临近到期保单', data.expiring_insurance.count, 'insurance'],
  ]
})

async function load(background = false) {
  if (loading.value || (background && refreshing)) return
  const version = ++revision
  if (background) refreshing = true
  else {
    loading.value = true
    error.value = ''
    downloadError.value = ''
  }
  try {
    const params = new URLSearchParams(Object.entries(background ? report.value.period : period).filter(([, value]) => value))
    const result = await request(endpoint + '?' + params)
    if (version !== revision) return
    report.value = result
    if (!background) {
      showUnused.value = false
      Object.assign(period, result.period)
    }
  } catch (problem) {
    if (!background) error.value = problem.message
  } finally {
    if (background) refreshing = false
    else loading.value = false
  }
}

function printReport() {
  if (report.value && !loading.value) window.print()
}

const percent = new Intl.NumberFormat('zh-CN', { maximumFractionDigits: 2 })
onMounted(() => load())
watch(() => props.refreshTick, () => { if (report.value) load(true) })
</script>

<template>
  <div class="dashboard-module">
    <section v-if="report" class="dashboard-overview" aria-label="当前概况">
      <p class="dashboard-date">当前概况 · {{ report.snapshot_date }}（北京时间）</p>
      <dl class="dashboard-metrics">
        <div v-for="[title, total, tone] in totals" :key="title" class="metric-card" :class="'metric-' + tone">
          <dt>{{ title }}</dt><dd>{{ total }}</dd>
        </div>
      </dl>

      <div class="dashboard-summary">
        <section class="panel">
          <h2>车辆状态</h2>
          <div class="fleet-states">
            <div v-for="(total, state) in report.fleet.by_status" :key="state" class="fleet-state" :class="fleetStates[state]">
              <span>{{ state }}</span><strong>{{ total }}</strong>
            </div>
          </div>
        </section>
        <section class="panel">
          <h2>30 天内到期的保单</h2>
          <ul v-if="report.expiring_insurance.count" class="policy-list">
            <li v-for="item in report.expiring_insurance.items" :key="item.policy_no">
              <div><button type="button" class="link-button" @click="emit('open-policy', item.id)">{{ [item.vehicle__brand, item.vehicle__model].filter(Boolean).join(" ") || item.vehicle__plate_no }}</button><small>{{ item.vehicle__plate_no }} · {{ item.policy_no }}</small></div>
              <time :datetime="item.end_date">{{ item.end_date }}</time>
            </li>
          </ul>
          <p v-else class="muted">暂无临近到期保单。</p>
          <small v-if="report.expiring_insurance.count > report.expiring_insurance.items.length">显示最早到期的 10 份保单</small>
        </section>
      </div>
    </section>

    <section class="panel usage-report">
      <h2>车辆使用报表</h2>
      <form class="filters dashboard-controls" @submit.prevent="load()">
        <label>开始日期<input v-model="period.start" type="date" required></label>
        <label>结束日期<input v-model="period.end" type="date" required></label>
        <button class="primary" :disabled="loading">{{ loading ? '正在查询…' : '查询' }}</button>
      </form>
      <p v-if="error" class="error dashboard-controls" role="alert">{{ error }}</p>
      <p v-else-if="loading" class="dashboard-controls" role="status">正在读取报表…</p>
      <div v-if="report && !loading" class="buttons dashboard-controls">
        <button type="button" class="quiet" :disabled="Boolean(downloading)" @click="downloadReport('xlsx')">
          {{ downloading === 'xlsx' ? '正在下载…' : '下载 Excel' }}
        </button>
        <button type="button" class="quiet" :disabled="Boolean(downloading)" @click="downloadReport('csv')">
          {{ downloading === 'csv' ? '正在下载…' : '下载 CSV' }}
        </button>
        <button type="button" class="quiet" @click="printReport">打印使用报表</button>
      </div>
      <p v-if="downloadError" class="error dashboard-controls" role="alert">{{ downloadError }}</p>
      <template v-if="report">
        <p>统计区间 {{ report.period.start }} 至 {{ report.period.end }}（北京时间）</p>
        <p v-if="report.vehicle_usage.total">
          共 {{ report.vehicle_usage.total }} 次出车。占比为单车次数除以同期全车队出车次数。
        </p>
        <p v-else>该时段暂无出车记录。</p>
        <div class="scroll">
          <table>
            <thead><tr><th>编号</th><th>车牌号</th><th>使用次数</th><th>占比</th></tr></thead>
            <tbody id="usage-rows">
              <tr v-for="vehicle in report.vehicle_usage.vehicles" :key="vehicle.vehicle_id"
                :class="{ 'unused-hidden': !showUnused && !vehicle.count }">
                <td>{{ vehicle.vehicle_id }}</td><td>{{ vehicle.plate_no }}</td>
                <td>{{ vehicle.count }}</td>
                <td><div class="usage-share">
                  <span>{{ percent.format(vehicle.share_percent) }}%</span>
                  <progress :value="vehicle.share_percent" max="100" :aria-label="vehicle.plate_no + ' 使用占比'"></progress>
                </div></td>
              </tr>
            </tbody>
          </table>
        </div>
        <button v-if="unusedCount" class="quiet dashboard-controls unused-toggle" type="button"
          :aria-expanded="showUnused" aria-controls="usage-rows" @click="showUnused = !showUnused">
          {{ showUnused ? '收起' : '展开' }} {{ unusedCount }} 辆未出车车辆
        </button>
      </template>
    </section>
  </div>
</template>

<style>
.dashboard-module, .dashboard-overview { display: grid; min-width: 0; gap: 16px; }
.dashboard-date { margin: 0; color: #536984; }
.dashboard-metrics {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 12px;
  margin: 0;
}
.metric-card {
  min-height: 126px;
  padding: 16px 18px;
  border: 1px solid var(--metric-line);
  border-top: 3px solid var(--metric-accent);
  border-radius: 12px;
  background: linear-gradient(136deg, var(--metric-tint), var(--metric-base));
  color: var(--metric-ink);
}
.metric-card dt { font-size: 14px; font-weight: 600; }
.metric-card dd { margin: 7px 0 0; font-size: clamp(34px, 4vw, 49px); line-height: 1; font-weight: 740; font-variant-numeric: tabular-nums; }
.metric-fleet { --metric-line:#cbdcf8; --metric-accent:#3977dd; --metric-tint:#e3eeff; --metric-base:#f5f9ff; --metric-ink:#174785; }
.metric-approval { --metric-line:#dcd2f5; --metric-accent:#8057cc; --metric-tint:#eee6ff; --metric-base:#faf7ff; --metric-ink:#583489; }
.metric-cancellation { --metric-line:#eddbbb; --metric-accent:#c4801f; --metric-tint:#fff0d1; --metric-base:#fffbf2; --metric-ink:#764708; }
.metric-violation { --metric-line:#f2cfd3; --metric-accent:#ca5366; --metric-tint:#ffe4e8; --metric-base:#fff7f8; --metric-ink:#8a3243; }
.metric-insurance { --metric-line:#c6e6dd; --metric-accent:#269775; --metric-tint:#def6ec; --metric-base:#f4fcf8; --metric-ink:#14624e; }
.dashboard-summary { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
.dashboard-summary .panel { padding: 18px; }
.fleet-states { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 8px; }
.fleet-state { display: grid; gap: 2px; padding: 8px 10px; background: #eef2f7; color: #455972; border-radius: 7px; font-size: 13px; }
.fleet-state strong { font-size: 22px; line-height: 1.25; font-variant-numeric: tabular-nums; }
.fleet-state.idle { background: #e4f5ec; color: #125d43; }
.fleet-state.active { background: #e7f0ff; color: #21538f; }
.fleet-state.service { background: #fff0d9; color: #814a0c; }
.policy-list { margin: 0; padding: 0; list-style: none; }
.policy-list li { display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; }
.policy-list li + li { border-top: 1px solid #e4ebf3; margin-top: 8px; padding-top: 8px; }
.policy-list time { white-space: nowrap; color: #785019; font-variant-numeric: tabular-nums; }
.dashboard-controls + .dashboard-controls, .unused-toggle { margin-top: 10px; }
.usage-share { display: flex; align-items: center; gap: 10px; }
.usage-share span { min-width: 54px; }
.usage-share progress { width: clamp(70px, 14vw, 145px); accent-color: #3168c7; }
.unused-hidden { display: none; }
@media (max-width: 900px) {
  .dashboard-metrics { grid-template-columns: repeat(3, minmax(0, 1fr)); }
}
@media (max-width: 620px) {
  .dashboard-metrics { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .metric-card { min-height: 107px; padding: 13px; }
  .dashboard-summary { grid-template-columns: 1fr; }
}
@media print {
  @page { margin: 15mm; }
  body:has(.usage-report) { background: #fff; color: #000; }
  body:has(.usage-report) .topbar,
  body:has(.usage-report) .workspace > :not(.dashboard-module),
  .dashboard-overview, .dashboard-controls { display: none !important; }
  body:has(.usage-report) .workspace, .usage-report { padding: 0; border: 0; }
  .usage-report .scroll { overflow: visible; }
  .usage-report td, .usage-report th { padding: 5px; border-color: #aaa; }
  .usage-report thead { display: table-header-group; }
  .usage-report tr { break-inside: avoid; }
  .usage-report tr.unused-hidden { display: table-row; }
  .usage-share progress { display: none; }
}
</style>
