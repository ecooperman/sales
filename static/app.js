// Items page: every thing being sold, and under each the people who asked, in the order they asked.

const listEl = document.getElementById("items-list");
const filterEl = document.getElementById("people-filter");
const cards = new Map(); // item id -> { summaryEl, bodyEl, buyersEl, open }

let showFilter = "all";
try {
  showFilter = localStorage.getItem("sales-people-filter") || "all";
} catch (e) {
  /* storage may be blocked: just use the default */
}
filterEl.value = showFilter;
filterEl.addEventListener("change", () => {
  showFilter = filterEl.value;
  try {
    localStorage.setItem("sales-people-filter", showFilter);
  } catch (e) {
    /* ignore */
  }
  cards.forEach((card, id) => card.open && loadBuyers(id));
});

// --- the item list ----------------------------------------------------------

async function loadItems() {
  const items = await Global.withLoading(listEl, api(`${API}/items`));
  document.getElementById("item-count").textContent = items.length ? `${items.length} item${items.length === 1 ? "" : "s"}` : "";
  const wasOpen = new Set([...cards].filter(([, c]) => c.open).map(([id]) => id));
  listEl.replaceChildren();
  cards.clear();
  if (!items.length) {
    listEl.append(Global.el("p", { class: "empty" }, ["Nothing yet. Add an item, or load your Marketplace chats."]));
  }
  items.forEach((item) => listEl.append(buildItemCard(item, wasOpen.has(item.id))));
  Global.iconifyButtons && Global.iconifyButtons(document.body);
}

function summaryLine(item) {
  const bits = [`${item.total} asked`];
  if (item.interested) bits.push(`${item.interested} interested`);
  if (item.waiting) bits.push(`${item.waiting} waiting`);
  if (item.scheduled) bits.push(`${item.scheduled} scheduled`);
  if (item.best_offer != null) bits.push(`best offer ${money(item.best_offer)}`);
  return bits.join(" · ");
}

function buildItemCard(item, startOpen) {
  const title = Global.el("span", { class: "item-title" }, [item.title]);
  const price = Global.el("span", { class: "item-price" }, [money(item.asking_price)]);
  const status = Global.el("span", { class: `status-pill item-${item.status}` }, [ITEM_STATUS_LABELS[item.status] || item.status]);
  const counts = Global.el("span", { class: "item-counts" }, [summaryLine(item)]);
  const header = Global.el("button", { type: "button", class: "item-header", "aria-expanded": "false", "data-tour": "item-header" }, [
    Global.el("span", { class: "item-header-main" }, [title, price, status]),
    counts,
  ]);
  const body = Global.el("div", { class: "item-body hidden" });
  const card = Global.el("div", { class: `item-card item-card-${item.status}` }, [header, body]);
  const state = { summaryEl: counts, bodyEl: body, buyersEl: null, open: false, item };
  cards.set(item.id, state);

  const toggle = () => {
    state.open = !state.open;
    body.classList.toggle("hidden", !state.open);
    header.setAttribute("aria-expanded", String(state.open));
    if (state.open && !state.buyersEl) buildBody(item, state);
    if (state.open) loadBuyers(item.id);
  };
  header.addEventListener("click", toggle);
  if (startOpen) toggle();
  return card;
}

function buildBody(item, state) {
  const itemStatus = statusSelect(ITEM_STATUS_LABELS, item.status, async (value) => {
    await api(`${API}/items/${item.id}`, "PATCH", { status: value });
    loadItems();
  }, "Item status");
  itemStatus.setAttribute("data-tour", "item-status");
  const toolbar = Global.el("div", { class: "item-toolbar" }, [
    itemStatus,
    Global.el("button", { type: "button", class: "secondary-btn", onclick: () => editItem(item, state) }, ["Edit"]),
  ]);
  if (item.listing_url) {
    toolbar.append(Global.el("a", { href: item.listing_url, target: "_blank", rel: "noopener", class: "chat-link" }, ["Listing"]));
  }
  const buyers = Global.el("ol", { class: "buyers", "data-tour": "buyers" });
  state.buyersEl = buyers;
  const addForm = buildAddBuyer(item);
  state.bodyEl.append(toolbar, buyers, addForm);
  if (item.notes) state.bodyEl.prepend(Global.el("p", { class: "item-notes" }, [item.notes]));
}

function editItem(item, state) {
  const title = Global.el("input", { type: "text", value: item.title, required: "required" });
  const price = Global.el("input", { type: "number", min: "0", step: "1", value: item.asking_price == null ? "" : item.asking_price });
  const url = Global.el("input", { type: "url", value: item.listing_url || "", placeholder: "https://www.facebook.com/marketplace/item/..." });
  const notes = Global.el("textarea", { rows: "2" }, [item.notes || ""]);
  const form = Global.el("form", { class: "add-card" }, [
    field("What is it", title),
    field("Asking price ($, blank for free)", price),
    field("Listing link", url),
    field("Notes", notes),
    Global.el("div", { class: "item-actions" }, [
      Global.el("button", { type: "submit", class: "save-btn" }, ["Save"]),
      Global.el("button", { type: "button", class: "cancel-btn", onclick: () => form.remove() }, ["Cancel"]),
      Global.el("button", { type: "button", class: "danger-btn", onclick: async () => {
        if (!confirm(`Delete "${item.title}" and everyone who asked about it?`)) return;
        await api(`${API}/items/${item.id}`, "DELETE");
        loadItems();
      } }, ["Delete"]),
    ]),
  ]);
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await api(`${API}/items/${item.id}`, "PATCH", {
        title: title.value.trim(),
        asking_price: price.value === "" ? null : Number(price.value),
        listing_url: url.value.trim() || null,
        notes: notes.value.trim() || null,
      });
      loadItems();
    } catch (err) {
      Global.showMessage(err.message, "error");
    }
  });
  state.bodyEl.prepend(form);
  Global.iconifyButtons && Global.iconifyButtons(form);
  title.focus();
}

// --- the people who asked ------------------------------------------------------

async function loadBuyers(itemId) {
  const state = cards.get(itemId);
  if (!state || !state.buyersEl) return;
  const people = await Global.withLoading(state.buyersEl, api(`${API}/items/${itemId}/inquiries`));
  state.buyersEl.replaceChildren();
  const shown = showFilter === "open" ? people.filter((p) => IN_LINE.includes(p.status)) : people;
  if (!shown.length) {
    state.buyersEl.append(Global.el("li", { class: "empty" }, [people.length ? "Nobody left in line." : "Nobody has asked yet."]));
  }
  shown.forEach((p) => state.buyersEl.append(buildBuyer(p, state.item)));
  Global.iconifyButtons && Global.iconifyButtons(state.buyersEl);
}

async function changeBuyer(person, itemId, changes) {
  try {
    await api(`${API}/inquiries/${person.id}`, "PATCH", changes);
  } catch (err) {
    Global.showMessage(err.message, "error");
  }
  await refreshSummary();
  loadBuyers(itemId);
}

// Re-reads the counts on every card without closing any (only the buyers of open cards are reloaded by callers).
async function refreshSummary() {
  const items = await api(`${API}/items`);
  items.forEach((item) => {
    const state = cards.get(item.id);
    if (state) {
      state.item = item;
      state.summaryEl.textContent = summaryLine(item);
    }
  });
}

function buildBuyer(p, item) {
  const when = Global.el("span", { class: "buyer-when" }, [`asked ${formatWhen(p.first_asked_at)}`]);
  const badges = Global.el("span", { class: "buyer-badges" });
  if (p.replied) badges.append(Global.el("span", { class: "badge" }, ["you replied"]));
  else badges.append(Global.el("span", { class: "badge badge-warn" }, ["no reply yet"]));
  if (p.offer != null) {
    const below = item.asking_price != null && p.offer < item.asking_price;
    badges.append(Global.el("span", { class: `badge ${below ? "badge-offer-low" : "badge-offer"}` }, [`offers ${money(p.offer)}`]));
  }
  if (p.buyer_rating != null) {
    const count = p.buyer_rating_count;
    badges.append(Global.el("span", {
      class: "badge badge-rating",
      title: `Their Facebook rating: ${p.buyer_rating} out of 5` + (count != null ? ` from ${count} rating${count === 1 ? "" : "s"}` : ""),
    }, [`★ ${p.buyer_rating.toFixed(1)}` + (count != null ? ` (${count})` : "")]));
  }
  if (p.pickup_at) {
    badges.append(Global.el("span", { class: "badge badge-pickup" }, [`pickup ${formatWhen(p.pickup_at)}${p.pickup_place ? " · " + p.pickup_place : ""}`]));
  }
  const name = Global.el("strong", { class: "buyer-name" }, [p.buyer_name]);
  const top = Global.el("div", { class: "buyer-top" }, [Global.el("span", { class: "buyer-pos" }, [`#${p.position}`]), name, when]);

  const statusBox = statusSelect(STATUS_LABELS, p.status, (value) => changeBuyer(p, item.id, { status: value }), `Status of ${p.buyer_name}`);
  statusBox.setAttribute("data-tour", "buyer-status");
  const actions = Global.el("div", { class: "buyer-actions" }, [statusBox]);
  if (p.chat_url) {
    const link = chatLink(p.chat_url);
    link.setAttribute("data-tour", "buyer-chat");
    actions.append(link);
  }
  const li = Global.el("li", { class: `buyer buyer-${p.status}`, "data-tour": "buyer" }, [top, badges, actions]);
  if (p.note) li.append(Global.el("p", { class: "buyer-note" }, [p.note]));
  const edit = Global.el("button", { type: "button", class: "secondary-btn", "data-tour": "buyer-edit", onclick: () => openBuyerEditor(li, p, item) }, ["Edit"]);
  actions.append(edit);
  return li;
}

function openBuyerEditor(li, p, item) {
  if (li.querySelector("form")) return;
  const name = Global.el("input", { type: "text", value: p.buyer_name, required: "required" });
  const asked = Global.el("input", { type: "datetime-local", value: toInputValue(p.first_asked_at), required: "required" });
  const offer = Global.el("input", { type: "number", min: "0", step: "1", value: p.offer == null ? "" : p.offer, "data-tour": "buyer-offer" });
  const replied = Global.el("input", { type: "checkbox", "data-tour": "buyer-replied", ...(p.replied ? { checked: "checked" } : {}) });
  const pickup = Global.el("input", { type: "datetime-local", value: toInputValue(p.pickup_at), "data-tour": "buyer-pickup" });
  const place = Global.el("input", { type: "text", value: p.pickup_place || "", placeholder: "e.g. Center on Halsted", "data-tour": "buyer-place" });
  const chat = Global.el("input", { type: "url", value: p.chat_url || "", placeholder: "link that opens the chat" });
  const note = Global.el("textarea", { rows: "2", "data-tour": "buyer-note" }, [p.note || ""]);
  const form = Global.el("form", { class: "add-card buyer-edit" }, [
    field("Name", name),
    field("First asked", asked),
    field("Offer ($, blank if they did not offer)", offer),
    Global.el("div", { class: "field check-field" }, [Global.el("label", {}, [replied, " You have replied to them"])]),
    field("Pickup time", pickup),
    field("Pickup place", place),
    field("Chat link", chat),
    field("Note", note),
    Global.el("div", { class: "item-actions" }, [
      Global.el("button", { type: "submit", class: "save-btn", "data-tour": "buyer-save" }, ["Save"]),
      Global.el("button", { type: "button", class: "cancel-btn", "data-tour": "buyer-cancel", onclick: () => form.remove() }, ["Cancel"]),
      Global.el("button", { type: "button", class: "danger-btn", onclick: async () => {
        if (!confirm(`Remove ${p.buyer_name} from the list?`)) return;
        await api(`${API}/inquiries/${p.id}`, "DELETE");
        await refreshSummary();
        loadBuyers(item.id);
      } }, ["Delete"]),
    ]),
  ]);
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const changes = {
      buyer_name: name.value.trim(),
      first_asked_at: fromInputValue(asked.value),
      offer: offer.value === "" ? null : Number(offer.value),
      replied: replied.checked,
      pickup_at: fromInputValue(pickup.value),
      pickup_place: place.value.trim() || null,
      chat_url: chat.value.trim() || null,
      note: note.value.trim() || null,
    };
    changeBuyer(p, item.id, changes);
  });
  li.append(form);
  Global.iconifyButtons && Global.iconifyButtons(form);
  name.focus();
}

function buildAddBuyer(item) {
  const toggle = Global.el("button", { type: "button", class: "add-toggle", "data-tour": "add-person" }, ["Add person"]);
  const name = Global.el("input", { type: "text", required: "required", placeholder: "Who asked" });
  const asked = Global.el("input", { type: "datetime-local", required: "required" });
  const offer = Global.el("input", { type: "number", min: "0", step: "1", placeholder: "only if they offered" });
  const form = Global.el("form", { class: "add-card hidden" }, [
    field("Name", name),
    field("First asked", asked),
    field("Offer ($)", offer),
    Global.el("div", { class: "item-actions" }, [
      Global.el("button", { type: "submit", class: "save-btn" }, ["Add person"]),
      Global.el("button", { type: "button", class: "cancel-btn", onclick: () => { form.classList.add("hidden"); toggle.classList.remove("hidden"); } }, ["Cancel"]),
    ]),
  ]);
  toggle.addEventListener("click", () => {
    const now = new Date();
    now.setMinutes(now.getMinutes() - now.getTimezoneOffset());
    asked.value = now.toISOString().slice(0, 16);
    form.classList.remove("hidden");
    toggle.classList.add("hidden");
    name.focus();
  });
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await api(`${API}/items/${item.id}/inquiries`, "POST", {
        buyer_name: name.value.trim(),
        first_asked_at: fromInputValue(asked.value),
        offer: offer.value === "" ? null : Number(offer.value),
      });
      form.reset();
      form.classList.add("hidden");
      toggle.classList.remove("hidden");
      await refreshSummary();
      loadBuyers(item.id);
    } catch (err) {
      Global.showMessage(err.message, "error");
    }
  });
  return Global.el("div", {}, [toggle, form]);
}

// --- adding an item -------------------------------------------------------------

const addToggle = document.getElementById("show-add-item");
const addForm = document.getElementById("new-item-form");
addToggle.addEventListener("click", () => {
  addForm.classList.remove("hidden");
  addToggle.classList.add("hidden");
  document.getElementById("new-title").focus();
});
document.getElementById("cancel-add-item").addEventListener("click", () => {
  addForm.classList.add("hidden");
  addToggle.classList.remove("hidden");
});
addForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const price = document.getElementById("new-price").value;
  try {
    await api(`${API}/items`, "POST", {
      title: document.getElementById("new-title").value.trim(),
      asking_price: price === "" ? null : Number(price),
    });
    addForm.reset();
    addForm.classList.add("hidden");
    addToggle.classList.remove("hidden");
    loadItems();
  } catch (err) {
    Global.showMessage(err.message, "error");
  }
});

// "How this app works": open the first time, and remembered as closed once you close it (in this browser only; it works without storage).
(() => {
  const card = document.getElementById("how-it-works");
  const KEY = "sales-how-it-works-closed";
  if (!card) return;
  try {
    if (localStorage.getItem(KEY) === "1") card.open = false;
  } catch (err) {
    /* storage blocked: stays open */
  }
  card.addEventListener("toggle", () => {
    try {
      if (card.open) localStorage.removeItem(KEY);
      else localStorage.setItem(KEY, "1");
    } catch (err) {
      /* storage blocked: not remembered */
    }
  });
})();

loadItems().catch((err) => Global.showMessage(err.message, "error"));
Global.iconifyButtons && Global.iconifyButtons(document.body);
