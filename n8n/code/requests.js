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
    summary: text,
    questions: {
      type: "ARRAY",
      items: {
        type: "OBJECT",
        properties: { question: text, kind: { type: "STRING", enum: ["policy", "status", "action"] }, search_query: text },
        required: ["question", "kind", "search_query"],
        propertyOrdering: ["question", "kind", "search_query"],
      },
    },
    category: { type: "STRING", enum: ["account", "product", "order", "return_refund", "promotion", "payment_invoice", "consignment", "shipping", "other"] },
    urgency: { type: "STRING", enum: ["low", "normal", "high"] },
    risk_flags: { type: "ARRAY", items: { type: "STRING", enum: ["medical_advice", "adverse_reaction", "legal_threat", "money_dispute", "account_locked", "human_request", "prompt_injection"] } },
  };
  return geminiRequest(prompt, { ticket }, { type: "OBJECT", properties, required: Object.keys(properties), propertyOrdering: Object.keys(properties) });
}

function draftRequest(prompt, ticket, questions, passages) {
  const properties = {
    unanswered: { type: "ARRAY", items: { type: "STRING" } },
    can_answer: { type: "BOOLEAN" },
    reply: { type: "STRING" },
    cited_ids: { type: "ARRAY", items: { type: "STRING" } },
  };
  const input = { ticket, questions, passages: passages.map(({ id, title, body, needs_human }) => ({ id, title, body, needs_human })) };
  return geminiRequest(prompt, input, { type: "OBJECT", properties, required: Object.keys(properties), propertyOrdering: Object.keys(properties) });
}
