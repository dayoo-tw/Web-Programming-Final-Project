const state = {
  consultants: [],
  currentUser: null,
};

const currency = new Intl.NumberFormat("zh-TW", {
  style: "currency",
  currency: "TWD",
  maximumFractionDigits: 0,
});

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const payload = await response.json();
  if (!response.ok) {
    throw new Error(payload.error || "系統暫時無法完成請求");
  }
  return payload;
}

function setCurrentUser(user) {
  state.currentUser = user;
  const workspacePanel = document.querySelector("#workspacePanel");
  const workspaceTitle = document.querySelector("#workspaceTitle");
  const workspaceDescription = document.querySelector("#workspaceDescription");
  const workspaceLink = document.querySelector("#workspaceLink");

  if (user) {
    localStorage.setItem("consultlink_user", JSON.stringify(user));
    document.body.className = `role-${user.role}`;
    document.querySelector("#sessionLabel").textContent = `${user.name}｜${roleLabel(user.role)}`;
    document.querySelector("#logoutButton").hidden = false;
    workspacePanel.hidden = false;

    if (user.role === "client") {
      document.querySelector("#bookingClientEmail").value = user.email;
      workspaceTitle.textContent = "開始尋找顧問";
      workspaceDescription.textContent = "描述你的需求、比較顧問專長，並完成諮詢預約。";
      workspaceLink.href = "#match";
      workspaceLink.textContent = "開始智慧配對";
    }

    if (user.role === "consultant") {
      workspaceTitle.textContent = "管理你的諮詢服務";
      workspaceDescription.textContent = "查看預約、掌握服務排程與目前收益。";
      workspaceLink.href = "#consultant";
      workspaceLink.textContent = "前往顧問後台";
    }

    if (user.role === "admin") {
      workspaceTitle.textContent = "管理平台營運";
      workspaceDescription.textContent = "查看預約、使用者、通知排程與平台搜尋資料。";
      workspaceLink.href = "#admin";
      workspaceLink.textContent = "前往管理後台";
    }
  } else {
    localStorage.removeItem("consultlink_user");
    document.body.className = "role-guest";
    document.querySelector("#sessionLabel").textContent = "尚未登入";
    document.querySelector("#logoutButton").hidden = true;
    workspacePanel.hidden = true;
  }
}

function renderConsultantCard(consultant) {
  const template = document.querySelector("#consultantCardTemplate");
  const node = template.content.firstElementChild.cloneNode(true);
  node.querySelector("h3").textContent = consultant.name;
  node.querySelector(".rating").textContent = `★ ${consultant.rating}`;
  node.querySelector(".title").textContent = consultant.title;
  node.querySelector(".bio").textContent = consultant.bio;
  node.querySelector(".rate").textContent = `${currency.format(consultant.hourly_rate)} / hr`;

  const tags = consultant.expertise.split(",").slice(0, 4);
  node.querySelector(".tags").replaceChildren(
    ...tags.map((tag) => {
      const span = document.createElement("span");
      span.className = "tag";
      span.textContent = tag;
      return span;
    }),
  );

  node.querySelector("a").addEventListener("click", () => {
    document.querySelector("#bookingConsultant").value = consultant.id;
  });

  return node;
}

function fillConsultantSelects() {
  const options = state.consultants.map((consultant) => {
    const option = document.createElement("option");
    option.value = consultant.id;
    option.textContent = `${consultant.name}｜${consultant.category}`;
    return option;
  });

  const bookingSelect = document.querySelector("#bookingConsultant");
  const dashboardSelect = document.querySelector("#dashboardConsultant");
  bookingSelect.replaceChildren(...options.map((option) => option.cloneNode(true)));
  dashboardSelect.replaceChildren(...options.map((option) => option.cloneNode(true)));
}

async function loadConsultants(params = {}) {
  const query = new URLSearchParams(params);
  const payload = await api(`/api/consultants?${query}`);
  state.consultants = payload.consultants;
  fillConsultantSelects();
  document.querySelector("#consultantGrid").replaceChildren(
    ...state.consultants.map(renderConsultantCard),
  );
  if (state.consultants[0]) {
    await loadConsultantDashboard(state.consultants[0].id);
  }
}

function renderMatches(matches) {
  if (!matches.length) {
    document.querySelector("#matchResults").replaceChildren(row("暫無推薦結果", "請補充產業、預算或想解決的問題。"));
    return;
  }

  const cards = matches.map((match) => {
    const card = document.createElement("article");
    card.className = "match-card system-panel";
    card.innerHTML = `
      <header>
        <span class="score">${match.match_score}%</span>
        <div>
          <h3>${match.name}</h3>
          <p>${match.title}</p>
        </div>
      </header>
      <p>${match.bio}</p>
      <p><strong>推薦原因：</strong>${match.match_reason}</p>
      <p><strong>費率：</strong>${currency.format(match.hourly_rate)} / hr</p>
    `;
    return card;
  });
  document.querySelector("#matchResults").replaceChildren(...cards);
}

async function loadAdminStats() {
  const stats = await api("/api/admin/stats");
  document.querySelector("#metricUsers").textContent = stats.users_count;
  document.querySelector("#metricConsultants").textContent = stats.consultants_count;
  document.querySelector("#metricBookings").textContent = stats.bookings_count;
  document.querySelector("#metricRevenue").textContent = currency.format(stats.paid_revenue);

  document.querySelector("#recentBookings").replaceChildren(
    ...stats.recent_bookings.map((booking) => row(
      booking.topic,
      `${booking.client_name} → ${booking.consultant_name}｜${currency.format(booking.amount)}｜${booking.booking_status}`,
    )),
  );
}

async function loadUsers() {
  const payload = await api("/api/admin/users");
  document.querySelector("#userList").replaceChildren(
    ...payload.users.map((user) => row(
      `${user.name}（${roleLabel(user.role)}）`,
      `${user.email}｜${user.status}`,
    )),
  );
}

async function loadEmailJobs() {
  const payload = await api("/api/admin/email-jobs");
  document.querySelector("#emailJobs").replaceChildren(
    ...payload.email_jobs.map((job) => row(
      job.subject,
      `${job.recipient_email}｜${job.scheduled_for}｜${job.status}`,
    )),
  );
}

async function loadConsultantDashboard(id) {
  const payload = await api(`/api/consultant-dashboard/${id}`);
  const { profile, bookings, paid_revenue: paidRevenue } = payload;

  const summary = document.createElement("article");
  summary.className = "metric-card";
  summary.innerHTML = `
    <h3>${profile.name}</h3>
    <p>${profile.title}</p>
    <strong>${currency.format(paidRevenue)}</strong>
    <span>目前預約總額</span>
    <p>評分 ${profile.rating}｜完成 ${profile.completed_cases} 件｜${currency.format(profile.hourly_rate)} / hr</p>
  `;

  const list = document.createElement("div");
  list.className = "table-list";
  list.replaceChildren(
    ...bookings.map((booking) => row(
      booking.topic,
      `${booking.client_name}｜${booking.scheduled_at}｜${booking.duration_minutes} 分鐘｜${booking.booking_status}`,
    )),
  );

  document.querySelector("#consultantDashboard").replaceChildren(summary, list);
}

function row(title, description) {
  const element = document.createElement("div");
  element.className = "list-row";
  element.innerHTML = `<strong>${title}</strong><small>${description}</small>`;
  return element;
}

function roleLabel(role) {
  return {
    client: "客戶",
    consultant: "顧問",
    admin: "管理員",
  }[role] || role;
}

function bindForms() {
  document.querySelector("#loginForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const payload = Object.fromEntries(form.entries());
    try {
      const result = await api("/api/login", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      setCurrentUser(result.user);
      document.querySelector("#loginMessage").textContent =
        `登入成功：${result.user.name}（${roleLabel(result.user.role)}）`;
      const target = {
        client: "#match",
        consultant: "#consultant",
        admin: "#admin",
      }[result.user.role];
      if (target) {
        window.location.hash = target;
      }
    } catch (error) {
      setCurrentUser(null);
      document.querySelector("#loginMessage").textContent = error.message;
    }
  });

  document.querySelector("#logoutButton").addEventListener("click", () => {
    setCurrentUser(null);
    document.querySelector("#loginMessage").textContent = "已登出";
  });

  document.querySelector("#matchForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const need = document.querySelector("#needInput").value.trim();
    const message = document.querySelector("#matchMessage");
    const button = event.currentTarget.querySelector("button[type='submit']");

    if (!need) {
      message.textContent = "請先輸入你的諮詢需求。";
      document.querySelector("#needInput").focus();
      return;
    }

    message.textContent = "正在為你尋找合適顧問...";
    button.disabled = true;
    button.textContent = "配對中";

    try {
      const payload = await api("/api/ai-match", {
        method: "POST",
        body: JSON.stringify({ need }),
      });
      renderMatches(payload.matches);
      message.textContent = `已找到 ${payload.matches.length} 位推薦顧問。`;
      document.querySelector("#matchResults").scrollIntoView({ behavior: "smooth", block: "nearest" });
    } catch (error) {
      message.textContent = error.message;
      document.querySelector("#matchResults").replaceChildren(row("無法取得推薦", "請稍後再試，或改用顧問搜尋。"));
    } finally {
      button.disabled = false;
      button.textContent = "取得推薦";
    }
  });

  document.querySelector("#filterForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    await loadConsultants({
      q: document.querySelector("#keywordInput").value,
      category: document.querySelector("#categoryInput").value,
    });
  });

  document.querySelector("#bookingForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const payload = Object.fromEntries(form.entries());
    if (state.currentUser?.role === "client") {
      payload.client_email = state.currentUser.email;
    }
    payload.consultant_id = Number(payload.consultant_id);
    payload.duration_minutes = Number(payload.duration_minutes);
    payload.scheduled_at = payload.scheduled_at.replace("T", " ");

    const result = await api("/api/bookings", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    document.querySelector("#bookingMessage").textContent =
      `預約 #${result.booking_id} 已確認，付款金額 ${currency.format(result.amount)}。`;
    await Promise.all([loadAdminStats(), loadEmailJobs(), loadConsultantDashboard(payload.consultant_id)]);
  });

  document.querySelector("#dashboardConsultant").addEventListener("change", (event) => {
    loadConsultantDashboard(event.target.value);
  });

  document.querySelector("#globalSearchForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const query = document.querySelector("#globalSearchInput").value;
    const payload = await api(`/api/search?q=${encodeURIComponent(query)}`);
    const results = payload.results.length
      ? payload.results.map((item) => row(`${item.type}｜${item.title}`, item.description))
      : [row("沒有符合資料", "請嘗試其他關鍵字")];
    document.querySelector("#searchResults").replaceChildren(...results);
  });

}

async function boot() {
  const savedUser = localStorage.getItem("consultlink_user");
  setCurrentUser(savedUser ? JSON.parse(savedUser) : null);
  bindForms();
  await Promise.all([loadConsultants(), loadAdminStats(), loadUsers(), loadEmailJobs()]);
  document.querySelector("#matchForm").dispatchEvent(new Event("submit", { cancelable: true }));
}

boot().catch((error) => {
  console.error(error);
  document.body.insertAdjacentHTML(
    "afterbegin",
    `<div style="padding:12px;background:#fee;color:#7f1d1d">系統載入失敗：${error.message}</div>`,
  );
});
