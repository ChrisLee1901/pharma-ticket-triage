// BM25 over single words and adjacent word pairs. Pairs matter in Vietnamese, where most words are
// two syllables: "hoá đơn" (invoice) and "đơn hàng" (order) share "đơn" but no pair.
// shortcut: scores every passage in memory, fine for a few hundred; use a search index beyond that.
function rankPassages({ passages, query }) {
  const terms = (text) => {
    const words = text.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase().replace(/đ/g, "d").match(/[\p{L}\p{N}]+/gu) ?? [];
    return [...words, ...words.slice(1).map((word, i) => `${words[i]} ${word}`)];
  };
  const docs = passages.map((passage) => {
    const all = terms(`${passage.title}\n${passage.title}\n${passage.body}`);
    const count = new Map();
    for (const t of all) count.set(t, (count.get(t) ?? 0) + 1);
    return { passage, count, size: all.length };
  });
  const averageSize = docs.reduce((sum, d) => sum + d.size, 0) / docs.length;
  const weights = [...new Set(terms(query))].map((term) => {
    const n = docs.filter((d) => d.count.has(term)).length;
    return [term, Math.log(1 + (docs.length - n + 0.5) / (n + 0.5))];
  });
  const score = ({ count, size }) => weights.reduce((sum, [term, weight]) => {
    const f = count.get(term) ?? 0;
    return sum + (weight * f * 2.2) / (f + 1.2 * (0.5 + (0.5 * size) / averageSize));
  }, 0);
  return docs.map((d) => ({ ...d.passage, score: score(d) })).filter((p) => p.score > 0)
    .sort((a, b) => b.score - a.score || (a.id < b.id ? -1 : 1));
}

// Searches once per question, plus once with the whole ticket, and takes turns between the lists so
// that a long question cannot push out the passage for a short one.
function searchPassages({ passages, queries, ticketText, limit = 6 }) {
  const lists = [...queries, ticketText].map((query) => rankPassages({ passages, query }));
  const found = new Map();
  for (let i = 0; i < limit; i++) {
    for (const list of lists) if (list[i] && found.size < limit) found.set(list[i].id, list[i]);
  }
  return [...found.values()];
}
