// Small helpers both pages share.
const API = "/api";

const STATUS_LABELS = {
  waiting: "Waiting",
  scheduled: "Scheduled",
  picked_up: "Picked up",
  passed: "Passed",
  no_show: "No-show",
};
const ITEM_STATUS_LABELS = { active: "Active", pending: "Pending", sold: "Sold", gone: "Gone" };

// "Sat Nov 21 - 6:08 PM" from a local ISO time like 2026-11-21T18:08:00 (Facebook's times are local, with no zone).
function formatWhen(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  const day = d.toLocaleDateString(undefined, { weekday: "short", month: "short", day: "numeric" });
  const time = d.toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" });
  return `${day} · ${time}`;
}

// What <input type="datetime-local"> wants and gives: "2026-11-21T18:08" (no seconds, no zone).
function toInputValue(iso) {
  return iso ? iso.slice(0, 16) : "";
}
function fromInputValue(value) {
  return value ? value + ":00" : null;
}

function money(n) {
  return n == null ? "free" : `$${n}`;
}

function option(value, label, selected) {
  return Global.el("option", { value, ...(selected ? { selected: "selected" } : {}) }, [label]);
}

function statusSelect(labels, current, onChange, ariaLabel) {
  const select = Global.el("select", { "aria-label": ariaLabel }, Object.entries(labels).map(([v, l]) => option(v, l, v === current)));
  select.addEventListener("change", () => onChange(select.value));
  return select;
}

function field(labelText, input) {
  return Global.el("div", { class: "field" }, [Global.el("label", {}, [labelText]), input]);
}

async function api(url, method, body) {
  return Global.fetchJSON(url, {
    method: method || "GET",
    headers: body === undefined ? {} : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
}
