// The nav bar, built once for every page (see shared-assets' Global.buildNav). Log out lives in the menu (last, after Refresh)
// once we know who is signed in; the shared code adds a Dashboard entry too.

const salesActive = window.location.pathname === "/pickups.html" ? "pickups" : "items";

function buildSalesNav(me) {
  const items = [
    { href: "/", icon: "list", label: "Items", active: salesActive === "items" },
    { href: "/pickups.html", icon: "calendar", label: "Pickups", active: salesActive === "pickups" },
    { icon: "refresh", label: "Refresh", onclick: () => location.reload() },
  ];
  if (me) items.push({ href: me.logout_url || "/", icon: "log-out", label: "Log out" });
  Global.buildNav(items, "app-nav-mount", { barItems: 3 });
}

buildSalesNav(null);
Global.currentUser().then((me) => {
  if (me) buildSalesNav(me);
});
