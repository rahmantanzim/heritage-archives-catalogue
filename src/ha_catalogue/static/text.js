// Every word the page shows, in one place, so a Bengali version can be added
// later without touching the rest of the code.
export const TEXT = {
  title: "Heritage Archives Catalogue",
  intro: "Repairs old Bengali catalogue files so they can be read and searched.",

  cleanHeading: "Fix a file",
  cleanHelp:
    "Upload a CSV. Old Bijoy text becomes readable Bengali, and garbled English " +
    "becomes English again. Your file is not stored.",
  fileLabel: "CSV file, up to 5 MB",
  cleanButton: "Fix file",
  downloadButton: "Download fixed CSV",
  changesHeading: "What changed",
  problemsHeading: "Could not be fixed (left as they were)",

  searchHeading: "Search the catalogue",
  searchHelp:
    "Search every loaded catalogue at once, in Bengali or English. " +
    "Files fixed on this page are not added to the search.",
  searchLabel: "Title, person, place, publisher or ID",
  searchButton: "Search",
  examplesLabel: "Try:",
  searchExamples: ["যশোর", "Rajshahi University", "posters", "Nestle"],
  searching: "Searching…",
  nothingFound: "Nothing found. Try fewer words or another spelling.",
  noTitle: "(no title)",
  moreButton: "Show more",
  found: (shown, total) => `Showing ${shown} of ${total}.`,
  subjectNote: (catalogues) =>
    `Includes every item in catalogue ${catalogues}, from the archive's subject index.`,

  before: "Before",
  after: "After",

  working: "Fixing your file…",
  unreachable: "Could not reach the server. Is it still running?",
  failed: "Something went wrong. Please try again.",
  fixes: {
    bijoy_converted: "Bijoy to Unicode",
    english_recovered: "English recovered",
  },
  place: (row, column) => `Row ${row}, ${column}`,
  summary: (changes, rows) => `Cells fixed: ${changes}. Rows checked: ${rows}.`,
  nothingToFix: (rows) => `Nothing needed fixing. Rows checked: ${rows}.`,
  showingFirst: (shown, total) =>
    `Showing the first ${shown} of ${total}. The download has all of them.`,
};
