// The nav, built once for every page (see shared-assets' Global.buildNav): a sidebar on a desktop, a bottom bar on a phone. The shared
// code adds Dashboard, Send feedback and the other apps to it.

const salesActive = window.location.pathname === "/pickups.html" ? "pickups" : window.location.pathname === "/extension.html" ? "extension" : "items";

Global.buildNav(
  [
    { href: "/", icon: "list", label: "Items", active: salesActive === "items" },
    { href: "/pickups.html", icon: "calendar", label: "Pickups", active: salesActive === "pickups" },
    { href: "/extension.html", icon: "download", label: "Extension", active: salesActive === "extension" },
    { icon: "refresh", label: "Refresh", onclick: () => location.reload() },
  ],
  "app-nav-mount"
);

// The signed-in person's email and a Log out link in the page header (this app signs in through the shared front door; /api/me
// says where Log out goes).
Global.mountUserBadge();
