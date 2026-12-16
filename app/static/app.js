// Site-wide behaviour shared by every page.
(() => {
  "use strict";

  // Destructive actions: <form data-confirm="Question?"> asks before submitting,
  // and its submit button is disabled afterwards to stop double submissions.
  document.addEventListener("submit", event => {
    const form = event.target;
    if (!(form instanceof HTMLFormElement)) return;
    const question = form.dataset.confirm;
    if (question && !window.confirm(question)) {
      event.preventDefault();
      return;
    }
    if (!event.defaultPrevented) {
      window.setTimeout(() => form.querySelectorAll('button[type="submit"]').forEach(button => { button.disabled = true; button.dataset.autoDisabled = "1"; }), 0);
    }
  });

  // Account menu (<details>): close on outside click and on Escape.
  const menus = () => document.querySelectorAll("details.nav-menu[open]");
  document.addEventListener("click", event => {
    menus().forEach(menu => { if (!menu.contains(event.target)) menu.open = false; });
  });
  document.addEventListener("keydown", event => {
    if (event.key !== "Escape") return;
    menus().forEach(menu => { menu.open = false; menu.querySelector("summary")?.focus(); });
  });

  // Password fields get a Show/Hide toggle.
  document.querySelectorAll('input[type="password"]').forEach(input => {
    const wrap = document.createElement("span");
    const toggle = document.createElement("button");
    wrap.className = "password-wrap";
    toggle.type = "button";
    toggle.className = "password-toggle";
    toggle.textContent = "Show";
    toggle.setAttribute("aria-label", "Show password");
    toggle.setAttribute("aria-pressed", "false");
    toggle.addEventListener("click", () => {
      const show = input.type === "password";
      input.type = show ? "text" : "password";
      toggle.textContent = show ? "Hide" : "Show";
      toggle.setAttribute("aria-label", show ? "Hide password" : "Show password");
      toggle.setAttribute("aria-pressed", String(show));
    });
    input.replaceWith(wrap);
    wrap.append(input, toggle);
  });

  // Modal popups (<dialog data-modal open>): reopen as a true modal; Esc cannot
  // dismiss them because they hold information the user must act on.
  document.querySelectorAll("dialog[data-modal]").forEach(dialog => {
    if (typeof dialog.showModal !== "function") return;
    if (dialog.open) dialog.close();
    dialog.showModal();
    dialog.addEventListener("cancel", event => event.preventDefault());
  });

  // Copy / download the text of another element.
  const textOf = selector => (document.querySelector(selector)?.textContent || "").trim();
  document.addEventListener("click", async event => {
    const copy = event.target.closest("[data-copy]");
    if (copy) {
      try {
        await navigator.clipboard.writeText(textOf(copy.dataset.copy));
        copy.textContent = "Copied";
      } catch {
        copy.textContent = "Select and copy manually";
      }
      return;
    }
    const download = event.target.closest("[data-download-text]");
    if (download) {
      const blob = new Blob([(download.dataset.prefix || "") + textOf(download.dataset.downloadText) + "\n"], { type: "text/plain" });
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = download.dataset.filename || "download.txt";
      document.body.append(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(link.href);
      return;
    }
    const blocked = event.target.closest("a[data-disabled]");
    if (blocked) event.preventDefault();
  });

  // A checkbox with data-enables="#id" unlocks that link or button when ticked.
  document.querySelectorAll("input[type=checkbox][data-enables]").forEach(box => {
    const target = document.querySelector(box.dataset.enables);
    if (!target) return;
    const sync = () => {
      if (box.checked) { delete target.dataset.disabled; target.removeAttribute("aria-disabled"); }
      else { target.dataset.disabled = ""; target.setAttribute("aria-disabled", "true"); }
    };
    box.addEventListener("change", sync);
    sync();
  });

  // Back-navigation restores pages from cache with buttons still disabled.
  window.addEventListener("pageshow", event => {
    if (event.persisted) document.querySelectorAll("button[data-auto-disabled]").forEach(button => { button.disabled = false; delete button.dataset.autoDisabled; });
  });
})();
