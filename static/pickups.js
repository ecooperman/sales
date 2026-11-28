// Pickups page: everyone with a pickup time, soonest first, grouped by day.

const pickupsEl = document.getElementById("pickups-list");

function dayHeading(iso) {
  const d = new Date(iso);
  const today = new Date();
  const start = (x) => new Date(x.getFullYear(), x.getMonth(), x.getDate()).getTime();
  const diff = Math.round((start(d) - start(today)) / 86400000);
  const label = d.toLocaleDateString(undefined, { weekday: "long", month: "long", day: "numeric" });
  if (diff === 0) return `Today · ${label}`;
  if (diff === 1) return `Tomorrow · ${label}`;
  if (diff === -1) return `Yesterday · ${label}`;
  return label;
}

async function setStatus(person, status) {
  try {
    await api(`${API}/inquiries/${person.id}`, "PATCH", { status });
  } catch (err) {
    Global.showMessage(err.message, "error");
  }
  loadPickups();
}

function pickupRow(p) {
  const time = new Date(p.pickup_at).toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" });
  const price = p.offer != null ? `offered ${money(p.offer)} (asking ${money(p.item_price)})` : money(p.item_price);
  const row = Global.el("li", { class: `buyer buyer-${p.status}` }, [
    Global.el("div", { class: "buyer-top" }, [
      Global.el("span", { class: "buyer-pos" }, [time]),
      Global.el("strong", { class: "buyer-name" }, [p.buyer_name]),
      Global.el("span", { class: "buyer-when" }, [p.item_title]),
    ]),
    Global.el("div", { class: "buyer-badges" }, [
      Global.el("span", { class: "badge" }, [price]),
      ...(p.pickup_place ? [Global.el("span", { class: "badge badge-pickup" }, [p.pickup_place])] : []),
      ...(p.status === "no_show" ? [Global.el("span", { class: "badge badge-warn" }, ["no-show"])] : []),
    ]),
  ]);
  const actions = Global.el("div", { class: "buyer-actions" }, [
    Global.el("button", { type: "button", class: "save-btn", onclick: () => setStatus(p, "picked_up") }, ["Picked up"]),
    Global.el("button", { type: "button", class: "secondary-btn", onclick: () => setStatus(p, "no_show") }, ["No-show"]),
    Global.el("button", { type: "button", class: "secondary-btn", onclick: () => setStatus(p, "waiting") }, ["Back in line"]),
  ]);
  if (p.chat_url) actions.append(Global.el("a", { href: p.chat_url, target: "_blank", rel: "noopener", class: "chat-link" }, ["Open chat"]));
  row.append(actions);
  if (p.note) row.append(Global.el("p", { class: "buyer-note" }, [p.note]));
  return row;
}

async function loadPickups() {
  const rows = await Global.withLoading(pickupsEl, api(`${API}/schedule`));
  document.getElementById("pickup-count").textContent = rows.length ? `${rows.length} pickup${rows.length === 1 ? "" : "s"}` : "";
  pickupsEl.replaceChildren();
  if (!rows.length) {
    pickupsEl.append(Global.el("p", { class: "empty" }, ["No pickups scheduled. Give someone a pickup time on the Items page."]));
    return;
  }
  let lastDay = null;
  let list = null;
  rows.forEach((p) => {
    const day = new Date(p.pickup_at).toDateString();
    if (day !== lastDay) {
      pickupsEl.append(Global.el("h3", { class: "day-heading" }, [dayHeading(p.pickup_at)]));
      list = Global.el("ol", { class: "buyers" });
      pickupsEl.append(list);
      lastDay = day;
    }
    list.append(pickupRow(p));
  });
  Global.iconifyButtons && Global.iconifyButtons(pickupsEl);
}

loadPickups().catch((err) => Global.showMessage(err.message, "error"));
