// Start-up: fill in the words, connect the forms, switch between the two views.
import { cleanFile } from "./clean.js";
import { byId } from "./dom.js";
import { addExamples, loadMore, submitSearch } from "./search.js";
import { TEXT } from "./text.js";

const VIEWS = ["fix", "search"];

// The view is in the address (#search), so the back button and links work.
function showView() {
  const wanted = location.hash.slice(1);
  const current = VIEWS.includes(wanted) ? wanted : VIEWS[0];
  for (const view of VIEWS) {
    byId(`${view}-view`).hidden = view !== current;
    const link = document.querySelector(`nav a[href="#${view}"]`);
    if (view === current) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
}

for (const element of document.querySelectorAll("[data-text]")) {
  element.textContent = TEXT[element.dataset.text];
}
addExamples();
byId("clean-form").addEventListener("submit", cleanFile);
byId("search-form").addEventListener("submit", submitSearch);
byId("more").addEventListener("click", loadMore);
window.addEventListener("hashchange", showView);
showView();
