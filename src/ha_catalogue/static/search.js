// "Search": find items in the loaded catalogue, one page at a time.
import { byId, callApi, count, labelledText, make, showStatus } from "./dom.js";
import { TEXT } from "./text.js";

const PAGE_SIZE = 20;

let currentQuery = "";
let shown = 0;
// Goes up with every request. An answer that arrives after a newer request
// was sent is out of date, so we ignore it.
let latestRequest = 0;

const tidy = (text) => text.trim().replace(/\s+/g, " ");

function itemCard(item) {
  const card = make("li", "", item.fixes.length ? "fixed" : "");
  const heading = make("div", "", "card-heading");
  heading.append(make("span", item.item_id, "muted"));
  for (const fix of item.fixes) heading.append(make("span", TEXT.fixes[fix], "tag"));
  // A fix can also be in another field, such as the publisher.
  const titleWasFixed = item.fixes.length > 0 && tidy(item.title_original) !== item.title;
  card.append(
    heading,
    make("h3", item.title || TEXT.noTitle, titleWasFixed ? "fixed-text" : ""),
  );

  const details = [item.subject, item.publisher, item.notes].filter(Boolean);
  if (details.length) card.append(make("div", details.join(" · "), "muted"));
  if (titleWasFixed) card.append(labelledText(TEXT.before, item.title_original));
  return card;
}

async function fetchPage() {
  const request = ++latestRequest;
  const isFirstPage = shown === 0;
  const status = byId("search-status");
  if (isFirstPage) {
    byId("item-list").replaceChildren();
    byId("subject-note").textContent = "";
    showStatus(status, TEXT.searching);
  }
  byId("more").hidden = true;

  const params = new URLSearchParams({ q: currentQuery, limit: PAGE_SIZE, offset: shown });
  const { body, error } = await callApi(`/api/v1/items?${params}`);
  if (request !== latestRequest) return;
  if (error) {
    showStatus(status, error, true);
    byId("more").hidden = isFirstPage; // lets the reader try the next page again
    return;
  }

  shown += body.items.length;
  byId("item-list").append(...body.items.map(itemCard));
  showStatus(
    status,
    body.total ? TEXT.found(count(shown), count(body.total)) : TEXT.nothingFound,
  );
  byId("subject-note").textContent = body.subject_catalogues.length
    ? TEXT.subjectNote(body.subject_catalogues.join(", "))
    : "";
  byId("more").hidden = shown >= body.total;
}

export function submitSearch(event) {
  event.preventDefault();
  currentQuery = byId("q").value;
  shown = 0;
  return fetchPage();
}

export const loadMore = () => fetchPage();

export function addExamples() {
  for (const example of TEXT.searchExamples) {
    const button = make("button", example, "link");
    button.type = "button";
    button.addEventListener("click", () => {
      byId("q").value = example;
      byId("search-form").requestSubmit();
    });
    byId("examples").append(button);
  }
}
