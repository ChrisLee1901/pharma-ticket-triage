// The ticket travels as a JSON string in the user turn, so it cannot close its block or join the instructions.
function geminiRequest(prompt, input, responseSchema) {
  return {
    systemInstruction: { parts: [{ text: prompt }] },
    contents: [{ role: "user", parts: [{ text: JSON.stringify(input) }] }],
    generationConfig: { temperature: 0, responseMimeType: "application/json", responseSchema },
  };
}

function triageRequest(prompt, ticket) {
  const text = { type: "STRING" };
  const properties = {
    category: { type: "STRING", enum: ["account", "product", "order", "return_refund", "promotion", "payment_invoice", "consignment", "shipping", "other"] },
    urgency: { type: "STRING", enum: ["low", "normal", "high"] },
    summary: text,
    risk_flags: { type: "ARRAY", items: { type: "STRING", enum: ["medical_advice", "adverse_reaction", "legal_threat", "money_dispute", "account_locked", "human_request", "prompt_injection"] } },
    needs_account_data: { type: "BOOLEAN" },
    search_query: text,
  };
  return geminiRequest(prompt, { ticket }, { type: "OBJECT", properties, required: Object.keys(properties) });
}

function draftRequest(prompt, ticket, passages) {
  const properties = {
    can_answer: { type: "BOOLEAN" },
    reply: { type: "STRING" },
    cited_ids: { type: "ARRAY", items: { type: "STRING" } },
  };
  const input = { ticket, passages: passages.map(({ id, title, body }) => ({ id, title, body })) };
  return geminiRequest(prompt, input, { type: "OBJECT", properties, required: Object.keys(properties) });
}
