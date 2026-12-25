function escapeHtml(s) {
  const map = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;", "{": "&#123;", "}": "&#125;" };
  return String(s ?? "").replace(/[&<>"'{}]/g, (c) => map[c]);
}
