// A throwaway page for finding which link opens a Marketplace chat in the Messenger app from an installed (home-screen) web app.
// It takes one of the signed-in person's own chats and shows the same chat under each address worth trying.

const whichEl = document.getElementById("which");
const candidatesEl = document.getElementById("candidates");

// The chat's number, from a link like https://www.facebook.com/messages/t/3532225320290183/.
function threadId(chatUrl) {
  const found = String(chatUrl || "").match(/\/messages\/t\/(\d+)/);
  return found ? found[1] : null;
}

function candidatesFor(id) {
  return [
    ["The link Sales uses now", `https://www.facebook.com/messages/t/${id}/`],
    ["Messenger app address: user-thread", `fb-messenger://user-thread/${id}`],
    ["Messenger app address: threads", `fb-messenger://threads/${id}`],
    ["Messenger web address (opens the app from some places)", `https://www.messenger.com/t/${id}/`],
    ["Facebook app address: messaging", `fb://messaging/${id}`],
  ];
}

async function load() {
  try {
    const items = await api(`${API}/items`);
    for (const item of items) {
      const buyers = await api(`${API}/items/${item.id}/inquiries`);
      const chat = buyers.find((b) => threadId(b.chat_url));
      if (!chat) continue;
      whichEl.textContent = `${chat.buyer_name} about "${item.title}"`;
      candidatesEl.replaceChildren(
        ...candidatesFor(threadId(chat.chat_url)).map(([label, href]) =>
          Global.el("li", {}, [Global.el("a", { href, class: "chat-link" }, [label]), Global.el("div", { class: "subtitle" }, [href])])
        )
      );
      return;
    }
    whichEl.textContent = "None of your chats has a link yet (run a sync from the Marketplace Sync extension first).";
  } catch (err) {
    Global.showMessage(err.message, "error");
  }
}

load();
