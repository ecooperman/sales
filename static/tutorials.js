// Sales' tutorials, as data for the shared Tutorials wrapper (shared-assets/tutorial.js). A step points at a data-tour attribute (never a
// styling class), so restyling the page does not break a tutorial; tests/test_tutorials.py checks every target exists in the page.
//
// No tutorial saves, deletes or sends anything: the wrapper blocks every form submit while one runs, and the steps that sit in front
// of a saving button are "lookOnly" and say what pressing it would do. Every page of the app loads this file, so a tutorial can cross
// pages: each script says the page it starts on (`page: "/"`), and a step with `page:` (written before its `target`) moves it there.

const tourOpenAddForm = () => {
  const form = document.getElementById("new-item-form");
  if (form && form.classList.contains("hidden")) document.getElementById("show-add-item").click(); // just shows the form
};

// Puts the "Add item" form back as it was before the tutorial: emptied and closed.
const tourCloseAddForm = () => {
  const form = document.getElementById("new-item-form");
  if (!form) return;
  form.reset();
  form.classList.add("hidden");
  document.getElementById("show-add-item").classList.remove("hidden");
};

// A card is "open" when its header says so; the tutorial opens or closes it by pressing the header, exactly as a person would.
const tourFirstHeader = () => document.querySelector('[data-tour="item-header"]');
const tourCloseFirstItem = () => {
  const header = tourFirstHeader();
  if (header && header.getAttribute("aria-expanded") === "true") header.click();
};
const tourOpenFirstItem = () => {
  const header = tourFirstHeader();
  if (header && header.getAttribute("aria-expanded") !== "true") header.click();
};

// The people under an item arrive after the card opens; give them a moment so the caption does not point at a spinner.
const tourWhenBuyersLoaded = async () => {
  for (let i = 0; i < 30; i += 1) {
    const list = document.querySelector('[data-tour="buyers"]');
    if (list && !list.classList.contains("is-loading")) return;
    await new Promise((resolve) => setTimeout(resolve, 100));
  }
};

// The "How this app works" card remembers when you close it; a tutorial that has to show it open puts it back the way it found it.
let tourHowCardWasOpen = null;
const tourOpenHowCard = () => {
  const card = document.querySelector('[data-tour="how-it-works"]');
  if (!card) return;
  if (tourHowCardWasOpen === null) tourHowCardWasOpen = card.open;
  card.open = true;
};
const tourRestoreHowCard = () => {
  const card = document.querySelector('[data-tour="how-it-works"]');
  if (card && tourHowCardWasOpen !== null) card.open = tourHowCardWasOpen;
  tourHowCardWasOpen = null;
};

// The first person's "Edit" form: opened the way a person opens it, and closed (nothing saved) when the tutorial ends or goes back.
const tourOpenFirstEditor = async () => {
  tourOpenFirstItem();
  await tourWhenBuyersLoaded();
  if (document.querySelector('[data-tour="buyer-save"]')) return;
  const edit = document.querySelector('[data-tour="buyer-edit"]');
  if (edit) edit.click(); // only shows the form
};
const tourCloseEditors = () => {
  document.querySelectorAll('[data-tour="buyer-cancel"]').forEach((button) => button.click()); // Cancel only removes the form
};
const tourHasAnItem = () => Boolean(document.querySelector('[data-tour="item-header"]'));

Tutorials.register([
  {
    id: "around",
    page: "/",
    title: "Find your way around",
    summary: "A two-minute look at the page. Points at things only; changes nothing.",
    after: () => tourRestoreHowCard(),
    steps: [
      {
        target: '[data-tour="page-header"]',
        text: "This is Sales. It keeps what you are selling, who asked about each thing first, and any offers.",
        lookOnly: true,
      },
      {
        target: '[data-tour="how-it-works"]',
        text: "This card is the short version of how the app works, with the link to set up the Chrome extension and to send feedback. Close it by pressing its heading once you know it: it stays closed on this device.",
        before: tourOpenHowCard,
        lookOnly: true,
        missing: "The \"How this app works\" card is not on the page.",
      },
      {
        target: '[data-tour="add-item"]',
        text: "Add item is where a new thing you are selling starts. (Messages loaded by the Marketplace Sync extension create their items for you.)",
        lookOnly: true,
      },
      {
        target: '[data-tour="items-list"]',
        text: "Each thing you are selling is a card. The line under its name counts how many people asked, how many are waiting or scheduled, and the best offer.",
        lookOnly: true,
      },
      {
        target: '[data-tour="people-filter"]',
        text: "Show narrows the people under every open card: everyone who asked, or only the people still in line.",
        lookOnly: true,
      },
      {
        target: '[data-tour="nav"]',
        text: "The menu moves between Items, Pickups and the Extension page.",
        lookOnly: true,
      },
      {
        target: '[data-tour="nav-pickups"]',
        text: "Pickups lists every pickup you have arranged, soonest first.",
        lookOnly: true,
      },
      {
        target: '[data-tour="nav-tutorials"]',
        text: "Tutorials brings this list back whenever you want it.",
        missing: "Tutorials is behind More on a narrow screen, so there is nothing to point at here.",
        lookOnly: true,
      },
    ],
  },
  {
    id: "add-item",
    page: "/",
    title: "Add an item and see who asked",
    summary: "Fill in the Add item form (without saving), then open an item to see the people who asked.",
    after: () => tourCloseAddForm(),
    steps: [
      {
        target: '[data-tour="add-item"]',
        text: "Start by pressing Add item. It opens a small form.",
        advanceOn: "click",
      },
      {
        target: '[data-tour="new-item-title"]',
        text: "Say what it is, the way you would title a listing. Required.",
        advanceOn: "input",
        before: tourOpenAddForm,
      },
      {
        target: '[data-tour="new-item-price"]',
        text: "The asking price in dollars. Leave it blank for a free item.",
        advanceOn: "input",
        before: tourOpenAddForm,
      },
      {
        target: '[data-tour="save-new-item"]',
        text: "This is the button that saves it. We stop here so nothing is created: pressing it would add a new card with your title and price, with nobody having asked yet.",
        lookOnly: true,
        before: tourOpenAddForm,
      },
      {
        target: '[data-tour="cancel-new-item"]',
        text: "Cancel closes the form without saving. Press it to put the page back.",
        advanceOn: "click",
        before: tourOpenAddForm,
      },
      {
        target: '[data-tour="item-header"]',
        text: "Now to who asked. Press an item's card to open it.",
        advanceOn: "click",
        before: tourCloseFirstItem,
        missing: "Skipped opening an item: there are no items yet. Add one, or load your Marketplace chats, then try this tutorial again.",
      },
      {
        target: '[data-tour="buyer"]',
        text: "Each row is a person who asked about this item, in the order they first asked (#1 asked first). The small badges say whether you replied, any offer they made, and a pickup if one is set.",
        before: async () => {
          tourOpenFirstItem();
          await tourWhenBuyersLoaded();
        },
        missing: "Skipped the list of people: nobody has asked about this item yet (or no item is open).",
      },
      {
        target: '[data-tour="add-person"]',
        text: "Add person is for someone who asked outside Marketplace. It opens a form, and saving it would add them to this item's line, so we stop here.",
        lookOnly: true,
        missing: "Skipped Add person: no item is open.",
      },
    ],
  },
  {
    id: "work-a-person",
    page: "/",
    title: "Keep track of someone who asked",
    summary: "Open an item and go through what you can record about a person: status, offer, pickup, note. Nothing is saved.",
    needs: { label: "at least one item", check: tourHasAnItem },
    after: () => tourCloseEditors(),
    steps: [
      {
        target: '[data-tour="item-header"]',
        text: "Press an item's card to open it.",
        advanceOn: "click",
        before: tourCloseFirstItem,
      },
      {
        target: '[data-tour="buyer-status"]',
        text: "Status is where you record what is happening with this person: Waiting, Interested (they said they want it), Scheduled, Picked up, Passed or No-show. Changing it saves straight away and updates the counts on the card, so we only point at it here.",
        before: async () => {
          tourOpenFirstItem();
          await tourWhenBuyersLoaded();
        },
        lookOnly: true,
        missing: "Tutorial stopped: nobody has asked about this item yet. Open an item that has people under it, or add one with Add person, then try this tutorial again.",
        stopIfMissing: true, // every later step is about this person
      },
      {
        target: '[data-tour="buyer-chat"]',
        text: "Open chat jumps to their conversation, when the app knows its link (people loaded by the extension have one).",
        lookOnly: true,
        missing: "Skipped Open chat: this person has no chat link saved.",
      },
      {
        target: '[data-tour="buyer-edit"]',
        text: "Edit opens everything else about the person. Press it.",
        advanceOn: "click",
        before: tourCloseEditors,
      },
      {
        target: '[data-tour="buyer-offer"]',
        text: "If they named a price, put it here. It shows on their row, and the best offer shows on the item's card.",
        before: tourOpenFirstEditor,
      },
      {
        target: '[data-tour="buyer-replied"]',
        text: "Tick this once you have answered them, so you can tell who is still waiting to hear back.",
        before: tourOpenFirstEditor,
      },
      {
        target: '[data-tour="buyer-pickup"]',
        text: "When they are coming. Saving a time for someone who is Waiting makes them Scheduled, and they show on the Pickups page under that day.",
        before: tourOpenFirstEditor,
      },
      {
        target: '[data-tour="buyer-place"]',
        text: "Where you are meeting. It is shown next to the time on their row and on the Pickups page.",
        before: tourOpenFirstEditor,
      },
      {
        target: '[data-tour="buyer-note"]',
        text: "Anything you want to remember, such as \"wants it before Friday\". Syncing from Facebook never overwrites what you write here.",
        before: tourOpenFirstEditor,
      },
      {
        target: '[data-tour="buyer-save"]',
        text: "Save would keep whatever you entered. We stop here so nothing changes.",
        before: tourOpenFirstEditor,
        lookOnly: true,
      },
      {
        target: '[data-tour="buyer-cancel"]',
        text: "Cancel closes the form without saving. Press it to put the person back as they were.",
        advanceOn: "click",
        before: tourOpenFirstEditor,
      },
      {
        target: '[data-tour="item-status"]',
        text: "Last: the whole item has a status too, Active, Pending, Sold or Gone. Set it when you have agreed a sale or taken the listing down. Changing it saves straight away, so again we only point.",
        lookOnly: true,
        missing: "Skipped the item's status: no item is open.",
      },
    ],
  },
  {
    id: "pickups",
    page: "/",
    title: "From a pickup time to the Pickups page",
    summary: "Where a pickup time goes once it is saved: the Pickups page, by day. Starts on Items and moves to Pickups. Nothing is saved.",
    needs: { label: "at least one item", check: tourHasAnItem },
    after: () => tourCloseEditors(),
    steps: [
      {
        target: '[data-tour="item-header"]',
        text: "Pickups start with a person on an item. Press an item's card to open it.",
        advanceOn: "click",
        before: tourCloseFirstItem,
      },
      {
        target: '[data-tour="buyer-pickup"]',
        text: "A person's Edit form has a pickup time. Saving one makes them Scheduled and puts them on the Pickups page. We do not save here.",
        before: tourOpenFirstEditor,
        stopIfMissing: true,
        missing: "Tutorial stopped: nobody has asked about this item yet. Open an item that has people under it, or add one with Add person, then try this tutorial again.",
      },
      {
        target: '[data-tour="nav-pickups"]',
        text: "Now press Pickups in the menu. The tutorial carries on there.",
        advanceOn: "click",
        before: tourCloseEditors,
      },
      {
        page: "/pickups.html",
        target: '[data-tour="pickups-header"]',
        text: "This is Pickups: everyone with a pickup time, soonest first.",
        lookOnly: true,
      },
      {
        target: '[data-tour="pickups-list"]',
        text: "Pickups are grouped by day under a heading (Today, Tomorrow, then the date). When nobody has a time yet, it says so here.",
        lookOnly: true,
      },
      {
        target: '[data-tour="pickup"]',
        text: "Each row is one pickup: the time, who is coming, which item, the price or what they offered, and where you are meeting.",
        lookOnly: true,
        missing: "Skipped the pickup rows: nobody has a pickup time yet. Once you save one on the Items page, it shows here.",
      },
      {
        target: '[data-tour="pickup-actions"]',
        text: "Afterwards, press Picked up, No-show, or Back in line (which returns them to the queue on the item). These save straight away, so we only point.",
        lookOnly: true,
        missing: "Skipped the Picked up buttons: there are no pickups to show them on.",
      },
      {
        target: '[data-tour="nav-items"]',
        text: "Items takes you back to everything you are selling.",
        lookOnly: true,
      },
    ],
  },
]);
