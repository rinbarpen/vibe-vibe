"use strict";

const proposals = [
  {
    id: "UI-24", revision: "r2", title: "简化设置页的保存反馈",
    change: "将保存结果移到表单内，并保留提交失败时的输入。",
    scope: "仅调整偏好设置界面；不改变权限和服务端保存方式。",
    evidence: "演示证据：已有草图和键盘操作验收方案，尚未执行真实用户测试。",
    resume: "同意后可返回原型实现；请求调整则返回设计。此演示只保存决定，不执行实现。",
  },
  {
    id: "UI-31", revision: "r1", title: "调整任务列表的默认排序",
    change: "将最近更新的任务排在前面，保留用户主动选择的排序。",
    scope: "仅任务列表；不影响其他视图，也不变更任务记录。",
    evidence: "演示证据：暂无真人数据；需要验证高频用户的连续操作。",
    resume: "批准与前一提案无关；未决定时可继续查看其他提案。",
  },
  {
    id: "UI-12", revision: "r3", title: "恢复详情页的返回入口",
    change: "将返回队列入口置于详情标题前。",
    scope: "详情页导航。",
    evidence: "演示样本，不代表实际执行或验收。",
    resume: "只读历史条目，作为完成状态示例。",
    archived: true,
  },
];

const key = "vibe-product-ui-decisions-v1";
const byId = id => document.getElementById(id);
const queue = byId("queue");
const notice = byId("notice");
const dialog = byId("decision-dialog");
const form = byId("decision-form");
const note = byId("decision-note");
const error = byId("dialog-error");
const statusLabels = { pending: "等待决定", approve: "已同意", revise: "待调整", archived: "已归档" };
let selection = proposals[0].id;
let decisionDraft = null;

function getDecisions() {
  const entries = JSON.parse(localStorage.getItem(key) ?? "[]");
  if (!Array.isArray(entries)) throw new Error("invalid decision record");
  return entries;
}

function getDecision(entries, proposal) {
  return entries.find(entry => entry?.id === proposal.id && entry.revision === proposal.revision &&
    ["approve", "revise"].includes(entry.action) && typeof entry.note === "string");
}

function render() {
  let entries = [];
  let storageOk = true;
  try {
    entries = getDecisions();
  } catch {
    storageOk = false;
    notice.textContent = "本地记录暂不可读。可以查看提案，暂不记录决定。";
  }
  let pending = 0;
  queue.replaceChildren();
  for (const proposal of proposals) {
    const result = getDecision(entries, proposal);
    const state = proposal.archived ? "archived" : (result?.action ?? "pending");
    if (state === "pending") pending += 1;
    const current = selection === proposal.id;
    const item = document.createElement("li");
    const button = document.createElement("button");
    button.type = "button";
    button.dataset.id = proposal.id;
    button.setAttribute("aria-current", String(current));
    const label = document.createElement("span");
    label.textContent = proposal.title;
    const chip = document.createElement("span");
    chip.className = "queue-state";
    chip.textContent = `${proposal.id} · ${statusLabels[state]}`;
    button.append(label, chip);
    item.append(button);
    queue.append(item);
    button.addEventListener("click", () => {
      selection = proposal.id;
      notice.textContent = "";
      render();
      byId("review").focus();
    });
    if (!current) continue;
    byId("review-reference").textContent = `${proposal.id} / ${proposal.revision}`;
    byId("review-title").textContent = proposal.title;
    byId("review-status").textContent = statusLabels[state];
    byId("review-status").dataset.state = state;
    byId("review-change").textContent = proposal.change;
    byId("review-scope").textContent = proposal.scope;
    byId("review-evidence").textContent = proposal.evidence;
    byId("review-resume").textContent = proposal.resume;
    byId("actions").hidden = state !== "pending" || !storageOk;
    const summary = byId("decision-result");
    summary.hidden = !result;
    summary.textContent = result ? `已记录 ${result.revision} 的决定：${statusLabels[state]}${result.note ? " — " + result.note : ""}` : "";
  }
  byId("queue-summary").textContent = `${pending} 项等待决定`;
}

function showError(message) {
  error.textContent = message;
  error.hidden = false;
}

for (const button of document.querySelectorAll("[data-decision]")) {
  button.addEventListener("click", () => {
    const proposal = proposals.find(item => item.id === selection);
    const action = button.dataset.decision;
    decisionDraft = { id: proposal.id, revision: proposal.revision, action, trigger: button };
    byId("dialog-title").textContent = button.textContent;
    byId("dialog-revision").textContent = `${proposal.id} / ${proposal.revision}`;
    byId("dialog-effect").textContent = `${proposal.title}。只记录本地决定，不触发任何发布或外部操作。`;
    byId("note-label").textContent = action === "revise" ? "需要调整的内容（必填）" : "说明（选填）";
    note.value = "";
    note.setAttribute("aria-required", String(action === "revise"));
    note.removeAttribute("aria-invalid");
    error.hidden = true;
    dialog.showModal();
  });
}

byId("cancel-decision").addEventListener("click", () => dialog.close());
dialog.addEventListener("close", () => {
  const trigger = decisionDraft?.trigger;
  decisionDraft = null;
  if (trigger && !byId("actions").hidden) trigger.focus();
  else byId("review").focus();
});

form.addEventListener("submit", event => {
  event.preventDefault();
  if (!decisionDraft || !dialog.open) return;
  const { id, revision, action } = decisionDraft;
  const proposal = proposals.find(item => item.id === id && item.revision === revision && !item.archived);
  const text = note.value.trim();
  if (action === "revise" && !text) {
    showError("请说明需要调整的内容。");
    note.setAttribute("aria-invalid", "true");
    note.focus();
    return;
  }
  try {
    const entries = getDecisions();
    if (!proposal || getDecision(entries, proposal)) {
      showError("提案已变化。请取消并重新查看当前版本。");
      return;
    }
    localStorage.setItem(key, JSON.stringify([...entries, { id, revision, action, note: text }]));
  } catch {
    showError("记录未保存。请重试，或取消并检查浏览器的本地存储设置。");
    return;
  }
  dialog.close();
  render();
  notice.textContent = `${id} / ${revision} 的决定已保存在当前浏览器。`;
});

window.addEventListener("storage", event => {
  if (event.key === key || event.key === null) render();
});
render();
