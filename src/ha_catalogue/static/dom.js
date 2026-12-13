// Small helpers shared by both parts of the page.
import { TEXT } from "./text.js";

export const byId = (id) => document.getElementById(id);
export const count = (number) => number.toLocaleString("en");

// textContent, never innerHTML: file contents are shown as plain text, so a
// cell holding HTML cannot run as code in the page.
export function make(tag, text, className = "") {
  const element = document.createElement(tag);
  element.textContent = text;
  element.className = className;
  return element;
}

export function labelledText(label, value, valueClass = "") {
  const line = make("div", "", "pair");
  line.append(make("span", label, "muted"), make("span", value, valueClass));
  return line;
}

export function showStatus(element, message, isError = false) {
  element.textContent = message;
  element.classList.toggle("error", isError);
}

// Call the API. Returns { body } when it worked or { error } with a message
// to show, so callers never have to deal with exceptions.
export async function callApi(url, options) {
  try {
    const response = await fetch(url, options);
    const body = await response.json().catch(() => null);
    if (response.ok && body) return { body };
    // Our own errors are a sentence; FastAPI's validation errors are a list.
    return { error: typeof body?.detail === "string" ? body.detail : TEXT.failed };
  } catch {
    return { error: TEXT.unreachable };
  }
}
