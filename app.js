const STORAGE_KEY = window.Z_STORAGE_KEY || "star-cat-self-discipline-v1";

const MASCOTS = [
  { id: "hat-cat", name: "红帽小黑猫", module: "待办" },
  { id: "clock-robot", name: "时钟机器人", module: "番茄" },
  { id: "seed", name: "种子团子", module: "打卡" },
  { id: "rocket-fish", name: "火箭飞鱼", module: "社交" },
  { id: "ghost-cat", name: "幽灵小猫", module: "养成" },
  { id: "leather-cat", name: "皮衣黑猫", module: "监督" },
  { id: "owl", name: "猫头鹰", module: "学习" },
  { id: "squirrel", name: "小松鼠", module: "记账" },
  { id: "sloth", name: "小树懒", module: "休息" }
];

const PAGE_IP = {
  todo: { mascot: "hat-cat", text: "红帽清单小黑猫已就位" },
  tomato: { mascot: "clock-robot", text: "时钟太空机器人开始计时" },
  checkin: { mascot: "seed", text: "种子团子等你浇水" },
  finance: { mascot: "squirrel", text: "记账小松鼠开始记账" },
  mine: { mascot: "ghost-cat", text: "夜光幽灵小猫正在守护你" }
};

const PET_ROOMS = [
  { id: "star", name: "星空小屋", icon: "🌌", price: 0 },
  { id: "desk", name: "书桌书房", icon: "📚", price: 80 },
  { id: "tent", name: "露营帐篷", icon: "🏕️", price: 120 },
  { id: "study", name: "自习室", icon: "🪑", price: 160 }
];

const PET_EYE_MASKS = [
  { id: "classic", name: "经典眼罩", icon: "🎭", price: 0 },
  { id: "star", name: "星星眼罩", icon: "✨", price: 60 },
  { id: "heart", name: "爱心眼罩", icon: "❤️", price: 90 },
  { id: "gold", name: "王冠眼罩", icon: "👑", price: 140 }
];

const PET_FLASHLIGHTS = [
  { id: "classic", name: "迷你手电筒", icon: "🔦", price: 0 },
  { id: "rainbow", name: "彩虹手电筒", icon: "🌈", price: 70 },
  { id: "star", name: "星光手电筒", icon: "⭐", price: 110 },
  { id: "laser", name: "激光探照灯", icon: "🛸", price: 150 }
];

const PET_GLOWS = [
  { id: "blue", name: "淡蓝荧光", icon: "💙", price: 0 },
  { id: "mint", name: "薄荷荧光", icon: "💚", price: 50 },
  { id: "gold", name: "暖金荧光", icon: "💛", price: 90 },
  { id: "pink", name: "星粉荧光", icon: "💗", price: 120 }
];

const PET_DECORATIONS = [
  { id: "book", name: "小书本", icon: "📖", price: 0 },
  { id: "timer", name: "小计时器", icon: "⏱️", price: 40 },
  { id: "pot", name: "小花盆", icon: "🪴", price: 55 },
  { id: "bank", name: "小存钱罐", icon: "🐖", price: 75 }
];

const SEASONAL_SKINS = ["开学季", "中秋", "圣诞", "跨年", "夏日限定"];

function defaultState() {
  return {
    energy: 0,
    points: 0,
    fragments: 0,
    habitName: "我的每日目标",
    account: { name: "", loggedIn: false },
    habitProjects: [
      { id: "habit-default", name: "每日打卡", lastCheckin: null, missedDays: 0 }
    ],
    checkinDates: [],
    ideology: {
      tasks: [
        { id: "youth-study", name: "青年大学习", lastCheckin: null },
        { id: "yiban-course", name: "易班优课", lastCheckin: null },
        { id: "league-day", name: "团日主题学习", lastCheckin: null }
      ],
      dates: []
    },
    todos: [],
    transactions: [],
    letters: { received: [], sent: [] },
    taskBoard: {
      week: [],
      month: [],
      year: []
    },
    jar: {
      flowerType: "rose",
      currentBottleStars: 0,
      flowers: [],
      storedBottles: 0,
      soldBottles: 0
    },
    devour: { dates: [], entries: [] },
    plans: {
      tasks: [
        { id: "plan-1", text: "", done: false },
        { id: "plan-2", text: "", done: false },
        { id: "plan-3", text: "", done: false },
        { id: "plan-4", text: "", done: false },
        { id: "plan-5", text: "", done: false },
        { id: "plan-6", text: "", done: false }
      ]
    },
    flags: {
      bullets: [],
      user: { nickname: "我", avatar: "🐱" }
    },
    catState: "lazy",
    pet: {
      room: "star",
      eyeMask: "classic",
      flashlight: "classic",
      glow: "blue",
      decorations: ["book"],
      ownedRooms: ["star"],
      ownedEyeMasks: ["classic"],
      ownedFlashlights: ["classic"],
      ownedGlows: ["blue"],
      ownedDecorations: ["book"],
      seasonalSkins: []
    },
    stats: {
      timerCompletions: 0,
      restCompletions: 0,
      todosCompleted: 0,
      pkRounds: 0,
      postersGenerated: 0,
      blindBoxesOpened: 0
    }
  };
}

let state = loadState();
let timerInterval = null;
let timerMode = "pomodoro";
let timerSeconds = 25 * 60;
let toastTimer = null;
let selectedPeriod = "day";
let ipTimer = null;

const modalBackdrop = document.getElementById("modalBackdrop");
const modalTitle = document.getElementById("modal-title");
const modalBody = document.getElementById("modal-body");
const toast = document.getElementById("toast");

function deepMerge(base, extra) {
  const result = Array.isArray(base) ? [...base] : { ...base };
  if (!extra || typeof extra !== "object") return result;
  Object.entries(extra).forEach(([key, value]) => {
    if (
      value &&
      typeof value === "object" &&
      !Array.isArray(value) &&
      result[key] &&
      typeof result[key] === "object" &&
      !Array.isArray(result[key])
    ) {
      result[key] = deepMerge(result[key], value);
    } else {
      result[key] = value;
    }
  });
  return result;
}

function ensureState(state) {
  const fallback = defaultState();
  if (!Array.isArray(state.habitProjects)) state.habitProjects = fallback.habitProjects;
  if (!state.jar) state.jar = fallback.jar;
  if (!Array.isArray(state.jar.flowers)) state.jar.flowers = [];
  if (!Number.isFinite(state.jar.currentBottleStars)) state.jar.currentBottleStars = 0;
  if (!state.account) state.account = fallback.account;
  if (!state.taskBoard || typeof state.taskBoard !== "object" || Array.isArray(state.taskBoard)) state.taskBoard = fallback.taskBoard;
  return state;
}

function loadState() {
  const fallback = defaultState();
  try {
    const raw = localStorage.getItem(currentStateKey());
    if (!raw) return fallback;
    const parsed = JSON.parse(raw);
    const loaded = ensureState(deepMerge(fallback, parsed));
    const username = activeUserName();
    loaded.account = { name: username || "", loggedIn: Boolean(username) };
    return loaded;
  } catch (error) {
    return fallback;
  }
}

function saveState() {
  const username = activeUserName();
  state.account = { name: username || "", loggedIn: Boolean(username) };
  localStorage.setItem(currentStateKey(), JSON.stringify(state));
  if (typeof scheduleStateSync === "function") scheduleStateSync();
}

function pad(value) {
  return String(value).padStart(2, "0");
}

function todayKey(date) {
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

function previousKey(key) {
  const date = new Date(`${key}T12:00:00`);
  date.setDate(date.getDate() - 1);
  return todayKey(date);
}

function uid(prefix) {
  return `${prefix}-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 7)}`;
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (char) => {
    const map = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
    return map[char];
  });
}

function showToast(message) {
  clearTimeout(toastTimer);
  toast.textContent = message;
  toast.classList.add("show");
  toastTimer = setTimeout(() => toast.classList.remove("show"), 2400);
}

function showIpPop(mascotId, message) {
  const pop = document.getElementById("ipPop");
  const art = document.getElementById("ipPopArt");
  if (!pop || !art) return;
  art.innerHTML = `<use href="mascots.svg#mascot-${mascotId}"></use>`;
  document.getElementById("ipPopText").textContent = message;
  pop.hidden = false;
  pop.style.animation = "none";
  void pop.offsetWidth;
  pop.style.animation = "";
  clearTimeout(ipTimer);
  ipTimer = setTimeout(() => {
    pop.hidden = true;
  }, 1600);
}

function openModal(title, html) {
  modalTitle.textContent = title;
  modalBody.innerHTML = html;
  modalBackdrop.hidden = false;
}

function closeModal() {
  modalBackdrop.hidden = true;
  modalBody.innerHTML = "";
}

function addEnergy(amount) {
  state.energy += amount;
  if (state.energy >= 50) setCatState("perfect");
}

function addFragments(amount) {
  state.fragments += amount;
}

function getStreak() {
  const dates = new Set(state.checkinDates);
  let cursor = new Date();
  if (!dates.has(todayKey(cursor))) cursor.setDate(cursor.getDate() - 1);
  let streak = 0;
  while (dates.has(todayKey(cursor))) {
    streak += 1;
    cursor.setDate(cursor.getDate() - 1);
  }
  return streak;
}

function getSeedStage() {
  const streak = getStreak();
  if (streak >= 30) return { icon: "🌳", label: "长成小树" };
  if (streak >= 14) return { icon: "🌸", label: "开花" };
  if (streak >= 7) return { icon: "🌿", label: "长叶" };
  if (streak >= 3) return { icon: "🌱", label: "发芽" };
  return { icon: "🌰", label: "种子" };
}

function setCatState(type) {
  const cat = document.getElementById("ghostCat");
  const text = document.getElementById("ghost-text");
  if (!cat || !text) return;
  state.catState = type;
  cat.className = "ghost-cat";
  if (type === "lazy") {
    cat.classList.add("state-lazy");
    text.textContent = "偷懒待机";
  } else if (type === "working") {
    cat.classList.add("state-working");
    text.textContent = "努力照亮";
  } else if (type === "perfect") {
    cat.classList.add("state-perfect");
    text.textContent = "高光圆满";
  }
}

function switchPage(pageName) {
  document.querySelectorAll(".page").forEach((page) => {
    page.classList.toggle("active", page.id === `page-${pageName}`);
  });
  document.querySelectorAll(".tab-item").forEach((tab) => {
    tab.classList.toggle("active", tab.dataset.page === pageName);
  });
  const ip = PAGE_IP[pageName];
  if (ip) showIpPop(ip.mascot, ip.text);
}

function renderTodos() {
  const container = document.getElementById("todo-list");
  if (selectedPeriod === "day") {
    if (!state.todos.length) {
      container.innerHTML = '<div class="empty-text">还没有任务，先添加一条。</div>';
      return;
    }
    container.innerHTML = state.todos.map((todo) => `
      <div class="paper-strip ${todo.done ? "done" : ""}">
        <button class="plan-circle ${todo.done ? "done" : ""}" data-action="toggle-todo" data-id="${todo.id}"></button>
        <span>${escapeHtml(todo.text)}</span>
        <button class="delete-btn" data-action="delete-todo" data-id="${todo.id}" aria-label="删除">×</button>
      </div>
    `).join("");
    return;
  }
  const tasks = state.taskBoard[selectedPeriod] || [];
  if (!tasks.length) {
    container.innerHTML = '<div class="empty-text">还没有任务，先添加一条。</div>';
    return;
  }
  container.innerHTML = '<div class="sticky-stack">' + tasks.map((task) => `
    <div class="sticky-card ${task.done ? "done" : ""}">
      <button class="plan-circle ${task.done ? "done" : ""}" data-action="toggle-board-task" data-id="${task.id}"></button>
      <span>${escapeHtml(task.text)}</span>
      <small>${(task.subtasks || []).length}/${getBoardCapacity(selectedPeriod)} 条每日任务</small>
      <div class="sticky-actions">
        <button class="small-btn" data-action="open-board-post" data-id="${task.id}">打开帖子</button>
        <button class="delete-btn" data-action="delete-board-task" data-id="${task.id}" aria-label="删除">×</button>
      </div>
    </div>
  `).join("") + '</div>';
}


function renderFinance() {
  const balance = state.transactions.reduce((sum, item) => sum + (item.type === "income" ? Number(item.amount) : -Number(item.amount)), 0);
  const income = state.transactions.filter((item) => item.type === "income").reduce((sum, item) => sum + Number(item.amount), 0);
  const expense = state.transactions.filter((item) => item.type === "expense").reduce((sum, item) => sum + Number(item.amount), 0);
  const savings = Math.max(0, income - expense);
  const jars = Math.min(12, Math.floor(savings / 50));
  document.getElementById("finance-balance").textContent = `¥${balance.toFixed(2)}`;
  document.getElementById("finance-jars").textContent = jars > 0 ? "🐿️".repeat(jars) : "🕳️";
  const list = document.getElementById("transaction-list");
  if (!state.transactions.length) {
    list.innerHTML = '<div class="todo-item"><span>还没有收支记录，先记一笔。</span></div>';
    return;
  }
  list.innerHTML = [...state.transactions].reverse().map((item) => `
    <div class="todo-item">
      <span>${item.type === "income" ? "＋" : "－"} ${escapeHtml(item.name)} ¥${escapeHtml(item.amount)}</span>
      <span class="tag">${escapeHtml(item.date)}</span>
    </div>
  `).join("");
}

function addTransaction() {
  const name = document.getElementById("transaction-name").value.trim();
  const amount = Number(document.getElementById("transaction-amount").value);
  if (!name || !Number.isFinite(amount) || amount <= 0) {
    showToast("请填写项目和有效金额");
    return;
  }
  state.transactions.push({
    id: uid("tx"),
    type: document.getElementById("transaction-type").value,
    name,
    amount: amount.toFixed(2),
    date: todayKey(new Date())
  });
  addEnergy(2);
  addFragments(1);
  document.getElementById("transaction-name").value = "";
  document.getElementById("transaction-amount").value = "";
  saveState();
  renderAll();
  showToast("小松鼠已记一笔");
}

function addTodo() {
  const input = document.getElementById("todo-input");
  const text = input.value.trim();
  if (!text) return;
  const item = { id: uid("todo"), text, done: false, subtasks: [] };
  if (selectedPeriod === "day") {
    state.todos.push(item);
  } else {
    state.taskBoard[selectedPeriod].push(item);
  }
  input.value = "";
  saveState();
  renderTodos();
}


function toggleTodo(id) {
  const todo = state.todos.find((item) => item.id === id);
  if (!todo) return;
  todo.done = !todo.done;
  if (todo.done) {
    state.stats.todosCompleted += 1;
    addEnergy(3);
    addFragments(1);
    showToast("任务完成 +3 星光能量");
  }
  saveState();
  renderAll();
}

function toggleBoardTask(id) {
  const list = state.taskBoard[selectedPeriod] || [];
  const task = list.find((item) => item.id === id);
  if (!task) return;
  task.done = !task.done;
  if (task.done) {
    state.stats.todosCompleted += 1;
    addEnergy(3);
    addFragments(1);
    showToast("任务完成 +3 星光能量");
  }
  saveState();
  renderTodos();
}


function deleteTodo(id) {
  state.todos = state.todos.filter((item) => item.id !== id);
  saveState();
  renderTodos();
}

function deleteBoardTask(id) {
  state.taskBoard[selectedPeriod] = (state.taskBoard[selectedPeriod] || []).filter((item) => item.id !== id);
  saveState();
  renderTodos();
}


function renderTimer() {
  const minutes = Math.floor(timerSeconds / 60);
  const seconds = timerSeconds % 60;
  const text = `${pad(minutes)}:${pad(seconds)}`;
  document.getElementById("timer-display").textContent = text;
  const focusTimer = document.getElementById("focus-timer");
  if (focusTimer) focusTimer.textContent = text;
}

function setTimerMode(mode) {
  timerMode = mode;
  timerSeconds = mode === "pomodoro" ? 25 * 60 : 5 * 60;
  document.getElementById("mode-pomodoro").classList.toggle("active", mode === "pomodoro");
  document.getElementById("mode-rest").classList.toggle("active", mode === "rest");
  document.getElementById("timer-note").textContent = mode === "pomodoro" ? "完成番茄钟可获得 10 点星光能量" : "完成休息也可获得 6 点星光能量";
  renderTimer();
}

function startTimer() {
  if (timerInterval) return;
  setCatState("working");
  openFocusScene();
  timerInterval = setInterval(() => {
    timerSeconds -= 1;
    renderTimer();
    if (timerSeconds <= 0) {
      clearInterval(timerInterval);
      timerInterval = null;
      const energy = timerMode === "pomodoro" ? 10 : 6;
      if (timerMode === "pomodoro") state.stats.timerCompletions += 1;
      else state.stats.restCompletions += 1;
      addEnergy(energy);
      addFragments(1);
      saveState();
      renderAll();
      const scene = document.getElementById("focus-scene");
      if (scene) scene.hidden = true;
      showToast(`${timerMode === "pomodoro" ? "番茄" : "休息"}完成 +${energy} 星光能量`);
    }
  }, 1000);
}

function openFocusScene() {
  const scene = document.getElementById("focus-scene");
  const robot = document.getElementById("focus-robot");
  if (!scene) return;
  scene.hidden = false;
  if (robot) robot.className = "focus-robot sit";
  renderTimer();
}

function runFocusRobotExit() {
  const scene = document.getElementById("focus-scene");
  const robot = document.getElementById("focus-robot");
  if (!scene || !robot) return;
  robot.className = "focus-robot stand";
  setTimeout(() => { robot.className = "focus-robot run"; }, 450);
  setTimeout(() => { robot.className = "focus-robot bow"; }, 1400);
  setTimeout(() => { robot.className = "focus-robot wave"; }, 2200);
  setTimeout(() => { robot.className = "focus-robot smile"; }, 2700);
  setTimeout(() => {
    scene.hidden = true;
    robot.className = "focus-robot sit";
  }, 3600);
}

function pauseTimer() {
  clearInterval(timerInterval);
  timerInterval = null;
  const scene = document.getElementById("focus-scene");
  if (scene && !scene.hidden) {
    runFocusRobotExit();
  }
}

function resetTimer() {
  clearInterval(timerInterval);
  timerInterval = null;
  timerSeconds = timerMode === "pomodoro" ? 25 * 60 : 5 * 60;
  setCatState("lazy");
  renderTimer();
  const scene = document.getElementById("focus-scene");
  if (scene) scene.hidden = true;
}

function renderCheckin() {
  document.getElementById("streak-num").textContent = getStreak();
  renderHabitProjects();
  renderIdeology();
}

function renderIdeology() {
  const container = document.getElementById("ideology-list");
  if (!container) return;
  if (!state.ideology) state.ideology = { tasks: [], dates: [] };
  const today = todayKey(new Date());
  const tasks = state.ideology.tasks || [];
  const doneCount = tasks.filter((task) => task.lastCheckin === today).length;
  const count = document.getElementById("ideology-count");
  if (count) count.textContent = `今日 ${doneCount}/${tasks.length}`;
  const rows = tasks.map((task) => {
    const done = task.lastCheckin === today;
    return `
      <div class="ideology-item ${done ? "done" : ""}">
        <span>${done ? "✅" : "🎓"}</span>
        <strong>${escapeHtml(task.name)}</strong>
        <button class="small-btn" data-action="checkin-ideology" data-id="${task.id}" ${done ? "disabled" : ""}>${done ? "已打卡" : "完成打卡"}</button>
      </div>
    `;
  }).join("");
  container.innerHTML = rows || '<div class="empty-text">暂无思政学习任务</div>';
}

function checkinIdeology(id) {
  const today = todayKey(new Date());
  if (!state.ideology) state.ideology = { tasks: [], dates: [] };
  const task = (state.ideology.tasks || []).find((item) => item.id === id);
  if (!task) return;
  if (task.lastCheckin === today) {
    showToast("今天已经完成过这个任务了");
    return;
  }
  task.lastCheckin = today;
  if (!state.ideology.dates.includes(today)) state.ideology.dates.push(today);
  state.points += 3;
  addEnergy(6);
  saveState();
  renderAll();
  showToast(`思政打卡完成 +6 星光能量：${task.name}`);
}

function renderHabitProjects() {
  const container = document.getElementById("habit-project-list");
  if (!container) return;
  const today = todayKey(new Date());
  state.habitProjects.forEach((project) => {
    if (project.lastCheckin) {
      const diff = Math.floor((new Date(today) - new Date(`${project.lastCheckin}T12:00:00`)) / 86400000);
      project.missedDays = Math.max(0, diff - 1);
    }
    project.seedAlive = project.missedDays < 20;
  });
  const rows = state.habitProjects.map((project) => {
    const done = project.lastCheckin === today;
    const dead = !project.seedAlive;
    const icon = dead ? "💀" : project.missedDays >= 10 ? "🪹" : project.missedDays >= 5 ? "🧦" : project.missedDays >= 1 ? "🌱" : "🌰";
    const status = dead ? "种子已消失" : project.missedDays >= 10 ? "快要枯萎" : project.missedDays >= 5 ? "开始枯萎" : project.missedDays >= 1 ? "有点干" : "健康";
    return `
      <div class="habit-project ${done ? "done" : ""}">
        <span class="project-seed">${icon}</span>
        <div>
          <strong>${escapeHtml(project.name)}</strong>
          <small>${status} ? ${project.missedDays}/20 天未打卡</small>
        </div>
        <button class="small-btn" data-action="checkin-project" data-id="${project.id}" ${done ? "disabled" : ""}>${done ? "已打卡" : "打卡"}</button>
        <button class="delete-btn" data-action="delete-habit-project" data-id="${project.id}" aria-label="删除">×</button>
      </div>
    `;
  }).join("");
  container.innerHTML = rows || '<div class="empty-text">还没有打卡项目</div>';
}

function checkinProject(id) {
  const today = todayKey(new Date());
  const project = state.habitProjects.find((item) => item.id === id);
  if (!project) return;
  if (project.lastCheckin === today) {
    showToast("今天已经打过这个项目了");
    return;
  }
  project.lastCheckin = today;
  project.missedDays = 0;
  if (!state.checkinDates.includes(today)) state.checkinDates.push(today);
  state.points += 2;
  addEnergy(5);
  addFragments(1);
  state.jar.currentBottleStars += 1;
  if (state.jar.currentBottleStars % 20 === 0 && state.jar.flowers.length < 10) {
    state.jar.flowers.push(state.jar.flowerType);
  }
  saveState();
  renderAll();
  const jarEl = document.getElementById("seed-jar");
  if (jarEl) {
    jarEl.classList.remove("star-thrown");
    void jarEl.offsetWidth;
    jarEl.classList.add("star-thrown");
  }
  const reaction = document.getElementById("seed-reaction");
  if (reaction) {
    reaction.textContent = "星星进罐了，种子喝饱了 +5 星光能量";
    reaction.classList.add("show");
    setTimeout(() => reaction.classList.remove("show"), 1800);
  }
  showToast("打卡成功，星星进罐 +5 星光能量");
}

function addHabitProject() {
  const input = document.getElementById("habit-name");
  const value = input.value.trim();
  if (!value) {
    showToast("请输入打卡项目");
    return;
  }
  if (state.habitProjects.length >= 5) {
    showToast("最多只能添加 5 个打卡项目");
    return;
  }
  state.habitProjects.push({ id: uid("habit"), name: value, lastCheckin: null, missedDays: 0 });
  input.value = "";
  saveState();
  renderCheckin();
  showToast("打卡项目已添加");
}

function deleteHabitProject(id) {
  state.habitProjects = state.habitProjects.filter((item) => item.id !== id);
  saveState();
  renderCheckin();
  showToast("打卡项目已删除");
}

function renderEnergy() {
  document.getElementById("energy-num").textContent = state.energy;
  document.getElementById("energy-num-mine").textContent = state.energy;
}

function renderGhost() {
  setCatState(state.catState);
}

function renderGallery() {
  const unlockedIds = getUnlockedMascots();
  document.getElementById("mascot-count").textContent = `${unlockedIds.length}/9`;
  document.getElementById("mascot-gallery").innerHTML = MASCOTS
    .map((mascot) => {
      const unlocked = unlockedIds.has(mascot.id);
      return `
        <div class="mascot-cell ${unlocked ? "unlocked" : ""}">
          <svg class="fallback" aria-hidden="true"><use href="mascots.svg#mascot-${mascot.id}"></use></svg>
          <img class="mascot-img" src="assets/mascot-${mascot.id}.png" alt="" onload="this.previousElementSibling.style.display='none'" onerror="this.remove()">
          <span>${mascot.name}</span>
        </div>
      `;
    })
    .join("");
}

function getUnlockedMascots() {
  const unlocked = new Set();
  if (state.stats.todosCompleted > 0) unlocked.add("hat-cat");
  if (state.stats.timerCompletions > 0) unlocked.add("clock-robot");
  if (state.checkinDates.length > 0) unlocked.add("seed");
  if (state.stats.pkRounds > 0) unlocked.add("rocket-fish");
  if (state.energy > 0) unlocked.add("ghost-cat");
  if (state.catState === "working" || state.catState === "perfect") unlocked.add("leather-cat");
  if (state.points >= 10) unlocked.add("owl");
  if (state.fragments >= 3) unlocked.add("squirrel");
  if (state.stats.restCompletions > 0) unlocked.add("sloth");
  return unlocked;
}

function renderAchievements() {
  const achievements = [
    { icon: "🏅", name: "第一次打卡", done: state.checkinDates.length > 0 },
    { icon: "🔥", name: "连续 7 天", done: getStreak() >= 7 },
    { icon: "⏰", name: "番茄 3 次", done: state.stats.timerCompletions >= 3 },
    { icon: "📋", name: "完成 5 个待办", done: state.stats.todosCompleted >= 5 },
    { icon: "🚀", name: "PK 一次", done: state.stats.pkRounds > 0 },
    { icon: "🎨", name: "生成海报", done: state.stats.postersGenerated > 0 },
    { icon: "🎓", name: "思政打卡 3 次", done: (state.ideology ? state.ideology.dates.length : 0) >= 3 }
  ];
  document.getElementById("achievement-grid").innerHTML = achievements
    .map((item) => `
      <div class="achievement ${item.done ? "unlocked" : ""}">
        <strong>${item.icon}</strong>
        <span>${item.name}</span>
      </div>
    `)
    .join("");
}

function renderAll() {
  renderTodos();
  renderFinance();
  renderTimer();
  renderCheckin();
  renderJar();
  renderEnergy();
  renderGhost();
  renderGallery();
  renderAchievements();
}

function renderPk() {
  const userScore = state.energy + state.stats.todosCompleted * 5 + state.checkinDates.length * 10;
  const opponentScore = Math.max(1, Math.round(userScore * (0.6 + Math.random() * 0.8)));
  const maxScore = Math.max(userScore, opponentScore, 1);
  document.getElementById("pk-panel").innerHTML = `
    <div class="pk-bar">
      <div class="pk-bar-head"><span>我</span><strong>${userScore}</strong></div>
      <div class="pk-track"><div class="pk-fill" style="width:${Math.round((userScore / maxScore) * 100)}%"></div></div>
    </div>
    <div class="pk-bar">
      <div class="pk-bar-head"><span>好友「小拾」</span><strong>${opponentScore}</strong></div>
      <div class="pk-track"><div class="pk-fill" style="width:${Math.round((opponentScore / maxScore) * 100)}%"></div></div>
    </div>
  `;
  document.getElementById("pk-result").textContent = userScore >= opponentScore ? "我领先" : "对方领先";
}

function startPk() {
  state.stats.pkRounds += 1;
  saveState();
  renderPk();
  showToast("火箭飞鱼已升空，本轮 PK 开始");
}

function openPetShop() {
  const categories = [
    { key: "rooms", label: "居住背景", items: PET_ROOMS },
    { key: "eyeMasks", label: "眼罩款式", items: PET_EYE_MASKS },
    { key: "flashlights", label: "手电筒", items: PET_FLASHLIGHTS },
    { key: "glows", label: "荧光颜色", items: PET_GLOWS },
    { key: "decorations", label: "小摆件", items: PET_DECORATIONS }
  ];
  const html = categories
    .map((category) => {
      const rows = category.items
        .map((item) => {
          const owned = isOwned(category.key, item.id);
          const selected = isSelected(category.key, item.id);
          return `
            <div class="shop-item">
              <span>${item.icon}</span>
              <div>
                <strong>${item.name}</strong>
                <small>${owned ? (selected ? "使用中" : "已拥有") : `${item.price} 星光能量`}</small>
              </div>
              <button class="btn ${selected ? "gray" : ""}" data-action="buy-pet" data-category="${category.key}" data-id="${item.id}">${selected ? "使用中" : owned ? "使用" : "购买"}</button>
            </div>
          `;
        })
        .join("");
      return `<h3>${category.label}</h3>${rows}`;
    })
    .join("");
  openModal("装扮夜光幽灵小猫", html);
}

function isOwned(category, id) {
  if (category === "rooms") return state.pet.ownedRooms.includes(id);
  if (category === "eyeMasks") return state.pet.ownedEyeMasks.includes(id);
  if (category === "flashlights") return state.pet.ownedFlashlights.includes(id);
  if (category === "glows") return state.pet.ownedGlows.includes(id);
  if (category === "decorations") return state.pet.ownedDecorations.includes(id);
  return false;
}

function isSelected(category, id) {
  if (category === "rooms") return state.pet.room === id;
  if (category === "eyeMasks") return state.pet.eyeMask === id;
  if (category === "flashlights") return state.pet.flashlight === id;
  if (category === "glows") return state.pet.glow === id;
  if (category === "decorations") return state.pet.decorations.includes(id);
  return false;
}

function buyPetItem(category, id) {
  const items = {
    rooms: PET_ROOMS,
    eyeMasks: PET_EYE_MASKS,
    flashlights: PET_FLASHLIGHTS,
    glows: PET_GLOWS,
    decorations: PET_DECORATIONS
  };
  const item = items[category].find((entry) => entry.id === id);
  if (!item) return;
  const owned = isOwned(category, id);
  if (!owned) {
    if (state.energy < item.price) {
      showToast("星光能量不足");
      return;
    }
    state.energy -= item.price;
    if (category === "rooms") state.pet.ownedRooms.push(id);
    if (category === "eyeMasks") state.pet.ownedEyeMasks.push(id);
    if (category === "flashlights") state.pet.ownedFlashlights.push(id);
    if (category === "glows") state.pet.ownedGlows.push(id);
    if (category === "decorations") state.pet.ownedDecorations.push(id);
  }
  if (category === "rooms") state.pet.room = id;
  if (category === "eyeMasks") state.pet.eyeMask = id;
  if (category === "flashlights") state.pet.flashlight = id;
  if (category === "glows") state.pet.glow = id;
  if (category === "decorations") {
    if (state.pet.decorations.includes(id)) {
      state.pet.decorations = state.pet.decorations.filter((entry) => entry !== id);
    } else {
      state.pet.decorations.push(id);
    }
  }
  saveState();
  renderAll();
  openPetShop();
  showToast(`已设置「${item.name}」`);
}

function openBlindBox() {
  if (state.points < 30) {
    showToast("积分不足，开盲盒需要 30 积分");
    return;
  }
  state.points -= 30;
  state.stats.blindBoxesOpened += 1;
  const skin = SEASONAL_SKINS[Math.floor(Math.random() * SEASONAL_SKINS.length)];
  if (state.pet.seasonalSkins.includes(skin)) {
    addFragments(5);
    showToast(`开出重复皮肤「${skin}」，转化为 5 碎片`);
  } else {
    state.pet.seasonalSkins.push(skin);
    showToast(`开出季节皮肤「${skin}」`);
  }
  saveState();
  renderAll();
}

function generatePoster() {
  const canvas = document.createElement("canvas");
  canvas.width = 800;
  canvas.height = 1100;
  const ctx = canvas.getContext("2d");
  const gradient = ctx.createLinearGradient(0, 0, 0, canvas.height);
  gradient.addColorStop(0, "#eaf2ff");
  gradient.addColorStop(1, "#fff0f4");
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.fillStyle = "#24314f";
  ctx.textAlign = "center";
  ctx.font = "800 54px sans-serif";
  ctx.fillText("Z", canvas.width / 2, 90);
  ctx.font = "600 26px sans-serif";
  ctx.fillStyle = "#7d889c";
  ctx.fillText("IP 陪伴自律 APP", canvas.width / 2, 140);

  const colors = ["#4b5058", "#8fc3ee", "#f3e4c4", "#f4b168", "#cfe6ff", "#4b5058", "#b99fd9", "#c97b45", "#a8d7a0"];
  MASCOTS.forEach((mascot, index) => {
    const x = 120 + (index % 3) * 220;
    const y = 240 + Math.floor(index / 3) * 180;
    ctx.beginPath();
    ctx.arc(x, y, 62, 0, Math.PI * 2);
    ctx.fillStyle = colors[index];
    ctx.fill();
    ctx.strokeStyle = "#ffffff";
    ctx.lineWidth = 7;
    ctx.stroke();
    ctx.fillStyle = "#24314f";
    ctx.font = "700 18px sans-serif";
    ctx.fillText(mascot.name, x, y + 92);
  });

  const stats = [
    `连续打卡 ${getStreak()} 天`,
    `星光能量 ${state.energy}`,
    `完成待办 ${state.stats.todosCompleted} 项`,
    `番茄 ${state.stats.timerCompletions} 次`
  ];
  ctx.fillStyle = "#24314f";
  ctx.font = "700 28px sans-serif";
  stats.forEach((stat, index) => {
    ctx.fillText(stat, canvas.width / 2, 820 + index * 48);
  });

  const link = document.createElement("a");
  link.download = "Z成果海报.png";
  link.href = canvas.toDataURL("image/png");
  document.body.appendChild(link);
  link.click();
  link.remove();
  state.stats.postersGenerated += 1;
  saveState();
  renderAchievements();
  showToast("成果海报已生成");
}

document.querySelectorAll(".tab-item").forEach((tab) => {
  tab.addEventListener("click", () => switchPage(tab.dataset.page));
});

document.querySelectorAll(".state-btn").forEach((button) => {
  button.addEventListener("click", () => {
    document.querySelectorAll(".state-btn").forEach((item) => item.classList.toggle("active", item === button));
    document.getElementById("mascot-gallery").dataset.state = button.dataset.mascotState;
  });
});

document.getElementById("todo-add").addEventListener("click", addTodo);
document.getElementById("transaction-add").addEventListener("click", addTransaction);
document.getElementById("habit-save").addEventListener("click", addHabitProject);
document.getElementById("mode-pomodoro").addEventListener("click", () => setTimerMode("pomodoro"));
document.getElementById("mode-rest").addEventListener("click", () => setTimerMode("rest"));
document.getElementById("timer-start").addEventListener("click", startTimer);
document.getElementById("timer-pause").addEventListener("click", pauseTimer);
document.getElementById("timer-reset").addEventListener("click", resetTimer);
document.getElementById("pk-start").addEventListener("click", startPk);
document.getElementById("pet-shop-btn").addEventListener("click", openPetShop);
document.getElementById("blindbox-btn").addEventListener("click", openBlindBox);
document.getElementById("poster-btn").addEventListener("click", generatePoster);
document.getElementById("modal-close").addEventListener("click", closeModal);
modalBackdrop.addEventListener("click", (event) => {
  if (event.target === modalBackdrop) closeModal();
});

document.getElementById("social-team").addEventListener("click", () => showToast("自律小队功能接入后端后开放"));
document.getElementById("social-challenge").addEventListener("click", () => {
  switchPage("social");
  showToast("21 天挑战赛需要好友后端接入");
});
document.getElementById("social-study").addEventListener("click", () => showToast("云端自习室需要实时音视频服务"));

document.addEventListener("click", (event) => {
  const element = event.target.closest("[data-action]");
  if (!element) return;
  const action = element.dataset.action;
  if (action === "toggle-todo") toggleTodo(element.dataset.id);
  if (action === "delete-todo") deleteTodo(element.dataset.id);
  if (action === "buy-pet") buyPetItem(element.dataset.category, element.dataset.id);
});

document.getElementById("todo-input").addEventListener("keydown", (event) => {
  if (event.key === "Enter") addTodo();
});

window.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && !modalBackdrop.hidden) closeModal();
});

if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("sw.js").catch(() => {});
  });
}

renderAll();
renderPk();

const LETTER_SAMPLES = [
  { text: "今天有点累，但想找个人说说话。", tags: ["emo", "鼓励"] },
  { text: "连续打卡第 3 天，突然很想被人看见。", tags: ["打卡", "鼓励"] },
  { text: "学不进去的时候，你是怎么坚持下来的？", tags: ["学习", "方法"] }
];

const PLAN_TEMPLATES = [
  {
    id: "study",
    name: "学霸冲刺计划",
    tasks: ["早读 30 分钟", "完成今日作业", "刷题 20 道", "整理错题本", "复习 1 小时", "复盘今日学习"]
  },
  {
    id: "health",
    name: "健康自律计划",
    tasks: ["早起喝水", "运动 20 分钟", "少喝奶茶", "按时吃三餐", "23:30 前睡觉", "记录今日状态"]
  },
  {
    id: "work",
    name: "工作冲刺计划",
    tasks: ["列出今日三件事", "优先处理最难任务", "专注 90 分钟", "处理消息 30 分钟", "整理工作笔记", "写明日计划"]
  }
];

function renderNewFeatures() {
  const today = todayKey(new Date());
  const devourCount = state.devour.dates.filter((item) => item === today).length;
  const letterTag = document.getElementById("letter-count");
  const devourTag = document.getElementById("devour-count");
  if (letterTag) letterTag.textContent = `${state.letters.received.length} 封`;
  if (devourTag) devourTag.textContent = `今日 ${devourCount}/3`;
}

function openLetterModal() {
  openModal(
    "写匿名信",
    `
      <textarea id="letter-text" maxlength="500" placeholder="匿名寄出，没有名字"></textarea>
      <input id="letter-keywords" maxlength="60" placeholder="关键词：emo、学习、鼓励">
      <div class="modal-actions">
        <button class="btn gray" data-action="close-modal">取消</button>
        <button class="btn" data-action="send-letter">寄出</button>
      </div>
    `
  );
}

function sendLetter() {
  const text = document.getElementById("letter-text").value.trim();
  const keywords = document.getElementById("letter-keywords").value.split(/[,，、]/).map((item) => item.trim()).filter(Boolean);
  if (!text) {
    showToast("先写一点想倾诉的内容");
    return;
  }
  state.letters.sent.push({ date: todayKey(new Date()), text, keywords });
  saveState();
  renderNewFeatures();
  closeModal();
  showLetterFly();
  showToast("匿名信已寄出");
}

function showLetterFly() {
  const fly = document.createElement("div");
  fly.className = "letter-fly";
  fly.textContent = "✉";
  document.body.appendChild(fly);
  setTimeout(() => fly.remove(), 1700);
}

function openLetterInbox() {
  const items = [...state.letters.received].reverse();
  const rows = items.length
    ? items.map((letter) => `
        <div class="letter-item">
          <span>${escapeHtml(letter.text)}</span>
          <small>${escapeHtml(letter.date)}</small>
        </div>
      `).join("")
    : '<div class="empty-text">还没有收到匿名信</div>';
  openModal(
    "匿名收件箱",
    `
      <div class="letter-list">${rows}</div>
      <div class="modal-actions">
        <button class="btn" data-action="receive-letter">模拟收一封信</button>
      </div>
    `
  );
}

function receiveSampleLetter() {
  const sample = LETTER_SAMPLES[Math.floor(Math.random() * LETTER_SAMPLES.length)];
  state.letters.received.push({ date: todayKey(new Date()), text: sample.text, tags: sample.tags });
  saveState();
  renderNewFeatures();
  openLetterInbox();
  showToast("收到 1 封匿名信");
}

function openReviewModal(period) {
  const days = period === "daily" ? 1 : period === "weekly" ? 7 : 30;
  const checkins = state.checkinDates.filter((date) => {
    const diff = Math.floor((new Date() - new Date(`${date}T12:00:00`)) / 86400000);
    return diff >= 0 && diff < days;
  }).length;
    const rows = [
      ["待办完成", state.stats.todosCompleted],
      ["打卡天数", checkins],
      ["思政打卡", state.ideology ? state.ideology.dates.length : 0],
      ["记账笔数", state.transactions.length],
      ["星光能量", state.energy],
    ["积分", state.points]
  ];
  const title = period === "daily" ? "每日回顾" : period === "weekly" ? "每周回顾" : "每月回顾";
  const table = rows.map((row) => `<tr><td>${row[0]}</td><td><strong>${row[1]}</strong></td></tr>`).join("");
  openModal(
    title,
    `
      <table class="review-table">
        <thead><tr><th>项目</th><th>数值</th></tr></thead>
        <tbody>${table}</tbody>
      </table>
      <canvas id="review-chart" width="300" height="200"></canvas>
    `
  );
  const canvas = document.getElementById("review-chart");
  if (canvas) drawReviewPie(canvas, rows.map((row) => row[1]));
}

function drawReviewPie(canvas, values) {
  const ctx = canvas.getContext("2d");
  const total = values.reduce((sum, value) => sum + Number(value), 0) || 1;
  const colors = ["#7c3aed", "#a855f7", "#c084fc", "#f0abfc", "#ddd6fe"];
  let start = -Math.PI / 2;
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  values.forEach((value, index) => {
    const angle = (Number(value) / total) * Math.PI * 2;
    ctx.beginPath();
    ctx.moveTo(150, 100);
    ctx.arc(150, 100, 82, start, start + angle);
    ctx.fillStyle = colors[index % colors.length];
    ctx.fill();
    start += angle;
  });
  ctx.beginPath();
  ctx.arc(150, 100, 34, 0, Math.PI * 2);
  ctx.fillStyle = "#ffffff";
  ctx.fill();
}

function openDevourModal() {
  const today = todayKey(new Date());
  const count = state.devour.dates.filter((item) => item === today).length;
  if (count >= 3) {
    showToast("今天已经吞噬 3 次负面情绪了");
    return;
  }
  openModal(
    "幽灵吞噬负面情绪",
    `
      <textarea id="devour-text" maxlength="300" placeholder="把不开心的事写下来，小幽灵会吃掉它"></textarea>
      <div class="modal-actions">
        <button class="btn gray" data-action="close-modal">取消</button>
        <button class="btn" data-action="send-devour">吞噬 +5 积分</button>
      </div>
    `
  );
}

function devourNegative() {
  const today = todayKey(new Date());
  const text = document.getElementById("devour-text").value.trim();
  if (!text) {
    showToast("先写一点负面情绪");
    return;
  }
  state.devour.dates.push(today);
  state.devour.entries.push({ date: today, text });
  state.points += 5;
  saveState();
  renderAll();
  renderNewFeatures();
  closeModal();
  showDevourAnimation();
}

function showDevourAnimation() {
  const overlay = document.createElement("div");
  overlay.className = "devour-overlay";
  overlay.innerHTML = `
    <div class="devour-paper">📄</div>
    <div class="devour-ghost">
      <svg aria-hidden="true"><use href="mascots.svg#mascot-ghost-cat"></use></svg>
    </div>
    <div class="devour-plus">+5 积分</div>
  `;
  document.body.appendChild(overlay);
  setTimeout(() => overlay.classList.add("swallow"), 500);
  setTimeout(() => overlay.querySelector(".devour-plus").classList.add("show"), 1900);
  setTimeout(() => overlay.remove(), 3300);
}

function openPlanModal() {
  const rows = state.plans.tasks.map((task) => `
    <div class="plan-line">
      <button class="plan-circle ${task.done ? "done" : ""}" data-action="toggle-plan" data-id="${task.id}"></button>
      <input value="${escapeHtml(task.text)}" data-action="edit-plan" data-id="${task.id}" maxlength="60">
    </div>
  `).join("");
  openModal(
    "做计划",
    `
      <div class="plan-lines">${rows}</div>
      <div class="modal-actions">
        <button class="btn gray" data-action="plan-templates">计划模板</button>
        <button class="btn gray" data-action="add-plan-line">加一行</button>
      </div>
    `
  );
}

function openPlanTemplates() {
  const rows = PLAN_TEMPLATES.map((template) => `
    <button class="plan-template" data-action="apply-template" data-id="${template.id}">${template.name}</button>
  `).join("");
  openModal("选择计划模板", rows);
}

function applyPlanTemplate(id) {
  const template = PLAN_TEMPLATES.find((item) => item.id === id);
  if (!template) return;
  state.plans.tasks = template.tasks.map((text, index) => ({
    id: `plan-${Date.now()}-${index}`,
    text,
    done: false
  }));
  saveState();
  openPlanModal();
  showToast(`已应用「${template.name}」`);
}

function addPlanLine() {
  state.plans.tasks.push({ id: uid("plan"), text: "", done: false });
  saveState();
  openPlanModal();
}

function togglePlanTask(id) {
  const task = state.plans.tasks.find((item) => item.id === id);
  if (!task) return;
  task.done = !task.done;
  saveState();
  openPlanModal();
}

function updatePlanText(id, value) {
  const task = state.plans.tasks.find((item) => item.id === id);
  if (!task) return;
  task.text = value;
  saveState();
}

function openFlagModal() {
  openModal(
    "立下 Flag",
    `
      <input id="flag-nickname" maxlength="12" placeholder="昵称" value="${escapeHtml(state.flags.user.nickname)}">
      <div class="flag-sentence">
        我是 <input id="flag-adj" maxlength="10" placeholder="牛逼的、帅气的、美炸了的"> 的
        <input id="flag-title" maxlength="10" placeholder="公主大人、女王陛下、皇帝陛下">
        ，我在未来 <input id="flag-days" maxlength="4" placeholder="1、2、3、4"> 天，会做到
        <input id="flag-goal" maxlength="30" placeholder="完成什么目标">
      </div>
      <div class="modal-actions">
        <button class="btn gray" data-action="close-modal">取消</button>
        <button class="btn" data-action="send-flag">发送弹幕</button>
      </div>
    `
  );
}

function sendFlag() {
  const nickname = document.getElementById("flag-nickname").value.trim() || "我";
  const adj = document.getElementById("flag-adj").value.trim() || "牛逼的";
  const title = document.getElementById("flag-title").value.trim() || "公主大人";
  const days = document.getElementById("flag-days").value.trim() || "1";
  const goal = document.getElementById("flag-goal").value.trim() || "完成一个小目标";
  const text = `我是${adj}的${title}，我在未来${days}天，会做到${goal}`;
  state.flags.user.nickname = nickname;
  state.flags.bullets.push({ text, time: Date.now() });
  saveState();
  closeModal();
  showFlagBullet(nickname, text);
  showToast("Flag 已发送");
}

function showFlagBullet(nickname, text) {
  const bullet = document.createElement("div");
  bullet.className = "flag-bullet";
  bullet.innerHTML = `<span class="flag-avatar">${state.flags.user.avatar}</span><strong>${escapeHtml(nickname)}</strong>：${escapeHtml(text)}`;
  bullet.style.top = `${70 + Math.random() * 80}px`;
  document.body.appendChild(bullet);
  setTimeout(() => bullet.remove(), 9000);
}

function fireHeart() {
  if (state.points < 10) {
    showToast("小红心需要 10 积分");
    return;
  }
  state.points -= 10;
  saveState();
  renderAll();
  showHeartAnimation();
}

function showHeartAnimation() {
  const overlay = document.createElement("div");
  overlay.className = "heart-overlay";
  overlay.innerHTML = '<div class="big-heart">❤️</div>';
  document.body.appendChild(overlay);
  setTimeout(() => overlay.remove(), 2400);
}

function fireRocket() {
  if (state.points < 30) {
    showToast("火箭需要 30 积分");
    return;
  }
  state.points -= 30;
  saveState();
  renderAll();
  showRocketAnimation();
}

function showRocketAnimation() {
  const overlay = document.createElement("div");
  overlay.className = "rocket-overlay";
  overlay.innerHTML = `
    <div class="rocket-emoji">🚀</div>
    <div class="firework f1">🎆</div>
    <div class="firework f2">✨</div>
    <div class="firework f3">🎇</div>
    <div class="firework f4">💥</div>
    <div class="firework f5">🌟</div>
  `;
  document.body.appendChild(overlay);
  setTimeout(() => overlay.remove(), 4200);
}

document.getElementById("letter-open").addEventListener("click", openLetterModal);
document.getElementById("letter-inbox").addEventListener("click", openLetterInbox);
document.getElementById("review-daily").addEventListener("click", () => openReviewModal("daily"));
document.getElementById("review-weekly").addEventListener("click", () => openReviewModal("weekly"));
document.getElementById("review-monthly").addEventListener("click", () => openReviewModal("monthly"));
document.getElementById("devour-open").addEventListener("click", openDevourModal);
document.getElementById("plan-open").addEventListener("click", openPlanModal);
document.getElementById("flag-open").addEventListener("click", openFlagModal);
document.getElementById("flag-heart").addEventListener("click", fireHeart);
document.getElementById("flag-rocket").addEventListener("click", fireRocket);

document.addEventListener("click", (event) => {
  const element = event.target.closest("[data-action]");
  if (!element) return;
  const action = element.dataset.action;
  if (action === "send-letter") sendLetter();
  if (action === "receive-letter") receiveSampleLetter();
  if (action === "send-devour") devourNegative();
  if (action === "plan-templates") openPlanTemplates();
  if (action === "apply-template") applyPlanTemplate(element.dataset.id);
  if (action === "add-plan-line") addPlanLine();
  if (action === "toggle-plan") togglePlanTask(element.dataset.id);
  if (action === "send-flag") sendFlag();
});

document.addEventListener("input", (event) => {
  if (event.target.dataset.action === "edit-plan") {
    updatePlanText(event.target.dataset.id, event.target.value);
  }
});

renderNewFeatures();

const DAILY_QUOTES = [
  { text: "今天不必完美，只需要比昨天多走一步。", source: "Z 每日能量" },
  { text: "你为自己做的每一件小事，都会在时间里发出光。", source: "Z 每日能量" },
  { text: "别怕慢，慢也是一种向前。", source: "Z 每日能量" },
  { text: "真正的自律，是把日子过成自己喜欢的样子。", source: "Z 每日能量" },
  { text: "今天也要温柔地把自己接住。", source: "Z 每日能量" },
  { text: "专注当下，未来自然会向你走来。", source: "Z 每日能量" },
  { text: "你已经比昨天更接近想要的自己了。", source: "Z 每日能量" },
  { text: "疲惫时可以休息，但不要轻易放弃。", source: "Z 每日能量" },
  { text: "每一个完成的小目标，都是你向自己证明的勇气。", source: "Z 每日能量" },
  { text: "你今天流的每一滴汗，都会成为明天的底气。", source: "Z 每日能量" },
  { text: "不要让任何人替你定义你的人生节奏。", source: "Z 每日能量" },
  { text: "安静的坚持，最有力量。", source: "Z 每日能量" }
];

function renderDailyQuote() {
  const textEl = document.getElementById("daily-quote-text");
  const sourceEl = document.getElementById("daily-quote-source");
  const bgEl = document.getElementById("quote-bg");
  if (!textEl) return;
  const index = Math.floor(Date.now() / 86400000) % DAILY_QUOTES.length;
  const quote = DAILY_QUOTES[index];
  textEl.textContent = quote.text;
  sourceEl.textContent = quote.source;
  if (bgEl) {
    const faces = ["👻", "🐱", "🌙", "✨", "🌸", "🐾", "🌿", "⭐"];
    bgEl.textContent = faces[index % faces.length].repeat(8);
  }
}

document.querySelectorAll(".period-tab").forEach((button) => {
  button.addEventListener("click", () => {
    selectedPeriod = button.dataset.period;
    document.querySelectorAll(".period-tab").forEach((tab) => tab.classList.toggle("active", tab === button));
    renderTodos();
  });
});

document.addEventListener("click", (event) => {
  const element = event.target.closest("[data-action]");
  if (!element) return;
  const action = element.dataset.action;
  if (action === "toggle-board-task") toggleBoardTask(element.dataset.id);
  if (action === "delete-board-task") deleteBoardTask(element.dataset.id);
});

renderDailyQuote();

function getBoardCapacity(period) {
  if (period === "week") return 3;
  if (period === "month") return 10;
  if (period === "year") return 20;
  return 0;
}

function openBoardPost(id) {
  const list = state.taskBoard[selectedPeriod] || [];
  const post = list.find((item) => item.id === id);
  if (!post) return;
  const capacity = getBoardCapacity(selectedPeriod);
  const subtasks = post.subtasks || [];
  const rows = subtasks.length
    ? subtasks.map((subtask) => `
        <div class="post-subtask ${subtask.done ? "done" : ""}">
          <button class="plan-circle ${subtask.done ? "done" : ""}" data-action="toggle-board-subtask" data-id="${post.id}" data-sub="${subtask.id}"></button>
          <span>${escapeHtml(subtask.text)}</span>
          <button class="delete-btn" data-action="delete-board-subtask" data-id="${post.id}" data-sub="${subtask.id}" aria-label="删除">×</button>
        </div>
      `).join("")
    : '<div class="empty-text">这个帖子还没有每日任务</div>';
  openModal(
    "任务帖子",
    `
      <h3>${escapeHtml(post.text)}</h3>
      <div class="tag">${subtasks.length}/${capacity} 条每日任务</div>
      <div class="post-subtasks">${rows}</div>
      <div class="add-row">
        <input id="board-subtask-input" maxlength="60" placeholder="添加每日任务">
        <button class="btn" data-action="add-board-subtask" data-id="${post.id}">添加</button>
      </div>
    `
  );
}

function addBoardSubtask(id) {
  const list = state.taskBoard[selectedPeriod] || [];
  const post = list.find((item) => item.id === id);
  if (!post) return;
  const input = document.getElementById("board-subtask-input");
  const text = input.value.trim();
  if (!text) return;
  const subtasks = post.subtasks || [];
  if (subtasks.length >= getBoardCapacity(selectedPeriod)) {
    showToast(`这个帖子最多放 ${getBoardCapacity(selectedPeriod)} 条每日任务`);
    return;
  }
  subtasks.push({ id: uid("subtask"), text, done: false });
  saveState();
  openBoardPost(id);
}

function toggleBoardSubtask(id, subId) {
  const list = state.taskBoard[selectedPeriod] || [];
  const post = list.find((item) => item.id === id);
  if (!post) return;
  const subtask = (post.subtasks || []).find((item) => item.id === subId);
  if (!subtask) return;
  subtask.done = !subtask.done;
  if (subtask.done) {
    addEnergy(3);
    addFragments(1);
    showToast("每日任务完成 +3 星光能量");
  }
  saveState();
  openBoardPost(id);
}

function deleteBoardSubtask(id, subId) {
  const list = state.taskBoard[selectedPeriod] || [];
  const post = list.find((item) => item.id === id);
  if (!post) return;
  post.subtasks = (post.subtasks || []).filter((item) => item.id !== subId);
  saveState();
  openBoardPost(id);
}

document.addEventListener("click", (event) => {
  const element = event.target.closest("[data-action]");
  if (!element) return;
  const action = element.dataset.action;
  if (action === "open-board-post") openBoardPost(element.dataset.id);
  if (action === "add-board-subtask") addBoardSubtask(element.dataset.id);
  if (action === "toggle-board-subtask") toggleBoardSubtask(element.dataset.id, element.dataset.sub);
  if (action === "delete-board-subtask") deleteBoardSubtask(element.dataset.id, element.dataset.sub);
});

function getFlowerEmoji(type) {
  if (type === "sunflower") return "🌻";
  if (type === "tulip") return "🌷";
  if (type === "lotus") return "🪷";
  if (type === "daisy") return "🌼";
  return "🌹";
}

function renderJar() {
  const jarEl = document.getElementById("seed-jar");
  if (!jarEl) return;
  const progress = state.jar.currentBottleStars % 20;
  const waterEl = document.getElementById("jar-water");
  const starsEl = document.getElementById("jar-stars");
  const seedEl = document.getElementById("jar-seed");
  const flowersEl = document.getElementById("jar-flowers");
  const actionsEl = document.getElementById("bottle-actions");
  const selectEl = document.getElementById("flower-type");
  if (waterEl) waterEl.style.height = `${Math.min(100, (progress / 20) * 100)}%`;
  if (starsEl) starsEl.textContent = "?".repeat(Math.min(20, state.jar.currentBottleStars));
  if (seedEl) {
    seedEl.textContent = progress >= 15 ? "🌸" : progress >= 10 ? "🌿" : progress >= 5 ? "🌱" : "🌰";
  }
  if (flowersEl) flowersEl.textContent = state.jar.flowers.map(getFlowerEmoji).join("");
  if (actionsEl) actionsEl.hidden = state.jar.flowers.length < 10;
  if (selectEl) selectEl.value = state.jar.flowerType;
}

function storeBottle() {
  state.jar.storedBottles += 1;
  state.jar.flowers = [];
  state.jar.currentBottleStars = 0;
  saveState();
  renderAll();
  showToast("旧瓶子已放进木箱");
}

function sellBottle() {
  state.jar.soldBottles += 1;
  state.points += 500;
  state.jar.flowers = [];
  state.jar.currentBottleStars = 0;
  saveState();
  renderAll();
  showToast("旧瓶子已卖掉，+500 积分");
}

document.getElementById("focus-pause").addEventListener("click", pauseTimer);

document.getElementById("flower-type").addEventListener("change", (event) => {
  state.jar.flowerType = event.target.value;
  saveState();
  renderJar();
});

document.addEventListener("click", (event) => {
  const element = event.target.closest("[data-action]");
  if (!element) return;
  const action = element.dataset.action;
  if (action === "bottle-store") storeBottle();
  if (action === "bottle-sell") sellBottle();
});

document.addEventListener("click", (event) => {
  const element = event.target.closest("[data-action]");
  if (!element) return;
  const action = element.dataset.action;
  if (action === "checkin-project") checkinProject(element.dataset.id);
  if (action === "checkin-ideology") checkinIdeology(element.dataset.id);
  if (action === "delete-habit-project") deleteHabitProject(element.dataset.id);
});

const PAGE_GUIDES = {
  todo: {
    title: "今日待办",
    center: "今日待办",
    nodes: ["每日能量句子", "日任务纸条", "周/月/年帖子", "点圆圈完成", "可滑动切换"]
  },
  tomato: {
    title: "专注计时",
    center: "专注模式",
    nodes: ["点击开始专注", "全屏流星雨", "机器人陪伴", "头顶倒计时", "暂停后告别动画"]
  },
  checkin: {
    title: "习惯打卡",
    center: "星星打卡",
    nodes: ["添加最多 5 个项目", "每项目每天打卡", "星星落入罐子", "20 天开一朵花", "漏打会枯萎"]
  },
  finance: {
    title: "记账存钱",
    center: "小松鼠记账",
    nodes: ["记收入和支出", "查看本月结余", "坚果仓库", "预算与储蓄", "超预算心疼提醒"]
  },
  mine: {
    title: "我的养成",
    center: "幽灵猫养成",
    nodes: ["星光能量", "装扮幽灵猫", "匿名信封", "吞噬负面情绪", "做计划 / 立 Flag"]
  }
};

let guideStep = 0;
let guideMode = "guide";
let guideSteps = ["todo", "tomato", "checkin", "finance", "mine"];

function renderMindMap(pageKey) {
  const guide = PAGE_GUIDES[pageKey];
  const map = document.getElementById("mind-map");
  if (!guide || !map) return;
  const nodes = guide.nodes.map((node, index) => `<div class="mind-node n${index + 1}">${node}</div>`).join("");
  map.innerHTML = `<div class="mind-center">${guide.center}</div>${nodes}`;
}

function openGuide(pageKey, mode) {
  guideMode = mode;
  const guide = PAGE_GUIDES[pageKey] || PAGE_GUIDES.todo;
  document.getElementById("guide-page-label").textContent = "使用说明";
  document.getElementById("guide-title").textContent = guide.title;
  renderMindMap(pageKey);
  document.getElementById("guide-overlay").hidden = false;
  document.getElementById("guide-overlay").style.display = "grid";
  if (mode === "help") {
    document.getElementById("guide-step-text").style.display = "none";
    document.getElementById("guide-skip").style.display = "none";
    document.getElementById("guide-next").textContent = "知道了";
    document.getElementById("guide-arrow").style.display = "none";
    document.getElementById("guide-hand").style.display = "none";
  } else {
    document.getElementById("guide-step-text").style.display = "";
    document.getElementById("guide-skip").style.display = "";
    document.getElementById("guide-next").textContent = "下一步";
    document.getElementById("guide-arrow").style.display = "";
    document.getElementById("guide-hand").style.display = "";
  }
}

function startOnboarding() {
  document.getElementById("welcome-overlay").style.display = "none";
  guideStep = 0;
  openGuide(guideSteps[0], "guide");
  updateGuideStep();
}

function updateGuideStep() {
  const pageKey = guideSteps[guideStep];
  switchPage(pageKey);
  const guide = PAGE_GUIDES[pageKey];
  document.getElementById("guide-title").textContent = guide.title;
  renderMindMap(pageKey);
  document.getElementById("guide-step-text").textContent = `${guideStep + 1} / ${guideSteps.length}`;
}

function nextGuideStep() {
  if (guideMode === "help") {
    document.getElementById("guide-overlay").style.display = "none";
    return;
  }
  guideStep += 1;
  if (guideStep >= guideSteps.length) {
    document.getElementById("guide-overlay").style.display = "none";
    showToast("欢迎使用 Z，开始今天的自律吧！");
    return;
  }
  updateGuideStep();
}

document.getElementById("welcome-continue").addEventListener("click", startOnboarding);
document.getElementById("welcome-skip").addEventListener("click", () => {
  document.getElementById("welcome-overlay").style.display = "none";
});
document.getElementById("guide-next").addEventListener("click", nextGuideStep);
document.getElementById("guide-skip").addEventListener("click", () => {
  document.getElementById("guide-overlay").style.display = "none";
});
document.getElementById("guide-close").addEventListener("click", () => {
  document.getElementById("guide-overlay").style.display = "none";
});
document.getElementById("help-button").addEventListener("click", () => {
  const active = document.querySelector(".page.active");
  const pageKey = active ? active.id.replace("page-", "") : "todo";
  openGuide(pageKey, "help");
});

const EXPLAIN_TEXT = {
  "todo-add": "添加新任务到当前清单",
  "period-tab": "切换日/周/月/年任务清单",
  "mode-pomodoro": "切换到 25 分钟番茄专注",
  "mode-rest": "切换到 5 分钟休息",
  "timer-start": "开始专注，进入全屏流星雨场景",
  "timer-pause": "暂停计时",
  "timer-reset": "重置计时",
  "habit-save": "添加新的打卡项目，最多 5 个",
  "checkin-project": "给这个打卡项目浇水，并投入一颗星星",
  "checkin-ideology": "完成青年大学习、易班优课或团日主题学习打卡",
  "delete-habit-project": "删除这个打卡项目",
  "transaction-add": "记一笔收入或支出",
  "pet-shop-btn": "装扮幽灵小猫，需要星光能量",
  "blindbox-btn": "用积分开季节盲盒",
  "poster-btn": "生成你的自律成果海报并下载",
  "pk-start": "开始一轮好友 PK",
  "letter-open": "写一封匿名信",
  "letter-inbox": "查看收到的匿名信",
  "review-daily": "查看每日回顾表格和扇形图",
  "review-weekly": "查看每周回顾表格和扇形图",
  "review-monthly": "查看每月回顾表格和扇形图",
  "devour-open": "写下负面情绪，让幽灵吞噬并获得积分",
  "plan-open": "打开可编辑的计划页",
  "flag-open": "立下 Flag，发送人格弹幕",
  "flag-heart": "消耗 10 积分刷一颗小红心",
  "flag-rocket": "消耗 30 积分刷火箭和烟花",
  "help-button": "查看当前页面的使用说明思维导图",
  "header-account-button": "打开我的养成页查看账号",
  "install-app-btn": "查看手机安装或原生打包方式",
  "auth-submit": "登录或注册账号",
  "auth-logout": "退出当前账号",
  "welcome-continue": "进入新手引导",
  "guide-next": "查看下一步思维导图",
  "toggle-todo": "点击圆圈完成或恢复任务",
  "toggle-board-task": "点击圆圈完成或恢复任务",
  "toggle-plan": "点击圆圈完成或恢复计划任务",
  "toggle-board-subtask": "点击圆圈完成或恢复每日任务",
  "bottle-store": "把旧瓶子放入木箱",
  "bottle-sell": "卖掉旧瓶子获得 500 积分",
  "send-letter": "寄出匿名信",
  "receive-letter": "模拟收到一封匿名信",
  "send-devour": "让幽灵吞噬负面情绪，+5 积分",
  "plan-templates": "选择计划模板",
  "apply-template": "把模板应用到你的计划页",
  "add-plan-line": "在计划页增加一行",
  "send-flag": "发送 Flag 弹幕",
  "social-team": "创建自律小队，需要后端接入",
  "social-challenge": "发起 21 天挑战赛",
  "social-study": "进入云端自习室，需要实时服务"
};

let explainTimer = null;

function showExplainTip(text) {
  const tip = document.getElementById("explain-tip");
  if (!tip || !text) return;
  tip.textContent = text;
  tip.classList.add("show");
  clearTimeout(explainTimer);
  explainTimer = setTimeout(() => tip.classList.remove("show"), 3000);
}

function explainElement(element) {
  if (!element) return;
  const action = element.dataset && element.dataset.action;
  const id = element.id;
  if (action && EXPLAIN_TEXT[action]) {
    showExplainTip(EXPLAIN_TEXT[action]);
    return;
  }
  if (id && EXPLAIN_TEXT[id]) {
    showExplainTip(EXPLAIN_TEXT[id]);
    return;
  }
  if (element.dataset && element.dataset.period) {
    const map = { day: "日任务纸条", week: "周任务帖子", month: "月任务帖子", year: "年任务帖子" };
    showExplainTip(map[element.dataset.period] || "切换任务周期");
    return;
  }
  if (element.dataset && element.dataset.page) {
    const pages = { todo: "今日待办", tomato: "专注计时", checkin: "习惯打卡", finance: "记账存钱", mine: "我的养成" };
    showExplainTip(pages[element.dataset.page] || "切换页面");
    return;
  }
  if (element.title) {
    showExplainTip(element.title);
  }
}

document.addEventListener("click", (event) => {
  const element = event.target.closest("button,[data-action],.tab-item,.period-tab");
  if (element) explainElement(element);
}, true);

renderLoginStatus();
