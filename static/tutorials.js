// Sales' tutorials, as data for the shared Tutorials wrapper (shared-assets/tutorial.js). A step points at a data-tour attribute (never a
// styling class), so restyling the page does not break a tutorial; tests/test_tutorials.py checks every target exists in the page.
//
// Neither tutorial saves, deletes or sends anything: the wrapper blocks every form submit while one runs, and the steps that sit in front
// of a saving button are "lookOnly" and say what pressing it would do.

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

Tutorials.register([
  {
    id: "around",
    title: "Find your way around",
    summary: "A two-minute look at the page. Points at things only; changes nothing.",
    steps: [
      {
        target: '[data-tour="page-header"]',
        text: "This is Sales. It keeps what you are selling, who asked about each thing first, and any offers.",
        lookOnly: true,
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
]);

// Reached from another page's Tutorials entry (nav.js sends it here with ?tutorials=1).
if (new URLSearchParams(location.search).get("tutorials")) {
  history.replaceState(null, "", location.pathname + location.hash); // so a reload does not open it again
  Tutorials.openMenu();
}
