<script setup>
const isOnlineDemo = import.meta.env.MODE === 'pages'
import { computed, reactive, ref } from 'vue'
import { request } from './api'

const props = defineProps({ user: { type: Object, required: true }, busy: Boolean })
const emit = defineEmits(['logout'])
const menu = ref(null)
const trigger = ref(null)
const dialog = ref(null)
const mode = ref('profile')
const info = ref(null)
const loading = ref(false)
const saving = ref(false)
const error = ref('')
const notice = ref('')
const password = reactive({ current_password: '', new_password: '', confirmation: '' })
const initial = computed(() => Array.from(props.user.username)[0]?.toUpperCase() || '用')
const editing = ref(false)
const draft = reactive({ name: '', gender: '', phone: '', email: '' })
const labels = { name: '姓名', gender: '性别', phone: '联系电话', email: '邮箱' }
const limits = { name: 50, gender: 10, phone: 20, email: 254 }

function editProfile() {
  for (const key of Object.keys(draft)) draft[key] = info.value[key] || ''
  editing.value = true
  error.value = ''
  notice.value = ''
}

async function saveProfile() {
  saving.value = true
  error.value = ''
  try {
    const changes = Object.fromEntries(Object.entries(draft).filter(([key, value]) => value.trim() !== (info.value[key] || '')))
    if (Object.keys(changes).length) info.value = await request('/api/auth/profile/', changes, 'PATCH')
    editing.value = false
    notice.value = '个人信息已保存。'
  } catch (problem) {
    error.value = problem.message
  } finally {
    saving.value = false
  }
}

const fields = computed(() => [
  ['姓名', info.value?.name],
  ['性别', info.value?.gender],
  ['联系电话', info.value?.phone],
  ['邮箱', info.value?.email],
  [props.user.role === '部门审批人员' ? '负责部门' : '所属部门', info.value?.departments.join('、')],
  ...(props.user.role === '驾驶员' ? [['准驾车型', info.value?.license_type]] : []),
])

function closeMenu(event) {
  if (event?.relatedTarget && menu.value?.contains(event.relatedTarget)) return
  if (menu.value) menu.value.open = false
}

function resetPassword() {
  Object.assign(password, { current_password: '', new_password: '', confirmation: '' })
}

async function openDialog(target) {
  closeMenu()
  editing.value = false
  mode.value = target
  error.value = ''
  notice.value = ''
  resetPassword()
  if (target === 'profile') {
    info.value = null
    loading.value = true
  }
  dialog.value.showModal()
  if (target !== 'profile') return

  try {
    info.value = await request('/api/auth/profile/')
  } catch (problem) {
    error.value = problem.message
  } finally {
    loading.value = false
  }
}

async function changePassword() {
  if (saving.value) return
  error.value = ''
  notice.value = ''
  if (password.new_password !== password.confirmation) {
    error.value = '两次输入的新密码不一致。'
    return
  }
  saving.value = true
  try {
    await request('/api/auth/change-password/', {
      current_password: password.current_password,
      new_password: password.new_password,
    })
    resetPassword()
    notice.value = '密码已修改，其他设备需要重新登录。'
  } catch (problem) {
    error.value = problem.message
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <details ref="menu" class="account-menu" @focusout="closeMenu"
    @keydown.esc.prevent="closeMenu(); trigger.focus()">
    <summary ref="trigger" class="account-trigger" aria-label="账号管理">
      <span class="account-avatar" aria-hidden="true">{{ initial }}</span>
      <span class="account-identity"><strong>{{ user.username }}</strong><small>{{ user.role }}</small></span>
      <span class="account-chevron" aria-hidden="true">⌄</span>
    </summary>
    <div class="account-dropdown">
      <button type="button" @click="openDialog('profile')">个人信息</button>
      <button type="button" @click="openDialog('password')">修改密码</button>
      <button type="button" class="account-logout" :disabled="busy" @click="closeMenu(); emit('logout')">退出登录</button>
    </div>
  </details>

  <dialog ref="dialog" class="account-dialog" aria-labelledby="account-title"
    @cancel="saving && $event.preventDefault()" @close="resetPassword(); trigger?.focus()">
    <div class="account-dialog-heading">
      <h2 id="account-title">{{ mode === 'profile' ? '个人信息' : '修改密码' }}</h2>
      <button type="button" class="quiet" :disabled="saving" @click="dialog.close()">关闭</button>
    </div>
    <p v-if="error" role="alert" class="error">{{ error }}</p>
    <template v-if="mode === 'profile'">
      <form v-if="editing" class="account-password" @submit.prevent="saveProfile">
        <label v-for="(label, key) in labels" :key="key">{{ label }}
          <input v-model.trim="draft[key]" :type="key === 'email' ? 'email' : key === 'phone' ? 'tel' : 'text'"
            :maxlength="limits[key]" :required="key === 'name' && !!info.name">
        </label>
        <div class="buttons"><button type="submit" class="primary" :disabled="saving">保存资料</button>
          <button type="button" class="quiet" :disabled="saving" @click="editing = false; error = ''">取消</button></div>
      </form>
      <dl v-else class="account-fields">
        <div><dt>用户名</dt><dd>{{ user.username }}</dd></div>
        <div><dt>角色</dt><dd>{{ user.role }}</dd></div>
        <template v-if="info">
          <div v-for="[label, value] in fields" :key="label">
            <dt>{{ label }}</dt><dd>{{ value || '未登记' }}</dd>
          </div>
        </template>
      </dl>
      <button v-if="info && !editing" type="button" class="primary edit-profile" @click="editProfile">编辑资料</button>
      <p v-if="notice" class="account-success" role="status">{{ notice }}</p>
      <p v-if="loading" role="status" class="muted">正在读取个人信息…</p>
    </template>
    <p v-else-if="notice" role="status" class="account-success">{{ notice }}</p>
    <form v-else class="account-password" @submit.prevent="changePassword">
        <small v-if="isOnlineDemo">仅用于本地模拟。预置账号初始密码为 FleetDemo!，改密后仍可快捷体验。请勿输入真实密码。</small>
      <label>当前密码<input v-model="password.current_password" type="password" autocomplete="current-password" maxlength="256" required></label>
      <label>新密码<input v-model="password.new_password" type="password" autocomplete="new-password" maxlength="256" required></label>
      <label>确认新密码<input v-model="password.confirmation" type="password" autocomplete="new-password" maxlength="256" required></label>
      <button type="submit" class="primary" :disabled="saving">{{ saving ? '正在保存…' : '保存新密码' }}</button>
    </form>
  </dialog>
</template>
