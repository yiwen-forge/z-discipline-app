const ADMIN_SESSION_KEY = "z-admin-session-v1";
const PAGE_SIZE = 20;

const ui = {
  page: 1,
  totalPages: 1,
  query: "",
  status: "",
  currentUser: null,
  toastTimer: null
};

function byId(id) {
  return document.getElementById(id);
}

function readSession() {
  try {
    return JSON.parse(sessionStorage.getItem(ADMIN_SESSION_KEY)) || null;
  } catch (error) {
    return null;
  }
}

function saveSession(session) {
  sessionStorage.setItem(ADMIN_SESSION_KEY, JSON.stringify(session));
}

function clearSession() {
  sessionStorage.removeItem(ADMIN_SESSION_KEY);
}

function sessionToken() {
  const session = readSession();
  return session && session.token ? session.token : null;
}

async function apiRequest(path, options = {}) {
  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {})
  };
  const token = sessionToken();
  if (token) headers.Authorization = `Bearer ${token}`;

  const response = await fetch(path, {
    ...options,
    cache: "no-store",
    headers
  });
  let payload = {};
  try {
    payload = await response.json();
  } catch (error) {
    payload = {};
  }
  if (!response.ok) {
    const error = new Error(payload.message || `请求失败 (${response.status})`);
    error.status = response.status;
    error.code = payload.code || null;
    if (
      response.status === 401 &&
      path !== "/api/admin/login"
    ) {
      clearSession();
      showLogin("管理员登录状态已失效，请重新登录");
    }
    throw error;
  }
  return payload;
}

function formatDate(value) {
  if (!value) return "-";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return String(value);
  return new Intl.DateTimeFormat("zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false
  }).format(date);
}

function formatBytes(value) {
  const bytes = Number(value || 0);
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function showToast(message, isError = false) {
  const toast = byId("toast");
  clearTimeout(ui.toastTimer);
  toast.textContent = message;
  toast.classList.toggle("error", Boolean(isError));
  toast.classList.add("show");
  ui.toastTimer = setTimeout(() => toast.classList.remove("show"), 2600);
}

function setButtonBusy(button, busy, busyText) {
  if (!button) return;
  if (busy) {
    button.dataset.originalText = button.textContent;
    button.textContent = busyText;
    button.disabled = true;
  } else {
    button.textContent = button.dataset.originalText || button.textContent;
    button.disabled = false;
  }
}

function showLogin(message = "") {
  byId("admin-view").hidden = true;
  byId("login-view").hidden = false;
  byId("login-error").textContent = message;
  byId("user-modal").hidden = true;
  document.body.style.overflow = "";
}

function showAdmin() {
  const session = readSession();
  byId("login-view").hidden = true;
  byId("admin-view").hidden = false;
  byId("admin-account-label").textContent = session ? session.username : "管理员";
  byId("password-notice").hidden = !(session && session.mustChangePassword);
}

function switchView(viewName) {
  document.querySelectorAll(".view-tab").forEach((tab) => {
    tab.classList.toggle("active", tab.dataset.view === viewName);
  });
  document.querySelectorAll(".view").forEach((view) => {
    view.hidden = view.id !== `view-${viewName}`;
    view.classList.toggle("active", view.id === `view-${viewName}`);
  });
  if (viewName === "audit") loadAudit();
  if (viewName === "security") loadProfile();
}

function createCell(text, className = "") {
  const cell = document.createElement("td");
  if (className) cell.className = className;
  cell.textContent = text;
  return cell;
}

function statusBadge(status) {
  const badge = document.createElement("span");
  badge.className = `status-badge ${status}`;
  badge.textContent = status === "active" ? "正常" : "已停用";
  return badge;
}

async function loadProfile() {
  const payload = await apiRequest("/api/admin/me");
  const admin = payload.admin;
  const session = readSession() || {};
  saveSession({
    ...session,
    username: admin.username,
    mustChangePassword: admin.mustChangePassword
  });
  byId("admin-account-label").textContent = admin.username;
  byId("security-username").textContent = admin.username;
  byId("security-created").textContent = formatDate(admin.createdAt);
  byId("security-last-login").textContent = formatDate(admin.lastLoginAt);
  byId("password-notice").hidden = !admin.mustChangePassword;
}

async function loadOverview() {
  const payload = await apiRequest("/api/admin/overview");
  const overview = payload.overview;
  byId("metric-total").textContent = overview.totalUsers;
  byId("metric-active").textContent = overview.activeUsers;
  byId("metric-disabled").textContent = overview.disabledUsers;
  byId("metric-new").textContent = overview.newUsers7d;
  byId("metric-sessions").textContent = overview.activeSessions;
  byId("metric-storage").textContent = formatBytes(overview.totalStateBytes);
}

function trafficBarLevel(value, maxValue) {
  if (!value || value <= 0 || !maxValue || maxValue <= 0) return 0;
  return Math.max(1, Math.min(20, Math.round((value / maxValue) * 20)));
}

function renderTraffic(payload) {
  const metrics = payload.metrics;
  byId("traffic-today-views").textContent = Number(
    metrics.todayPageViews
  ).toLocaleString("zh-CN");
  byId("traffic-today-visitors").textContent = Number(
    metrics.todayUniqueVisitors
  ).toLocaleString("zh-CN");
  byId("traffic-week-views").textContent = Number(
    metrics.weekPageViews
  ).toLocaleString("zh-CN");
  byId("traffic-week-visitors").textContent = Number(
    metrics.weekUniqueVisitors
  ).toLocaleString("zh-CN");

  byId("traffic-badge").textContent = "实时统计";
  byId("traffic-notice").textContent = payload.notice || "";

  const chart = byId("traffic-chart");
  chart.replaceChildren();
  const series = payload.series || [];
  const maxValue = Math.max(
    1,
    ...series.flatMap((point) => [point.pageViews, point.uniqueVisitors])
  );

  for (const point of series) {
    const day = document.createElement("div");
    day.className = "traffic-day";

    const bars = document.createElement("div");
    bars.className = "traffic-bars";

    const viewsBar = document.createElement("span");
    viewsBar.className =
      `traffic-bar views level-${trafficBarLevel(point.pageViews, maxValue)}`;
    viewsBar.title = `${point.date} 页面浏览 ${point.pageViews}`;

    const visitorsBar = document.createElement("span");
    visitorsBar.className =
      `traffic-bar visitors level-${trafficBarLevel(point.uniqueVisitors, maxValue)}`;
    visitorsBar.title = `${point.date} 独立访客 ${point.uniqueVisitors}`;

    const label = document.createElement("span");
    label.className = "traffic-label";
    label.textContent = point.label;

    bars.append(viewsBar, visitorsBar);
    day.append(bars, label);
    chart.appendChild(day);
  }
}

async function loadTraffic() {
  const payload = await apiRequest("/api/admin/traffic?days=14");
  renderTraffic(payload);
}

function renderUsers(items) {
  const tbody = byId("users-body");
  tbody.replaceChildren();
  byId("users-empty").hidden = items.length > 0;

  for (const user of items) {
    const row = document.createElement("tr");
    const accountCell = document.createElement("td");
    const account = document.createElement("strong");
    account.textContent = user.username;
    accountCell.appendChild(account);

    const statusCell = document.createElement("td");
    statusCell.appendChild(statusBadge(user.status));

    const stateCell = createCell(
      user.stateUpdatedAt
        ? `${formatBytes(user.stateBytes)} · ${formatDate(user.stateUpdatedAt)}`
        : "未同步"
    );
    const actionsCell = document.createElement("td");
    const actions = document.createElement("div");
    actions.className = "row-actions";

    const detailButton = document.createElement("button");
    detailButton.type = "button";
    detailButton.className = "button ghost";
    detailButton.textContent = "详情";
    detailButton.addEventListener("click", () => openUserModal(user.id));

    const toggleButton = document.createElement("button");
    toggleButton.type = "button";
    toggleButton.className = "button ghost";
    toggleButton.textContent = user.status === "active" ? "停用" : "启用";
    toggleButton.addEventListener("click", async () => {
      const nextStatus = user.status === "active" ? "disabled" : "active";
      setButtonBusy(toggleButton, true, "处理中...");
      try {
        await apiRequest(`/api/admin/users/${encodeURIComponent(user.id)}/status`, {
          method: "POST",
          body: JSON.stringify({ status: nextStatus })
        });
        showToast(nextStatus === "disabled" ? "账号已停用" : "账号已恢复");
        await refreshAll();
      } catch (error) {
        showToast(error.message, true);
      } finally {
        setButtonBusy(toggleButton, false);
      }
    });

    actions.append(detailButton, toggleButton);
    actionsCell.appendChild(actions);
    row.append(
      accountCell,
      statusCell,
      createCell(formatDate(user.createdAt)),
      createCell(formatDate(user.lastLoginAt)),
      stateCell,
      createCell(String(user.activeSessions)),
      actionsCell
    );
    tbody.appendChild(row);
  }
}

async function loadUsers() {
  const params = new URLSearchParams({
    page: String(ui.page),
    pageSize: String(PAGE_SIZE)
  });
  if (ui.query) params.set("query", ui.query);
  if (ui.status) params.set("status", ui.status);

  const payload = await apiRequest(`/api/admin/users?${params.toString()}`);
  ui.totalPages = payload.totalPages;
  renderUsers(payload.items);
  byId("pagination-label").textContent =
    `第 ${payload.page} / ${payload.totalPages} 页，共 ${payload.total} 个账号`;
  byId("page-prev").disabled = payload.page <= 1;
  byId("page-next").disabled = payload.page >= payload.totalPages;
}

function addDetailItem(label, value) {
  const wrapper = document.createElement("div");
  const term = document.createElement("dt");
  const description = document.createElement("dd");
  term.textContent = label;
  description.textContent = value || "-";
  wrapper.append(term, description);
  byId("user-detail-grid").appendChild(wrapper);
}

function renderUserDetail(user, stateData) {
  const grid = byId("user-detail-grid");
  grid.replaceChildren();
  addDetailItem("账号", user.username);
  addDetailItem("状态", user.status === "active" ? "正常" : "已停用");
  addDetailItem("用户 ID", user.id);
  addDetailItem("注册时间", formatDate(user.createdAt));
  addDetailItem("最近登录", formatDate(user.lastLoginAt));
  addDetailItem("最近活跃", formatDate(user.lastSeenAt));
  addDetailItem("最近 IP", user.lastIp);
  addDetailItem("云数据更新时间", formatDate(user.stateUpdatedAt));
  addDetailItem("云数据大小", formatBytes(user.stateBytes));
  addDetailItem("有效会话", String(user.sessions.length));

  const active = user.status === "active";
  byId("toggle-status-button").textContent = active ? "停用账号" : "恢复账号";
  byId("toggle-status-hint").textContent = active
    ? "停用后，该用户所有设备会立即退出登录，且无法重新登录。"
    : "恢复后，用户可以使用原密码重新登录。";

  const preview = byId("state-preview");
  preview.textContent = stateData
    ? JSON.stringify(stateData, null, 2)
    : "暂无同步数据";
  byId("reset-password-input").value = "";
  byId("delete-confirm-input").value = "";
}

async function openUserModal(userId) {
  try {
    const payload = await apiRequest(
      `/api/admin/users/${encodeURIComponent(userId)}`
    );
    ui.currentUser = payload.user;
    byId("user-modal-title").textContent = payload.user.username;
    renderUserDetail(payload.user, payload.state);
    byId("user-modal").hidden = false;
    document.body.style.overflow = "hidden";
    byId("close-user-modal").focus();
  } catch (error) {
    showToast(error.message, true);
  }
}

async function refreshCurrentUser() {
  if (!ui.currentUser) return;
  const payload = await apiRequest(
    `/api/admin/users/${encodeURIComponent(ui.currentUser.id)}`
  );
  ui.currentUser = payload.user;
  renderUserDetail(payload.user, payload.state);
}

function closeUserModal() {
  byId("user-modal").hidden = true;
  document.body.style.overflow = "";
  ui.currentUser = null;
}

async function toggleCurrentUserStatus() {
  if (!ui.currentUser) return;
  const button = byId("toggle-status-button");
  const nextStatus = ui.currentUser.status === "active" ? "disabled" : "active";
  let updated = false;
  setButtonBusy(button, true, "处理中...");
  try {
    await apiRequest(
      `/api/admin/users/${encodeURIComponent(ui.currentUser.id)}/status`,
      {
        method: "POST",
        body: JSON.stringify({ status: nextStatus })
      }
    );
    await refreshCurrentUser();
    updated = true;
    await refreshAll();
    showToast(nextStatus === "disabled" ? "账号已停用" : "账号已恢复");
  } catch (error) {
    showToast(error.message, true);
  } finally {
    if (updated) {
      button.disabled = false;
    } else {
      setButtonBusy(button, false);
    }
  }
}

async function resetCurrentUserPassword(event) {
  event.preventDefault();
  if (!ui.currentUser) return;
  const input = byId("reset-password-input");
  const password = input.value;
  if (password.length < 6 || password.length > 80) {
    showToast("新密码长度需为 6-80 位", true);
    return;
  }
  const button = byId("reset-password-button");
  setButtonBusy(button, true, "重置中...");
  try {
    const payload = await apiRequest(
      `/api/admin/users/${encodeURIComponent(ui.currentUser.id)}/reset-password`,
      {
        method: "POST",
        body: JSON.stringify({ password })
      }
    );
    input.value = "";
    await refreshCurrentUser();
    showToast(payload.message || "密码已重置");
  } catch (error) {
    showToast(error.message, true);
  } finally {
    setButtonBusy(button, false);
  }
}

async function deleteCurrentUser() {
  if (!ui.currentUser) return;
  const confirmUsername = byId("delete-confirm-input").value.trim();
  if (!confirmUsername) {
    showToast("请输入完整账号名确认删除", true);
    return;
  }
  const button = byId("delete-user-button");
  setButtonBusy(button, true, "删除中...");
  try {
    await apiRequest(
      `/api/admin/users/${encodeURIComponent(ui.currentUser.id)}/delete`,
      {
        method: "POST",
        body: JSON.stringify({ confirmUsername })
      }
    );
    closeUserModal();
    await refreshAll();
    showToast("用户已删除");
  } catch (error) {
    showToast(error.message, true);
  } finally {
    setButtonBusy(button, false);
  }
}

const ACTION_LABELS = {
  "admin.login": "管理员登录",
  "admin.user.status": "变更用户状态",
  "admin.user.reset_password": "重置用户密码",
  "admin.user.delete": "删除用户",
  "admin.password.change": "修改管理员密码",
  "user.register": "用户注册"
};

const DETAIL_LABELS = {
  username: "账号",
  from: "原状态",
  to: "新状态"
};

function formatDetail(detail) {
  const entries = Object.entries(detail || {});
  if (!entries.length) return "-";
  return entries
    .map(([key, value]) => `${DETAIL_LABELS[key] || key}: ${String(value)}`)
    .join(" / ");
}

function renderAudit(items) {
  const tbody = byId("audit-body");
  tbody.replaceChildren();
  byId("audit-empty").hidden = items.length > 0;

  for (const item of items) {
    const row = document.createElement("tr");
    const target = item.detail && item.detail.username
      ? item.detail.username
      : item.targetId || "-";
    row.append(
      createCell(formatDate(item.createdAt)),
      createCell(item.actorName || "-"),
      createCell(ACTION_LABELS[item.action] || item.action),
      createCell(target),
      createCell(formatDetail(item.detail)),
      createCell(item.ip || "-")
    );
    tbody.appendChild(row);
  }
}

async function loadAudit() {
  try {
    const payload = await apiRequest("/api/admin/audit?limit=100");
    renderAudit(payload.items);
  } catch (error) {
    if (error.status !== 401) showToast(error.message, true);
  }
}

async function refreshAll() {
  try {
    await Promise.all([loadOverview(), loadTraffic(), loadUsers()]);
  } catch (error) {
    if (error.status !== 401) showToast(error.message, true);
  }
}

async function handleLogin(event) {
  event.preventDefault();
  const button = byId("login-submit");
  const errorBox = byId("login-error");
  const name = byId("admin-name").value.trim();
  const password = byId("admin-password").value;
  errorBox.textContent = "";
  if (!name || !password) {
    errorBox.textContent = "请输入管理员账号和密码";
    return;
  }

  setButtonBusy(button, true, "登录中...");
  try {
    const payload = await apiRequest("/api/admin/login", {
      method: "POST",
      body: JSON.stringify({ name, password })
    });
    saveSession({
      username: payload.username,
      token: payload.token,
      expiresAt: payload.expiresAt,
      mustChangePassword: payload.mustChangePassword
    });
    byId("admin-password").value = "";
    showAdmin();
    await loadProfile();
    await refreshAll();
  } catch (error) {
    errorBox.textContent = error.message;
  } finally {
    setButtonBusy(button, false);
  }
}

async function handlePasswordChange(event) {
  event.preventDefault();
  const currentPassword = byId("current-password").value;
  const newPassword = byId("new-password").value;
  const confirmPassword = byId("confirm-password").value;
  const errorBox = byId("password-error");
  errorBox.textContent = "";

  if (newPassword.length < 10) {
    errorBox.textContent = "新密码至少需要 10 位";
    return;
  }
  if (newPassword !== confirmPassword) {
    errorBox.textContent = "两次输入的新密码不一致";
    return;
  }
  if (newPassword === currentPassword) {
    errorBox.textContent = "新密码不能与当前密码相同";
    return;
  }

  const button = byId("password-submit");
  setButtonBusy(button, true, "更新中...");
  try {
    const payload = await apiRequest("/api/admin/change-password", {
      method: "POST",
      body: JSON.stringify({ currentPassword, newPassword })
    });
    byId("current-password").value = "";
    byId("new-password").value = "";
    byId("confirm-password").value = "";
    const session = readSession() || {};
    saveSession({ ...session, mustChangePassword: false });
    byId("password-notice").hidden = true;
    showToast(payload.message || "管理员密码已更新");
  } catch (error) {
    errorBox.textContent = error.message;
  } finally {
    setButtonBusy(button, false);
  }
}

async function handleLogout() {
  const button = byId("logout-button");
  setButtonBusy(button, true, "退出中...");
  try {
    await apiRequest("/api/admin/logout", { method: "POST" });
  } catch (error) {
    // Local session is cleared even when the network is unavailable.
  } finally {
    clearSession();
    setButtonBusy(button, false);
    showLogin("");
  }
}

function bindEvents() {
  byId("login-form").addEventListener("submit", handleLogin);
  byId("logout-button").addEventListener("click", handleLogout);
  byId("password-form").addEventListener("submit", handlePasswordChange);

  document.querySelectorAll(".view-tab").forEach((tab) => {
    tab.addEventListener("click", () => switchView(tab.dataset.view));
  });
  byId("go-security-button").addEventListener("click", () => {
    switchView("security");
  });

  byId("refresh-users-button").addEventListener("click", refreshAll);
  byId("refresh-audit-button").addEventListener("click", loadAudit);
  byId("search-button").addEventListener("click", () => {
    ui.query = byId("user-search").value.trim();
    ui.status = byId("user-status-filter").value;
    ui.page = 1;
    loadUsers().catch((error) => {
      if (error.status !== 401) showToast(error.message, true);
    });
  });
  byId("reset-filter-button").addEventListener("click", () => {
    byId("user-search").value = "";
    byId("user-status-filter").value = "";
    ui.query = "";
    ui.status = "";
    ui.page = 1;
    loadUsers().catch((error) => {
      if (error.status !== 401) showToast(error.message, true);
    });
  });
  byId("user-search").addEventListener("keydown", (event) => {
    if (event.key === "Enter") byId("search-button").click();
  });

  byId("page-prev").addEventListener("click", async () => {
    if (ui.page <= 1) return;
    ui.page -= 1;
    const button = byId("page-prev");
    const originalText = button.textContent;
    button.disabled = true;
    button.textContent = "加载中...";
    try {
      await loadUsers();
    } finally {
      button.textContent = originalText;
    }
  });
  byId("page-next").addEventListener("click", async () => {
    if (ui.page >= ui.totalPages) return;
    ui.page += 1;
    const button = byId("page-next");
    const originalText = button.textContent;
    button.disabled = true;
    button.textContent = "加载中...";
    try {
      await loadUsers();
    } finally {
      button.textContent = originalText;
    }
  });

  byId("close-user-modal").addEventListener("click", closeUserModal);
  byId("user-modal").addEventListener("click", (event) => {
    if (event.target === byId("user-modal")) closeUserModal();
  });
  byId("toggle-status-button").addEventListener("click", toggleCurrentUserStatus);
  byId("reset-password-form").addEventListener(
    "submit",
    resetCurrentUserPassword
  );
  byId("delete-user-button").addEventListener("click", deleteCurrentUser);
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !byId("user-modal").hidden) {
      closeUserModal();
    }
  });
}

async function bootstrap() {
  bindEvents();
  if (!readSession() || !sessionToken()) {
    showLogin("");
    return;
  }
  showAdmin();
  try {
    await loadProfile();
    await refreshAll();
  } catch (error) {
    if (error.status !== 401) {
      showToast(error.message, true);
    }
  }
}

document.addEventListener("DOMContentLoaded", bootstrap);
