// "Fix a file": upload a CSV, show what changed, offer the fixed file.
import { byId, callApi, count, labelledText, make, showStatus } from "./dom.js";
import { TEXT } from "./text.js";

const MAX_SHOWN = 100;

function changeCard(change) {
  const card = make("li", "", "fixed");
  const heading = make("div", "", "card-heading");
  heading.append(
    make("span", TEXT.place(change.row, change.column), "muted"),
    make("span", TEXT.fixes[change.fix], "tag"),
  );
  card.append(
    heading,
    labelledText(TEXT.before, change.before),
    labelledText(TEXT.after, change.after, "fixed-text"),
  );
  return card;
}

function problemCard(problem) {
  const card = make("li", "");
  card.append(
    make("div", TEXT.place(problem.row, problem.column), "muted"),
    make("div", problem.value),
  );
  return card;
}

function setDownload(csv, originalName) {
  const link = byId("download");
  URL.revokeObjectURL(link.href); // free the previous file
  link.href = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
  link.download = originalName.replace(/\.csv$/i, "") + "-fixed.csv";
}

function showResult(result, originalName) {
  const { changes, problems, row_count: rows } = result;
  showStatus(
    byId("clean-status"),
    changes.length
      ? TEXT.summary(count(changes.length), count(rows))
      : TEXT.nothingToFix(count(rows)),
  );
  setDownload(result.cleaned_csv, originalName);

  byId("changes").hidden = changes.length === 0;
  byId("changes-note").textContent =
    changes.length > MAX_SHOWN ? TEXT.showingFirst(MAX_SHOWN, count(changes.length)) : "";
  byId("change-list").replaceChildren(...changes.slice(0, MAX_SHOWN).map(changeCard));

  byId("problems").hidden = problems.length === 0;
  byId("problem-list").replaceChildren(...problems.slice(0, MAX_SHOWN).map(problemCard));
  byId("clean-result").hidden = false;
}

export async function cleanFile(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const button = form.querySelector("button");
  const file = byId("file").files[0];

  byId("clean-result").hidden = true;
  showStatus(byId("clean-status"), TEXT.working);
  button.disabled = true;
  const { body, error } = await callApi("/api/v1/clean-file", {
    method: "POST",
    body: new FormData(form),
  });
  button.disabled = false;
  if (error) {
    showStatus(byId("clean-status"), error, true);
  } else {
    showResult(body, file.name);
  }
}
