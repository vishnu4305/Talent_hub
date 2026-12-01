/* TalentHub frontend enhancements - vanilla JS, no dependencies.
 * Every feature is progressive: the site works without this file.
 * (Inline handlers are blocked by the Content-Security-Policy, so all behaviour lives here.) */
(function () {
  "use strict";

  /* ------------------------------------------------------------ helpers */
  function $(selector, root) { return (root || document).querySelector(selector); }
  function $$(selector, root) { return Array.prototype.slice.call((root || document).querySelectorAll(selector)); }

  // Create an element. Text is always set via textContent (never innerHTML) so user data can't inject markup.
  function el(tag, attrs, text) {
    var node = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (key) {
      var value = attrs[key];
      if (value === false || value === null || value === undefined) { return; }
      node.setAttribute(key, value === true ? "" : value);
    });
    if (text !== undefined && text !== null) { node.textContent = text; }
    return node;
  }

  function csrfToken() {
    var field = $('input[name="csrf_token"]');
    return field ? field.value : "";
  }

  /* ------------------------------------------------------- notices / toasts */
  var toastRegion = null;

  function dismiss(notice) {
    if (!notice || !notice.parentNode) { return; }
    notice.classList.add("is-leaving");
    setTimeout(function () { if (notice.parentNode) { notice.parentNode.removeChild(notice); } }, 320);
  }

  function addClose(notice) {
    notice.classList.add("has-close");
    var close = el("button", { type: "button", "class": "notice-close", "aria-label": "Dismiss message" }, "\u00d7");
    close.addEventListener("click", function () { dismiss(notice); });
    notice.appendChild(close);
  }

  function toast(message, type) {
    if (!toastRegion) {
      toastRegion = el("div", { "class": "toast-region", "aria-live": "polite" });
      document.body.appendChild(toastRegion);
    }
    var notice = el("div", { "class": "notice " + (type || "success"), role: type === "error" ? "alert" : "status" }, message);
    addClose(notice);
    toastRegion.appendChild(notice);
    if (type !== "error") { setTimeout(function () { dismiss(notice); }, 4000); }
  }

  function initFlashMessages() {
    $$(".flash-stack .notice").forEach(function (notice) {
      addClose(notice);
      // Success messages fade on their own; errors stay until dismissed.
      if (!notice.classList.contains("error")) { setTimeout(function () { dismiss(notice); }, 6000); }
    });
  }

  /* ------------------------------------------------- confirm + double-submit */
  function unlockForms() {
    $$("form").forEach(function (form) {
      if (form.dataset.submitting !== "1") { return; }
      delete form.dataset.submitting;
      $$("button.is-loading", form).forEach(function (button) {
        button.disabled = false;
        button.classList.remove("is-loading");
        if (button.dataset.label !== undefined) { button.textContent = button.dataset.label; }
      });
      form.dispatchEvent(new Event("th:unlock"));
    });
  }

  function initFormGuards() {
    document.addEventListener("submit", function (event) {
      var form = event.target;
      if (!form || form.tagName !== "FORM") { return; }
      var message = form.getAttribute("data-confirm");
      if (message && !window.confirm(message)) { event.preventDefault(); return; }
      if ((form.getAttribute("method") || "get").toLowerCase() !== "post") { return; }
      if (form.dataset.submitting === "1") { event.preventDefault(); return; } // double click
      form.dataset.submitting = "1";
      // Disable after the browser has read the form data.
      setTimeout(function () {
        $$('button[type="submit"], button:not([type])', form).forEach(function (button) {
          if (button.dataset.label === undefined) { button.dataset.label = button.textContent; }
          button.disabled = true;
          button.classList.add("is-loading");
          button.textContent = "Please wait\u2026";
        });
      }, 0);
    });
    // Browser "Back" can restore a page with locked buttons.
    window.addEventListener("pageshow", function (event) { if (event.persisted) { unlockForms(); } });
  }

  /* ----------------------------------------------------- password fields */
  function passwordStrength(value) {
    if (!value) { return { score: 0, text: "" }; }
    var longEnough = value.length >= 8;
    var mixed = /[A-Za-z]/.test(value) && /\d/.test(value);
    if (!longEnough || !mixed) { return { score: 1, text: "Too weak \u2013 use 8+ characters with a letter and a number" }; }
    var extras = 0;
    if (value.length >= 12) { extras++; }
    if (/[a-z]/.test(value) && /[A-Z]/.test(value)) { extras++; }
    if (/[^A-Za-z0-9]/.test(value)) { extras++; }
    var score = extras >= 2 ? 4 : (extras === 1 ? 3 : 2);
    return { score: score, text: ["", "", "Okay", "Good", "Strong"][score] };
  }

  function initPasswordFields() {
    $$('input[type="password"]').forEach(function (input) {
      var wrap = el("span", { "class": "password-field" });
      input.parentNode.insertBefore(wrap, input);
      wrap.appendChild(input);

      var toggle = el("button", { type: "button", "class": "password-toggle", "aria-label": "Show password" }, "Show");
      toggle.addEventListener("click", function (event) {
        event.preventDefault();
        var reveal = input.type === "password";
        input.type = reveal ? "text" : "password";
        toggle.textContent = reveal ? "Hide" : "Show";
        toggle.setAttribute("aria-label", reveal ? "Hide password" : "Show password");
      });
      wrap.appendChild(toggle);

      if (input.hasAttribute("data-strength")) {
        var meter = el("span", { "class": "strength", "data-score": "0", "aria-live": "polite" });
        var bar = el("span", { "class": "strength-bar" });
        for (var i = 0; i < 4; i++) { bar.appendChild(el("i")); }
        var label = el("span", { "class": "strength-text" });
        meter.appendChild(bar);
        meter.appendChild(label);
        wrap.parentNode.appendChild(meter);
        input.addEventListener("input", function () {
          var result = passwordStrength(input.value);
          meter.setAttribute("data-score", String(result.score));
          label.textContent = result.text;
        });
      }
    });

    // "Confirm password" must match "New password" (native validation bubble)
    $$("form").forEach(function (form) {
      var first = $('input[name="new_password"]', form);
      var second = $('input[name="confirm_password"]', form);
      if (!first || !second) { return; }
      function check() { second.setCustomValidity(second.value && first.value !== second.value ? "Passwords do not match" : ""); }
      first.addEventListener("input", check);
      second.addEventListener("input", check);
    });
  }

  /* ------------------------------------------------------ character counters */
  function initCounters() {
    $$("[data-counter]").forEach(function (input) {
      var max = parseInt(input.getAttribute("maxlength"), 10);
      if (!max) { return; }
      var counter = el("span", { "class": "field-counter", "aria-hidden": "true" });
      input.parentNode.appendChild(counter);
      function update() {
        var used = input.value.length;
        counter.textContent = used + " / " + max;
        counter.classList.toggle("is-near", used >= max * 0.9 && used < max);
        counter.classList.toggle("is-full", used >= max);
      }
      input.addEventListener("input", update);
      update();
    });
  }

  /* ------------------------------------------------------------ job listings */
  function postedLabel(iso) {
    var time = Date.parse(iso);
    if (isNaN(time)) { return null; }
    var days = Math.max(0, Math.floor((Date.now() - time) / 86400000));
    var text;
    if (days === 0) { text = "Posted today"; }
    else if (days === 1) { text = "Posted yesterday"; }
    else if (days < 7) { text = "Posted " + days + " days ago"; }
    else if (days < 30) { var weeks = Math.floor(days / 7); text = "Posted " + weeks + (weeks === 1 ? " week ago" : " weeks ago"); }
    else { var months = Math.floor(days / 30); text = "Posted " + months + (months === 1 ? " month ago" : " months ago"); }
    return { text: text, isNew: days <= 3 };
  }

  function initPostedDates() {
    $$(".job-card[data-posted]").forEach(function (card) {
      var info = postedLabel(card.getAttribute("data-posted"));
      var label = $(".posted", card);
      if (!info || !label) { return; }
      label.title = label.textContent.trim();
      label.textContent = info.text;
      if (info.isNew) {
        var heading = $("h3", card);
        if (heading) { heading.appendChild(el("span", { "class": "badge badge-new" }, "New")); }
      }
    });
  }

  function initJobBrowser() {
    var grid = $(".job-grid[data-job-browser]");
    if (!grid) { return; }
    var cards = $$(".job-card", grid);
    if (cards.length < 4) { return; } // not worth extra controls
    cards.forEach(function (card, index) { card._order = index; }); // server order = newest first

    var PAGE_SIZE = 12;
    var state = { query: "", type: "", sort: "newest", limit: PAGE_SIZE };

    // Controls
    var bar = el("div", { "class": "job-browser-bar" });
    var row = el("div", { "class": "job-browser-row" });
    var search = el("input", { type: "search", placeholder: "Filter these results\u2026", "aria-label": "Filter these results" });
    var sort = el("select", { "aria-label": "Sort jobs" });
    [["newest", "Newest first"], ["oldest", "Oldest first"], ["title", "Title A\u2013Z"]].forEach(function (pair) {
      sort.appendChild(el("option", { value: pair[0] }, pair[1]));
    });
    row.appendChild(search);
    row.appendChild(sort);

    var chips = el("div", { "class": "chip-row", role: "group", "aria-label": "Filter by job type" });
    var typeCounts = {};
    var typeOrder = [];
    cards.forEach(function (card) {
      var type = card.getAttribute("data-type") || "";
      if (!type) { return; }
      if (!(type in typeCounts)) { typeCounts[type] = 0; typeOrder.push(type); }
      typeCounts[type]++;
    });
    var chipButtons = [];
    function addChip(value, label, count) {
      var chip = el("button", { type: "button", "class": "chip", "aria-pressed": value === "" ? "true" : "false" }, label);
      chip.appendChild(el("span", { "class": "chip-count" }, String(count)));
      chip._value = value;
      chip.addEventListener("click", function () { state.type = value; state.limit = PAGE_SIZE; render(); });
      chipButtons.push(chip);
      chips.appendChild(chip);
    }
    addChip("", "All", cards.length);
    if (typeOrder.length > 1) { typeOrder.forEach(function (type) { addChip(type, type, typeCounts[type]); }); }

    var status = el("p", { "class": "job-browser-status", "aria-live": "polite" });
    bar.appendChild(row);
    if (typeOrder.length > 1) { bar.appendChild(chips); }
    bar.appendChild(status);
    grid.parentNode.insertBefore(bar, grid);

    var more = el("div", { "class": "job-browser-more" });
    var moreButton = el("button", { type: "button", "class": "btn btn-outline" }, "Show more jobs");
    more.appendChild(moreButton);
    var empty = el("p", { "class": "empty-state" }, "No jobs match your filter. Try a different word or job type.");
    empty.hidden = true;
    grid.parentNode.insertBefore(empty, grid.nextSibling);
    grid.parentNode.insertBefore(more, empty.nextSibling);

    function compare(a, b) {
      if (state.sort === "oldest") { return b._order - a._order; }
      if (state.sort === "title") {
        return (a.getAttribute("data-title") || "").localeCompare(b.getAttribute("data-title") || "") || a._order - b._order;
      }
      return a._order - b._order;
    }

    function render() {
      var query = state.query.trim().toLowerCase();
      var matches = cards.filter(function (card) {
        if (state.type && card.getAttribute("data-type") !== state.type) { return false; }
        return !query || (card.getAttribute("data-search") || "").indexOf(query) !== -1;
      }).sort(compare);

      cards.forEach(function (card) { card.hidden = true; });
      matches.forEach(function (card, index) { grid.appendChild(card); card.hidden = index >= state.limit; });

      var shown = Math.min(matches.length, state.limit);
      status.textContent = "Showing " + shown + " of " + matches.length + " job" + (matches.length === 1 ? "" : "s");
      chipButtons.forEach(function (chip) { chip.setAttribute("aria-pressed", chip._value === state.type ? "true" : "false"); });
      empty.hidden = matches.length > 0;
      more.hidden = matches.length <= state.limit;
    }

    search.addEventListener("input", function () { state.query = search.value; state.limit = PAGE_SIZE; render(); });
    sort.addEventListener("change", function () { state.sort = sort.value; state.limit = PAGE_SIZE; render(); });
    moreButton.addEventListener("click", function () { state.limit += PAGE_SIZE; render(); });
    render();
  }

  /* ---------------------------------------------------------------- tracker */
  var TRACKER_STATUSES = ["Wishlist", "Applied", "Interview", "Offer", "Rejected"];

  function initTracker() {
    var list = $(".tracker-list");
    var toolbar = $(".tracker-toolbar");
    if (!list || !toolbar) { return; }
    var cards = $$(".tracker-job-card[data-id]", list);
    if (!cards.length) { return; }

    // View toggle (List / Board), remembered between visits
    var viewAll = $("a.text-link", toolbar);
    var actions = el("div", { "class": "tracker-toolbar-actions" });
    var toggle = el("div", { "class": "view-toggle", role: "group", "aria-label": "Tracker view" });
    var listButton = el("button", { type: "button", "aria-pressed": "true" }, "List");
    var boardButton = el("button", { type: "button", "aria-pressed": "false" }, "Board");
    toggle.appendChild(listButton);
    toggle.appendChild(boardButton);
    actions.appendChild(toggle);
    if (viewAll) { actions.appendChild(viewAll); }
    toolbar.appendChild(actions);

    var hint = el("p", { "class": "tracker-board-hint" },
      "Drag a card to another column (or use its \u201cMove to\u201d menu). Jobs you applied for on TalentHub update automatically when the employer changes your application.");
    var board = el("div", { "class": "tracker-board" });
    hint.hidden = true;
    board.hidden = true;
    list.parentNode.insertBefore(hint, list.nextSibling);
    list.parentNode.insertBefore(board, hint.nextSibling);

    function cardById(id) {
      for (var i = 0; i < cards.length; i++) { if (cards[i].getAttribute("data-id") === String(id)) { return cards[i]; } }
      return null;
    }

    function adjustSummary(from, to) {
      $$(".tracker-summary-card").forEach(function (summary) {
        var label = $("span", summary);
        var count = $("strong", summary);
        if (!label || !count) { return; }
        var value = parseInt(count.textContent, 10) || 0;
        if (label.textContent.trim() === from) { count.textContent = String(Math.max(0, value - 1)); }
        if (label.textContent.trim() === to) { count.textContent = String(value + 1); }
      });
    }

    function setStatus(card, status) {
      var previous = card.getAttribute("data-status");
      card.setAttribute("data-status", status);
      var pill = $(".status-pill", card);
      if (pill) { pill.className = "status-pill status-" + status.toLowerCase(); pill.textContent = status; }
      var select = $('.tracker-update-form select[name="status"]', card);
      if (select) { select.value = status; }
      adjustSummary(previous, status);
    }

    function move(id, status) {
      var card = cardById(id);
      if (!card || card.getAttribute("data-status") === status) { return; }
      if (card.getAttribute("data-managed") === "1") {
        toast("That job's status follows the employer's decision, so it can't be moved by hand.", "error");
        renderBoard();
        return;
      }
      var previous = card.getAttribute("data-status");
      setStatus(card, status);
      renderBoard();

      var body = new URLSearchParams();
      body.set("csrf_token", csrfToken());
      body.set("status", status);
      body.set("notes", card.getAttribute("data-notes") || ""); // keep existing notes
      fetch("/my-tracker/update/" + id, { method: "POST", body: body, credentials: "same-origin" })
        .then(function (response) {
          if (!response.ok) { throw new Error("HTTP " + response.status); }
          if (response.redirected && /\/login/.test(response.url)) { throw new Error("session expired"); }
          toast("Moved \u201c" + (card.getAttribute("data-role") || "job") + "\u201d to " + status + ".", "success");
        })
        .catch(function () {
          setStatus(card, previous);
          renderBoard();
          toast("Couldn't save that change. Please reload the page and try again.", "error");
        });
    }

    function boardCard(card) {
      var managed = card.getAttribute("data-managed") === "1";
      var id = card.getAttribute("data-id");
      var item = el("article", { "class": "board-card", draggable: managed ? false : "true" });
      item.appendChild(el("h4", null, card.getAttribute("data-role") || ""));
      var meta = (card.getAttribute("data-company") || "") + (card.getAttribute("data-source") ? " \u00b7 " + card.getAttribute("data-source") : "");
      item.appendChild(el("p", null, meta));
      var note = card.getAttribute("data-notes");
      if (note) { item.appendChild(el("p", { "class": "board-note" }, note.length > 80 ? note.slice(0, 77) + "\u2026" : note)); }

      var foot = el("div", { "class": "board-foot" });
      if (managed) {
        foot.appendChild(el("span", { "class": "board-lock" }, "\ud83d\udd12 Set by employer"));
        var href = card.getAttribute("data-href");
        if (href) { foot.appendChild(el("a", { href: href }, "View job")); }
      } else {
        var select = el("select", { "aria-label": "Move " + (card.getAttribute("data-role") || "job") + " to" });
        TRACKER_STATUSES.forEach(function (status) {
          select.appendChild(el("option", { value: status, selected: status === card.getAttribute("data-status") }, status));
        });
        select.addEventListener("change", function () { move(id, select.value); });
        foot.appendChild(select);
        item.addEventListener("dragstart", function (event) {
          event.dataTransfer.setData("text/plain", id);
          event.dataTransfer.effectAllowed = "move";
          item.classList.add("is-dragging");
        });
        item.addEventListener("dragend", function () { item.classList.remove("is-dragging"); });
      }
      item.appendChild(foot);
      return item;
    }

    function renderBoard() {
      board.textContent = "";
      TRACKER_STATUSES.forEach(function (status) {
        var inColumn = cards.filter(function (card) { return card.getAttribute("data-status") === status; });
        var column = el("section", { "class": "board-col", "data-status": status, "aria-label": status });
        var header = el("header");
        header.appendChild(el("span", null, status));
        header.appendChild(el("span", { "class": "board-count" }, String(inColumn.length)));
        var body = el("div", { "class": "board-list" });
        inColumn.forEach(function (card) { body.appendChild(boardCard(card)); });
        if (!inColumn.length) { body.appendChild(el("div", { "class": "board-empty" }, "Drop jobs here")); }
        column.appendChild(header);
        column.appendChild(body);

        column.addEventListener("dragover", function (event) { event.preventDefault(); column.classList.add("is-over"); });
        column.addEventListener("dragleave", function () { column.classList.remove("is-over"); });
        column.addEventListener("drop", function (event) {
          event.preventDefault();
          column.classList.remove("is-over");
          move(event.dataTransfer.getData("text/plain"), status);
        });
        board.appendChild(column);
      });
    }

    function setView(mode) {
      var showBoard = mode === "board";
      list.hidden = showBoard;
      board.hidden = !showBoard;
      hint.hidden = !showBoard;
      listButton.setAttribute("aria-pressed", showBoard ? "false" : "true");
      boardButton.setAttribute("aria-pressed", showBoard ? "true" : "false");
      if (showBoard) { renderBoard(); }
      try { window.localStorage.setItem("th_tracker_view", mode); } catch (error) { /* storage blocked: fine */ }
    }
    listButton.addEventListener("click", function () { setView("list"); });
    boardButton.addEventListener("click", function () { setView("board"); });

    var saved = null;
    try { saved = window.localStorage.getItem("th_tracker_view"); } catch (error) { saved = null; }
    if (saved === "board") { setView("board"); }
  }

  /* -------------------------------------------------------------- applicants */
  function initApplicants() {
    // Update button stays disabled until the status dropdown actually changes
    $$("form.status-form").forEach(function (form) {
      var select = $("select", form);
      var button = $('button[type="submit"]', form);
      if (!select || !button) { return; }
      var original = select.value;
      function sync() { button.disabled = select.value === original; }
      select.addEventListener("change", sync);
      form.addEventListener("th:unlock", sync);
      sync();
    });

    var cards = $$(".applicant-card[data-status]");
    if (cards.length < 2) { return; }
    var tools = el("div", { "class": "applicant-tools" });
    var search = el("input", { type: "search", placeholder: "Search by name, email or skill\u2026", "aria-label": "Search applicants" });
    var chips = el("div", { "class": "chip-row", role: "group", "aria-label": "Filter by status" });
    var status = el("p", { "class": "job-browser-status", "aria-live": "polite" });
    var state = { query: "", status: "" };
    var chipButtons = [];

    function addChip(value, label, count) {
      var chip = el("button", { type: "button", "class": "chip", "aria-pressed": value === "" ? "true" : "false" }, label);
      chip.appendChild(el("span", { "class": "chip-count" }, String(count)));
      chip._value = value;
      chip.addEventListener("click", function () { state.status = value; render(); });
      chipButtons.push(chip);
      chips.appendChild(chip);
    }
    addChip("", "All", cards.length);
    ["Applied", "Shortlisted", "Hired", "Rejected"].forEach(function (name) {
      var count = cards.filter(function (card) { return card.getAttribute("data-status") === name; }).length;
      if (count) { addChip(name, name, count); }
    });

    function render() {
      var query = state.query.trim().toLowerCase();
      var visible = 0;
      cards.forEach(function (card) {
        var show = (!state.status || card.getAttribute("data-status") === state.status) &&
          (!query || (card.getAttribute("data-search") || "").indexOf(query) !== -1);
        card.hidden = !show;
        if (show) { visible++; }
      });
      chipButtons.forEach(function (chip) { chip.setAttribute("aria-pressed", chip._value === state.status ? "true" : "false"); });
      status.textContent = "Showing " + visible + " of " + cards.length + " applicant" + (cards.length === 1 ? "" : "s");
    }

    search.addEventListener("input", function () { state.query = search.value; render(); });
    tools.appendChild(search);
    tools.appendChild(chips);
    tools.appendChild(status);
    cards[0].parentNode.insertBefore(tools, cards[0]);
    render();
  }

  /* ------------------------------------------------------------ login window */
  // Visitors who are not logged in may only see Home and Contact. Clicking anything else
  // (Jobs, Categories, Companies, a job card, the search box) opens a login window right
  // on top of the current page instead of navigating away. The server enforces the same
  // rule, so typing a members-only address by hand shows the same window on the home page.
  function initLoginGate() {
    var modal = $("#login-modal");
    if (!modal) { return; } // logged in: nothing to gate
    var PROTECTED = /^\/(jobs|job\/\d+|categories|companies)\/?$/;
    var card = $(".login-modal-card", modal);
    var nextField = $("[data-login-next]", modal);
    var employerLink = $("[data-employer-login]", modal);
    var lastFocus = null;

    function setNext(path) {
      if (nextField) { nextField.value = path; }
      if (employerLink) { employerLink.setAttribute("href", "/employer/login" + (path ? "?next=" + encodeURIComponent(path) : "")); }
    }

    function focusFirstField() {
      var first = $('input[name="username"]', modal);
      if (first) { first.focus(); }
    }

    function openModal(nextPath, trigger) {
      // Remember what opened the window (Safari doesn't focus links on click) so focus can go back to it
      lastFocus = trigger || document.activeElement;
      if (nextPath) { setNext(nextPath); }
      modal.hidden = false;
      document.body.classList.add("modal-open");
      focusFirstField();
    }

    function closeModal() {
      modal.hidden = true;
      document.body.classList.remove("modal-open");
      try { // forget "?login=required&next=..." so a refresh doesn't pop the window open again
        var url = new URL(window.location.href);
        if (url.searchParams.has("login") || url.searchParams.has("next")) {
          url.searchParams.delete("login");
          url.searchParams.delete("next");
          window.history.replaceState(null, "", url.pathname + url.search + url.hash);
        }
      } catch (error) { /* old browser: harmless */ }
      if (lastFocus && typeof lastFocus.focus === "function") { lastFocus.focus(); }
    }

    // Opened by the server (visitor typed a members-only address)
    if (!modal.hidden) {
      document.body.classList.add("modal-open");
      focusFirstField();
    }

    $$("[data-login-close]", modal).forEach(function (control) {
      control.addEventListener("click", function (event) { event.preventDefault(); closeModal(); });
    });

    document.addEventListener("keydown", function (event) {
      if (modal.hidden) { return; }
      if (event.key === "Escape") { event.preventDefault(); closeModal(); return; }
      if (event.key !== "Tab") { return; }
      // keep keyboard focus inside the window
      var items = $$('a[href], button:not([disabled]), input:not([type="hidden"]):not([disabled])', card);
      if (!items.length) { return; }
      var first = items[0];
      var last = items[items.length - 1];
      if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
      else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
    });

    // Links to members-only pages
    document.addEventListener("click", function (event) {
      var link = event.target.closest ? event.target.closest("a[href]") : null;
      if (!link || modal.contains(link) || event.defaultPrevented) { return; }
      if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) { return; } // new-tab clicks: the server shows the window
      var url;
      try { url = new URL(link.getAttribute("href"), window.location.href); } catch (error) { return; }
      if (url.origin !== window.location.origin || !PROTECTED.test(url.pathname)) { return; }
      event.preventDefault();
      openModal(url.pathname + url.search, link);
    });

    // The home page search box (a GET form that goes to /jobs)
    document.addEventListener("submit", function (event) {
      var form = event.target;
      if (!form || form.tagName !== "FORM" || modal.contains(form)) { return; }
      if ((form.getAttribute("method") || "get").toLowerCase() !== "get") { return; }
      var url;
      try { url = new URL(form.getAttribute("action") || window.location.pathname, window.location.href); } catch (error) { return; }
      if (url.origin !== window.location.origin || !PROTECTED.test(url.pathname)) { return; }
      event.preventDefault();
      var params = new URLSearchParams();
      new FormData(form).forEach(function (value, key) { if (typeof value === "string" && value !== "") { params.append(key, value); } });
      var query = params.toString();
      openModal(url.pathname + (query ? "?" + query : ""));
    }, true);
  }

  /* ------------------------------------------------------------------- start */
  function init() {
    initFlashMessages();
    initLoginGate();
    initFormGuards();
    initPasswordFields();
    initCounters();
    initPostedDates();
    initJobBrowser();
    initTracker();
    initApplicants();
  }

  if (document.readyState === "loading") { document.addEventListener("DOMContentLoaded", init); }
  else { init(); }
})();
