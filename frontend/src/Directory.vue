<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { request } from './api'

const endpoint = '/api/manage/'
const roles = ['管理员', '部门审批人员', '驾驶员']
const vehicleStates = ['空闲', '维修中', '停用']
const money = { type: 'number', min: 0, max: 99999999.99, step: 0.01, required: true }
const mileage = { type: 'number', min: 0, max: 999999999.9, step: 0.1 }
const eventTime = new Intl.DateTimeFormat('zh-CN', {
  timeZone: 'Asia/Shanghai', dateStyle: 'short', timeStyle: 'medium', hour12: false,
})
const definitions = {
  vehicles: { title: '车辆', fields: [
    { key: 'brand', label: '品牌', max: 50 },
    { key: 'model', label: '型号', max: 50 },
    { key: 'plate_no', label: '车牌号', max: 20, required: true },
    { key: 'vehicle_type', label: '车辆类型', max: 30 },
    { key: 'purchase_date', label: '购置日期', type: 'date' },
    { key: 'seat_count', label: '座位数', type: 'number', min: 1, max: 2147483647 },
    { key: 'current_mileage', label: '当前里程（km）', type: 'number', min: 0, max: 999999999.9, step: 0.1 },
    { key: 'status', label: '状态', options: vehicleStates, required: true },
  ] },
  departments: { title: '部门', fields: [
    { key: 'name', label: '部门名称', max: 100, required: true },
    { key: 'manager', label: '负责人', max: 50 },
    { key: 'phone', label: '部门电话', max: 20 },
    { key: 'approver', label: '审批人员', related: 'accounts' },
  ] },
  drivers: { title: '驾驶员', fields: [
    { key: 'name', label: '姓名', max: 50, required: true },
    { key: 'department', label: '所属部门', related: 'departments', required: true },
    { key: 'license_no', label: '驾驶证号', max: 30, required: true },
    { key: 'license_type', label: '准驾车型', max: 20 },
    { key: 'phone', label: '联系电话', max: 20 },
    { key: 'gender', label: '性别', max: 10 },
  ] },
  maintenance: { title: '维修保养', fields: [
    { key: 'vehicle', label: '车辆', related: 'vehicles', required: true },
    { key: 'maintenance_type', label: '维修类型', max: 30, required: true },
    { key: 'maintenance_date', label: '维修日期', type: 'date', required: true },
    { key: 'vendor', label: '服务商', max: 100 },
    { key: 'cost', label: '费用（元）', ...money },
    { key: 'mileage_at_service', label: '维修里程（km）', ...mileage },
    { key: 'next_service_mileage', label: '下次保养里程（km）', ...mileage },
    { key: 'description', label: '维修说明', max: 500 },
  ] },
  insurance: { title: '车辆保险', fields: [
    { key: 'vehicle', label: '车辆', related: 'vehicles', required: true },
    { key: 'company', label: '保险公司', max: 100, required: true },
    { key: 'insurance_type', label: '保险类型', max: 50 },
    { key: 'policy_no', label: '保单号', max: 50, required: true },
    { key: 'start_date', label: '开始日期', type: 'date', required: true },
    { key: 'end_date', label: '结束日期', type: 'date', required: true },
    { key: 'premium', label: '保费（元）', ...money },
    { key: 'coverage', label: '保单状态', readonly: true },
  ] },
  violations: { title: '违章记录', fields: [
    { key: 'vehicle', label: '车辆', related: 'vehicles', required: true },
    { key: 'driver', label: '驾驶员', related: 'drivers' },
    { key: 'violation_type', label: '违章类型', max: 100 },
    { key: 'violation_time', label: '违章时间（北京时间）', type: 'datetime-local', step: 1, required: true },
    { key: 'location', label: '地点', max: 255 },
    { key: 'fine_amount', label: '罚款（元）', ...money },
    { key: 'handle_status', label: '处理状态', options: ['未处理', '处理中', '已处理'], required: true },
    { key: 'handle_date', label: '处理日期', type: 'date' },
  ] },
  accounts: { title: '账号', fields: [
    { key: 'username', label: '用户名', max: 50, required: true },
    { key: 'role', label: '角色', options: roles, required: true },
    { key: 'driver', label: '驾驶员档案', related: 'drivers' },
    { key: 'password', label: '密码', type: 'password', max: 256, minLength: 8 },
    { key: 'enabled', label: '登录状态', readonly: true },
  ] },
}

const props = defineProps({ target: Object, refreshTick: Number })
const recordId = ref(null)
const expandedInsurance = reactive(new Set())
const section = ref('vehicles')
const search = ref('')
const page = ref(null)
const loading = ref(false)
const status = ref('')
const dialog = ref(null)
const mode = ref('create')
const selected = ref(null)
const form = reactive({})
const options = ref({})
const dialogError = ref('')
const preparing = ref(false)
const saving = ref(false)
const group = computed(() => definitions[section.value])
const visibleFields = computed(() => group.value.fields.filter(field => field.key !== 'password'))
const dialogTitle = computed(() => ({ create: '新增', edit: '编辑', remove: '删除', access: selected.value?.enabled ? '停用' : '恢复' })[mode.value] + group.value.title)
let version = 0
let refreshing = false
let lastUrl = null
let editorVersion = 0

async function load(url, background = false) {
  const token = ++version
  const params = new URLSearchParams({ search: search.value })
  if (section.value === 'vehicles') params.set('ordering', '-id')
  if (background) refreshing = true
  else {
    loading.value = true
    page.value = null
    status.value = ''
    lastUrl = null
  }
  try {
    const target = url ? new URL(url, location.origin) : null
    if (!url && recordId.value && section.value !== 'insurance') {
      const row = await request(endpoint + section.value + '/' + recordId.value + '/')
      if (token === version) page.value = { count: 1, results: [row], page: 1, total_pages: 1 }
      return
    }
    if (section.value === 'insurance' && recordId.value) params.set('policy', recordId.value)
    const resource = section.value === 'insurance' ? 'insurance/by-vehicle' : section.value
    const path = target ? target.pathname + target.search : endpoint + resource + '/?' + params
    const data = await request(path)
    if (token === version) {
      page.value = data
      lastUrl = path
      if (section.value === 'insurance' && recordId.value && data.results[0]) {
        expandedInsurance.add(data.results[0].id)
      }
    }
  } catch (error) {
    if (!background && token === version) status.value = error.message
  } finally {
    if (background) refreshing = false
    else if (token === version) loading.value = false
  }
}

function selectSection(key) {
  recordId.value = null
  section.value = key
  search.value = ''
  load()
}

async function relatedOptions(kind) {
  const rows = []
  let path = endpoint + kind + '/?page_size=100'
  while (path) {
    const data = await request(path)
    for (const row of data.results) {
      if (kind === 'accounts' && row.role !== '部门审批人员') continue
      rows.push({ id: row.id, label: (row.plate_no ? [row.brand, row.model, row.plate_no].filter(Boolean).join(' ') : row.name || row.username) + '（' + row.id + '）' })
    }
    path = data.next ? new URL(data.next, location.origin).pathname + new URL(data.next, location.origin).search : null
  }
  return rows
}

async function edit(row, action, vehicleId = null) {
  const token = ++editorVersion
  mode.value = action
  selected.value = row
  dialogError.value = ''
  options.value = {}
  Object.keys(form).forEach(key => delete form[key])
  for (const field of group.value.fields) {
    const value = row?.[field.key]
    form[field.key] = field.type === 'datetime-local' && value
      ? new Date(Date.parse(value) + 8 * 3600 * 1000).toISOString().slice(0, 19)
      : value ?? ''
  }
  if (!row && vehicleId) form.vehicle = vehicleId
  if (!row && section.value === 'maintenance') form.cost = '0.00'
  if (!row && section.value === 'violations') {
    form.fine_amount = '0.00'
    form.handle_status = '未处理'
  }
  if (!row && section.value === 'vehicles') {
    form.status = '空闲'
    form.current_mileage = '0.0'
  }
  preparing.value = action === 'edit' || action === 'create'
  dialog.value.showModal()
  try {
    if (preparing.value) {
      const linked = group.value.fields.filter(field => field.related)
      const lists = await Promise.all(linked.map(async field => [field.key, await relatedOptions(field.related)]))
      if (token === editorVersion) options.value = Object.fromEntries(lists)
    }
  } catch (error) {
    if (token === editorVersion) dialogError.value = error.message
  } finally {
    if (token === editorVersion) preparing.value = false
  }
}

function fieldLocked(field) {
  return Boolean(selected.value && section.value === 'vehicles'
    && (field.key === 'current_mileage' || (field.key === 'status' && selected.value.status === '使用中')))
}

function display(row, field) {
  if (field.key === 'enabled') return row.enabled ? '已启用' : '已停用'
  const value = row[field.key + '_name'] ?? row[field.key]
  return field.type === 'datetime-local' && value ? eventTime.format(new Date(value)) : value ?? '—'
}

async function save() {
  if (preparing.value || saving.value) return
  const values = {}
  for (const field of group.value.fields) {
    if (field.readonly || fieldLocked(field) || (field.type === 'password' && !form[field.key] && selected.value)) continue
    if (section.value === 'accounts' && field.key === 'driver' && form.role !== '驾驶员') {
      values.driver = null
      continue
    }
    const value = form[field.key]
    if (field.type === 'datetime-local' && value) {
      values[field.key] = value + (value.length === 16 ? ':00' : '') + '+08:00'
    } else {
      values[field.key] = value === '' ? null : value
    }
  }
  const path = endpoint + section.value + '/' + (selected.value ? selected.value.id + '/' : '')
  const remove = mode.value === 'remove'
  saving.value = true
  dialogError.value = ''
  try {
    const changeAccess = mode.value === 'access'
    if (changeAccess) {
      await request(path + 'access/', { enabled: !selected.value.enabled }, 'PATCH')
    } else {
      await request(path, remove ? undefined : values, remove ? 'DELETE' : selected.value ? 'PATCH' : 'POST')
      if (section.value === 'insurance' && remove) recordId.value = null
    }
    dialog.value.close()
    if (!changeAccess) search.value = ''
    await load()
    if (!status.value) status.value = changeAccess ? (selected.value.enabled ? '账号已停用。' : '账号已恢复。') : remove ? '已删除。' : '已保存。'
  } catch (error) {
    dialogError.value = error.message
  } finally {
    saving.value = false
  }
}

function openTarget() {
  if (props.target) {
    section.value = props.target.section
    recordId.value = props.target.id
    search.value = ''
  }
  load()
}
watch(() => props.target, openTarget)
onMounted(openTarget)
watch(() => props.refreshTick, () => {
  if (!refreshing && !loading.value && !dialog.value?.open && !saving.value && page.value) load(lastUrl, true)
})
</script>

<template>
  <section class="panel">
    <nav class="buttons directory-tabs" aria-label="基础资料类别">
      <button v-for="(item, key) in definitions" :key="key" class="quiet"
        :aria-pressed="section === key" @click="selectSection(key)">{{ item.title }}</button>
    </nav>
    <form class="filters" @submit.prevent="recordId = null; load()">
      <label>搜索资料<input v-model="search" maxlength="100" placeholder="输入关键词"></label>
      <button class="quiet">查询</button>
      <button type="button" class="primary" @click="edit(null, 'create')">新增{{ group.title }}</button>
    </form>
    <p v-if="status" role="status">{{ status }}</p>
    <p v-else-if="loading" role="status">正在读取…</p>
    <p v-else-if="!page?.count">暂无符合条件的资料。</p>
    <div v-if="page?.count && section === 'insurance'" class="insurance-vehicles">
      <article v-for="vehicle in page.results" :key="vehicle.id" class="insurance-vehicle">
        <button type="button" class="insurance-toggle" :aria-expanded="expandedInsurance.has(vehicle.id)"
          @click="expandedInsurance.has(vehicle.id) ? expandedInsurance.delete(vehicle.id) : expandedInsurance.add(vehicle.id)">
          <strong>{{ [vehicle.brand, vehicle.model].filter(Boolean).join(' ') || vehicle.plate_no }}</strong>
          <span v-if="vehicle.brand || vehicle.model">{{ vehicle.plate_no }}</span>
          <span class="tag" :data-state="vehicle.coverage_status">{{ vehicle.coverage_status }}</span>
          <span class="muted">{{ vehicle.covered_until ? '连续保障至 ' + vehicle.covered_until : vehicle.next_start ? '下一份保单 ' + vehicle.next_start + ' 开始' : '' }}</span>
          <span class="insurance-expand">{{ expandedInsurance.has(vehicle.id) ? '收起' : '查看' }}保单（{{ vehicle.policies.length }}）</span>
        </button>
        <div v-if="expandedInsurance.has(vehicle.id)" class="insurance-detail">
          <button type="button" class="primary" @click="edit(null, 'create', vehicle.id)">为此车辆新增保单</button>
          <p v-if="!vehicle.policies.length" class="muted">暂无保单</p>
          <div v-else class="scroll">
            <table>
              <thead><tr><template v-for="field in visibleFields" :key="field.key">
          <template v-if="field.key === 'vehicle'"><th>品牌车型</th><th>车牌号</th></template>
          <th v-else>{{ field.label }}</th>
        </template><th>操作</th></tr></thead>
              <tbody><tr v-for="policy in vehicle.policies" :key="policy.id">
                <template v-for="field in visibleFields" :key="field.key">
                  <template v-if="field.key === 'vehicle'"><td><strong>{{ policy.vehicle_model_name || '—' }}</strong></td><td>{{ policy.vehicle_name }}</td></template>
                  <td v-else>{{ display(policy, field) }}</td>
                </template>
                <td><div class="buttons">
                  <button type="button" class="quiet" @click="edit(policy, 'edit')">编辑</button>
                  <button type="button" class="quiet" @click="edit(policy, 'remove')">删除</button>
                </div></td>
              </tr></tbody>
            </table>
          </div>
        </div>
      </article>
    </div>
    <div v-else-if="page?.count" class="scroll">
      <table>
        <thead><tr><th>编号</th><template v-for="field in visibleFields" :key="field.key">
          <template v-if="field.key === 'vehicle'"><th>品牌车型</th><th>车牌号</th></template>
          <th v-else>{{ field.label }}</th>
        </template><th>操作</th></tr></thead>
        <tbody><tr v-for="row in page.results" :key="row.id">
          <td>{{ row.id }}</td><template v-for="field in visibleFields" :key="field.key">
          <template v-if="field.key === 'vehicle'"><td><strong>{{ row.vehicle_model_name || '—' }}</strong></td><td>{{ row.vehicle_name }}</td></template>
          <td v-else>
            <span v-if="['status', 'handle_status', 'enabled'].includes(field.key)" class="tag" :data-state="field.key === 'enabled' ? (row.enabled ? '启用' : '停用') : row[field.key]">{{ display(row, field) }}</span>
            <template v-else>{{ display(row, field) }}</template>
          </td></template>
          <td><div class="buttons">
            <button class="quiet" @click="edit(row, 'edit')">编辑</button>
            <button v-if="section === 'accounts'" class="quiet" @click="edit(row, 'access')">{{ row.enabled ? '停用' : '恢复' }}</button>
            <button class="quiet" @click="edit(row, 'remove')">删除</button>
          </div></td>
        </tr></tbody>
      </table>
    </div>
    <footer v-if="page?.count">
      <span>共 {{ page.count }} {{ section === 'insurance' ? '辆' : '条' }} · 第 {{ page.page }} / {{ page.total_pages }} 页</span>
      <div class="buttons">
        <button class="quiet" :disabled="!page.previous" @click="load(page.previous)">上一页</button>
        <button class="quiet" :disabled="!page.next" @click="load(page.next)">下一页</button>
      </div>
    </footer>
  </section>
  <dialog ref="dialog" class="detail" aria-labelledby="directory-title"
    @cancel="saving && $event.preventDefault()" @close="editorVersion++">
    <form @submit.prevent="save">
      <h2 id="directory-title">{{ dialogTitle }}</h2>
      <p v-if="mode === 'remove'">确认删除「{{ selected?.name || selected?.username || selected?.plate_no || selected?.policy_no || selected?.maintenance_type || selected?.violation_type || '#' + selected?.id }}」？</p>
      <p v-else-if="mode === 'access'">
        确认{{ selected.enabled ? '停用' : '恢复' }}「{{ selected.username }}」的登录权限？
        <span v-if="selected.enabled">停用后现有会话会失效，人员档案和业务记录仍然保留。</span>
      </p>
      <p v-else-if="preparing" role="status">正在读取可选资料…</p>
      <fieldset v-else :disabled="saving">
        <template v-for="field in group.fields" :key="field.key">
          <label v-if="!field.readonly && (section !== 'accounts' || field.key !== 'driver' || form.role === '驾驶员')">
            {{ field.type === 'password' && selected ? '新密码（留空保留原密码）' : field.label }}
            <select v-if="field.options || field.related" v-model="form[field.key]" :aria-label="field.type === 'password' && selected ? '新密码（留空保留原密码）' : field.label"
              :required="field.required || (section === 'accounts' && field.key === 'driver')" :disabled="fieldLocked(field)">
              <option value="">请选择</option>
              <template v-if="field.related">
                <option v-for="item in options[field.key]" :key="item.id" :value="item.id">{{ item.label }}</option>
              </template>
              <template v-else>
                <option v-if="field.key === 'status' && selected?.status === '使用中'">使用中</option>
                <option v-for="item in field.options" :key="item">{{ item }}</option>
              </template>
            </select>
            <input v-else v-model="form[field.key]" :aria-label="field.type === 'password' && selected ? '新密码（留空保留原密码）' : field.label" :type="field.type || 'text'" :maxlength="field.max"
              :min="field.min" :max="field.type === 'number' ? field.max : undefined" :step="field.step"
              :minlength="field.minLength" :autocomplete="field.type === 'password' ? 'new-password' : undefined"
              :required="field.required || (field.type === 'password' && !selected)" :disabled="fieldLocked(field)">
          </label>
        </template>
      </fieldset>
      <p v-if="dialogError" class="error" role="alert">{{ dialogError }}</p>
      <footer>
        <button type="button" class="quiet" :disabled="saving" @click="dialog.close()">取消</button>
        <button class="primary" :disabled="preparing || saving">{{ mode === 'remove' ? '确认删除' : mode === 'access' ? (selected.enabled ? '确认停用' : '确认恢复') : '保存' }}</button>
      </footer>
    </form>
  </dialog>
</template>
