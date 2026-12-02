// The nav, built once for every page (see shared-assets' Global.buildNav): a sidebar on a desktop, a bottom bar on a phone. The shared
// code adds Dashboard, Send feedback and the other apps to it.

const salesActive = window.location.pathname === "/pickups.html" ? "pickups" : window.location.pathname === "/extension.html" ? "extension" : "items";

Global.buildNav(
  [
    { href: "/", icon: "list", label: "Items", active: salesActive === "items" },
    { href: "/pickups.html", icon: "calendar", label: "Pickups", active: salesActive === "pickups" },
    { href: "/extension.html", icon: "download", label: "Extension", active: salesActive === "extension" },
    // Every page loads the tutorials (a tutorial that starts on another page goes there first); ?tutorials=1 is the fallback.
    { icon: "help", label: "Tutorials", onclick: () => (window.Tutorials ? Tutorials.openMenu() : location.assign("/?tutorials=1")) },
    { icon: "refresh", label: "Refresh", onclick: () => location.reload() },
  ],
  "app-nav-mount"
);

// The signed-in person's email and a Log out link in the page header (this app signs in through the shared front door; /api/me
// says where Log out goes).
Global.mountUserBadge();

// The tutorials point at the menu through data-tour attributes. The shared nav is built from the items above (and replaces the mount),
// so the attributes go on once it exists.
const tourNav = document.querySelector(".app-nav");
if (tourNav) {
  tourNav.setAttribute("data-tour", "nav");
  const pickupsLink = tourNav.querySelector('a[href="/pickups.html"]');
  if (pickupsLink) pickupsLink.setAttribute("data-tour", "nav-pickups");
  const itemsLink = tourNav.querySelector('a[href="/"]');
  if (itemsLink) itemsLink.setAttribute("data-tour", "nav-items");
  const tutorialsLink = [...tourNav.querySelectorAll("button.app-nav-link")].find((b) => b.textContent.trim().startsWith("Tutorials"));
  if (tutorialsLink) tutorialsLink.setAttribute("data-tour", "nav-tutorials");
}
