const AUTH_SESSION_KEY = "z-auth-session-v1";
const AUTH_USER_STATE_PREFIX = "z-user-state-v1:";
const AUTH_SESSION_DAYS = 30;
const API_BASE = window.Z_API_BASE || "";

let authMode = "login";
let deferredInstallPrompt = null;
let stateSyncTimer = null;

function appStorageKey() {
  return window.Z_STORAGE_KEY || "z-app-v1";
}

function userStateKey(name) {
  return `${AUTH_USER_STATE_PREFIX}${name}`;
}

function readSession() {
  try {
    return JSON.parse(localStorage.getItem(AUTH_SESSION_KEY)) || null;
  } catch (error) {
    return null;
  }
}

function saveSession(session) {
  localStorage.setItem(AUTH_SESSION_KEY, JSON.stringify(session));
}

function clearSession() {
  localStorage.removeItem(AUTH_SESSION_KEY);
}

function activeUserName() {
  const session = readSession();
  if (!session || !session.username || !session.expiresAt) {
    if (session) clearSession();
    return null;
  }
  const expiresAt = new Date(session.expiresAt).getTime();
  if (!Number.isFinite(expiresAt) || expiresAt <= Date.now()) {
    clearSession();
    return null;
  }
  return session.username;
}

function sessionToken() {
  const session = readSession();
  return session && session.token ? session.token : null;
}

function currentStateKey() {
  const username = activeUserName();
  return username ? userStateKey(username) : appStorageKey();
}

function authHeaders() {
  return { Authorization: `Bearer ${sessionToken()}` };
}

async function apiRequest(path, options = {}) {
  const token = sessionToken();
  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {})
  };
  if (token && !headers.Authorization) {
    headers.Authorization = `Bearer ${token}`;
  }
  const response = await fetch(`${API_BASE}${path}`, {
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
      token &&
      !path.startsWith("/api/auth/")
    ) {
      sessionExpired();
    }
    throw error;
  }
  return payload;
}

function sessionExpired() {
  clearSession();
  if (typeof loadState === "function") state = loadState();
  if (typeof renderAll === "function") renderAll();
  if (typeof renderPk === "function") renderPk();
  renderLoginStatus();
}

function normalizeAccountName(name) {
  return String(name || "").trim().toLowerCase();
}

function validateAuthInputs(name, password, confirmPassword) {
  if (!name) return "请填写手机号、邮箱或昵称";
  if (name.length < 2 || name.length > 30) return "账号长度需为 2-30 个字符";
  if (password.length < 6) return "密码至少需要 6 位";
  if (password.length > 80) return "密码不能超过 80 位";
  if (authMode === "register" && password !== confirmPassword) {
    return "两次输入的密码不一致";
  }
  return null;
}

function scheduleStateSync() {
  clearTimeout(stateSyncTimer);
  stateSyncTimer = setTimeout(syncStateToServer, 700);
}

async function syncStateToServer() {
  const token = sessionToken();
  if (!token || typeof state === "undefined") return;
  try {
    await apiRequest("/api/state", {
      method: "POST",
      headers: authHeaders(),
      body: JSON.stringify({ state })
    });
  } catch (error) {
    // Offline or server restart: keep the local cache and retry on the next save.
    if (error.status === 401) return;
  }
}

async function registerAccount(name, password) {
  const payload = await apiRequest("/api/auth/register", {
    method: "POST",
    body: JSON.stringify({ name, password })
  });
  const hadSession = Boolean(activeUserName());
  saveSession({
    username: payload.username,
    token: payload.token,
    createdAt: new Date().toISOString(),
    expiresAt:
      payload.expiresAt ||
      new Date(Date.now() + AUTH_SESSION_DAYS * 86400000).toISOString()
  });
  let source =
    typeof defaultState === "function"
      ? hadSession
        ? defaultState()
        : loadState()
      : {};
  if (!source || typeof source !== "object" || Array.isArray(source)) {
    source = defaultState();
  }
  source.account = { name: payload.username, loggedIn: true };
  localStorage.setItem(userStateKey(payload.username), JSON.stringify(source));
  return payload;
}

async function loginAccount(name, password) {
  const payload = await apiRequest("/api/auth/login", {
    method: "POST",
    body: JSON.stringify({ name, password })
  });
  saveSession({
    username: payload.username,
    token: payload.token,
    createdAt: new Date().toISOString(),
    expiresAt:
      payload.expiresAt ||
      new Date(Date.now() + AUTH_SESSION_DAYS * 86400000).toISOString()
  });

  let serverState = null;
  try {
    const statePayload = await apiRequest("/api/state", {
      headers: authHeaders()
    });
    serverState = statePayload.state;
  } catch (error) {
    serverState = null;
  }

  const localRaw = localStorage.getItem(userStateKey(payload.username));
  if (
    serverState &&
    typeof serverState === "object" &&
    !Array.isArray(serverState) &&
    Object.keys(serverState).length
  ) {
    const merged =
      typeof ensureState === "function" &&
      typeof deepMerge === "function" &&
      typeof defaultState === "function"
        ? ensureState(deepMerge(defaultState(), serverState))
        : serverState;
    merged.account = { name: payload.username, loggedIn: true };
    localStorage.setItem(userStateKey(payload.username), JSON.stringify(merged));
  } else if (!localRaw && typeof defaultState === "function") {
    const fresh = defaultState();
    fresh.account = { name: payload.username, loggedIn: true };
    localStorage.setItem(userStateKey(payload.username), JSON.stringify(fresh));
  }
  return payload;
}

async function logoutAccount() {
  if (typeof saveState === "function") {
    saveState();
    await syncStateToServer();
  }
  clearTimeout(stateSyncTimer);
  const token = sessionToken();
  if (token) {
    try {
      await apiRequest("/api/auth/logout", {
        method: "POST",
        headers: authHeaders()
      });
    } catch (error) {
      // Local logout should still work even if the server is temporarily unavailable.
    }
  }
  clearSession();
  if (typeof loadState === "function") state = loadState();
  if (typeof renderAll === "function") renderAll();
  if (typeof renderPk === "function") renderPk();
  renderLoginStatus();
  showToast("已退出登录");
}

function setAuthBusy(busy) {
  const submit = document.getElementById("auth-submit");
  const logout = document.getElementById("auth-logout");
  if (submit) {
    submit.disabled = busy;
    if (!busy) submit.textContent = authMode === "login" ? "登录" : "注册";
    else submit.textContent = "处理中...";
  }
  if (logout) logout.disabled = busy;
}

function renderLoginStatus() {
  const status = document.getElementById("login-status");
  const fields = document.getElementById("auth-fields");
  const logout = document.getElementById("auth-logout");
  const headerAccount = document.getElementById("header-account-button");
  const username = activeUserName();
  if (status) {
    status.textContent = username ? `已登录：${username}` : "未登录";
  }
  if (fields) fields.hidden = Boolean(username);
  if (logout) logout.hidden = !username;
  if (headerAccount) {
    headerAccount.setAttribute(
      "aria-label",
      username ? `账号：${username}` : "登录或注册"
    );
  }
}

function setAuthMode(mode) {
  authMode = mode;
  const loginTab = document.getElementById("login-tab");
  const registerTab = document.getElementById("register-tab");
  const submit = document.getElementById("auth-submit");
  const confirmInput = document.getElementById("auth-confirm");
  const note = document.getElementById("auth-note");
  const passwordInput = document.getElementById("auth-password");
  if (loginTab) loginTab.classList.toggle("active", mode === "login");
  if (registerTab) registerTab.classList.toggle("active", mode === "register");
  if (submit) submit.textContent = mode === "login" ? "登录" : "注册";
  if (confirmInput) confirmInput.hidden = mode !== "register";
  if (passwordInput) {
    passwordInput.autocomplete =
      mode === "login" ? "current-password" : "new-password";
  }
  if (note) {
    note.textContent =
      mode === "register"
        ? "注册后会把这台浏览器里的匿名数据绑定到新账号"
        : "登录后，Z 会从账号服务恢复你的成长数据";
  }
}

async function submitAuth() {
  const nameInput = document.getElementById("auth-name");
  const passwordInput = document.getElementById("auth-password");
  const confirmInput = document.getElementById("auth-confirm");
  const name = normalizeAccountName(nameInput.value);
  const password = passwordInput.value;
  const confirmPassword = confirmInput ? confirmInput.value : "";
  const validationError = validateAuthInputs(name, password, confirmPassword);
  if (validationError) {
    showToast(validationError);
    return;
  }
  setAuthBusy(true);
  try {
    if (typeof saveState === "function") saveState();
    const result =
      authMode === "register"
        ? await registerAccount(name, password)
        : await loginAccount(name, password);
    if (typeof loadState === "function") state = loadState();
    if (typeof renderAll === "function") renderAll();
    if (typeof renderPk === "function") renderPk();
    renderLoginStatus();
    nameInput.value = "";
    passwordInput.value = "";
    if (confirmInput) confirmInput.value = "";
    showToast(
      authMode === "register"
        ? `注册成功，欢迎加入 Z`
        : `欢迎回来，${result.username}`
    );
  } catch (error) {
    showToast(error.message || "账号服务连接失败，请确认已用 server.py 启动");
  } finally {
    setAuthBusy(false);
  }
}

function openInstallGuide() {
  if (deferredInstallPrompt) {
    deferredInstallPrompt.prompt();
    deferredInstallPrompt.userChoice
      .then(() => {
        deferredInstallPrompt = null;
      })
      .catch(() => {
        deferredInstallPrompt = null;
      });
    return;
  }

  const isIOS = /iPad|iPhone|iPod/.test(navigator.userAgent);
  const isAndroid = /Android/.test(navigator.userAgent);
  const steps = isIOS
    ? [
        ["1. 打开 Safari", "用 Safari 打开本页面，不要用其他浏览器。"],
        ["2. 点击分享按钮", "点击底部工具栏的分享按钮。"],
        ["3. 添加到主屏幕", "选择「添加到主屏幕」，即可像 App 一样打开。"]
      ]
    : isAndroid
      ? [
          ["1. 打开 Chrome", "用 Android Chrome 打开本页面。"],
          ["2. 点击菜单", "点击右上角菜单里的「安装应用」或「添加到主屏幕」。"],
          ["3. 从桌面打开", "安装完成后，Z 会出现在桌面并全屏运行。"]
        ]
      : [
          ["1. 电脑测试", "在本机打开 http://127.0.0.1:8000 测试账号服务。"],
          ["2. 手机访问", "同一 Wi-Fi 下打开电脑的局域网地址。"],
          ["3. 原生打包", "按 README 中的 Capacitor 步骤生成 Android/iOS 工程。"]
        ];
  if (typeof openModal !== "function") {
    showToast("请用 Android Chrome 或 iOS Safari 打开本页面");
    return;
  }
  openModal(
    "安装到手机 / 打包 App",
    `
      <div class="install-guide">
        ${steps
          .map(
            (step) => `
              <div class="install-step">
                <strong>${step[0]}</strong>
                <p>${step[1]}</p>
              </div>
            `
          )
          .join("")}
        <div class="modal-actions">
          <button class="btn gray" data-action="close-modal">关闭</button>
        </div>
      </div>
    `
  );
}

function initAuthUI() {
  const loginTab = document.getElementById("login-tab");
  if (!loginTab) return;
  document
    .getElementById("register-tab")
    .addEventListener("click", () => setAuthMode("register"));
  loginTab.addEventListener("click", () => setAuthMode("login"));
  document.getElementById("auth-submit").addEventListener("click", submitAuth);
  for (const inputId of ["auth-name", "auth-password", "auth-confirm"]) {
    const input = document.getElementById(inputId);
    if (!input) continue;
    input.addEventListener("keydown", (event) => {
      if (event.key === "Enter") {
        event.preventDefault();
        submitAuth();
      }
    });
  }
  document
    .getElementById("auth-logout")
    .addEventListener("click", async (event) => {
      event.currentTarget.disabled = true;
      try {
        await logoutAccount();
      } finally {
        event.currentTarget.disabled = false;
      }
    });
  document
    .getElementById("install-app-btn")
    .addEventListener("click", openInstallGuide);
  const headerAccount = document.getElementById("header-account-button");
  if (headerAccount) {
    headerAccount.addEventListener("click", () => {
      if (typeof switchPage === "function") switchPage("mine");
    });
  }
  window.addEventListener("beforeinstallprompt", (event) => {
    event.preventDefault();
    deferredInstallPrompt = event;
  });
  bootstrapServerSession();
}

async function bootstrapServerSession() {
  const session = readSession();
  if (!session || !session.token) return;
  const username = activeUserName();
  if (!username || localStorage.getItem(userStateKey(username))) return;
  try {
    const payload = await apiRequest("/api/state", {
      headers: authHeaders()
    });
    const serverState = payload.state;
    if (
      serverState &&
      typeof serverState === "object" &&
      !Array.isArray(serverState) &&
      Object.keys(serverState).length
    ) {
      const merged =
        typeof ensureState === "function" &&
        typeof deepMerge === "function" &&
        typeof defaultState === "function"
          ? ensureState(deepMerge(defaultState(), serverState))
          : serverState;
      merged.account = { name: username, loggedIn: true };
      localStorage.setItem(userStateKey(username), JSON.stringify(merged));
      state = merged;
      if (typeof renderAll === "function") renderAll();
      if (typeof renderPk === "function") renderPk();
      renderLoginStatus();
    }
  } catch (error) {
    if (error.status === 401) {
      clearSession();
      if (typeof loadState === "function") state = loadState();
      renderLoginStatus();
    }
  }
}

document.addEventListener("DOMContentLoaded", initAuthUI);
