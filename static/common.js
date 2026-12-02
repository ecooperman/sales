// Small helpers both pages share.
const API = "/api";

const STATUS_LABELS = {
  waiting: "Waiting",
  interested: "Interested",
  scheduled: "Scheduled",
  picked_up: "Picked up",
  passed: "Passed",
  no_show: "No-show",
};
// "Still in line": everyone not yet settled one way or the other (the Show filter on the Items page).
const IN_LINE = ["waiting", "interested", "scheduled"];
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

// The "Open chat" link. A chat is saved as a facebook.com address, which on an iPhone opens inside the in-app browser sheet that
// this app's own links open in, not in the Messenger app. fb-messenger://user-thread/<id> goes straight to the app (tried on an
// iPhone 2026-11-29; the other forms either stayed in the sheet or went through the Facebook app first). Computers keep the web
// address, since that scheme means nothing there. An address that is not a Facebook chat is left as it is.
function isTouchApple() {
  return /iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
}
function chatHref(url) {
  const m = isTouchApple() && /\/messages\/t\/(\d+)/.exec(url || "");
  return m ? `fb-messenger://user-thread/${m[1]}` : url;
}
function chatLink(url) {
  const href = chatHref(url);
  const attrs = { href, class: "chat-link" };
  if (href === url) Object.assign(attrs, { target: "_blank", rel: "noopener" }); // the app link needs no new window
  return Global.el("a", attrs, ["Open chat"]);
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
