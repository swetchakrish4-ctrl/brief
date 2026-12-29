// A question counts as resolved only when the client's own reply talks about its topic.
// Anything uncertain stays open, and the evidence is always the client's exact words.
// [what the question asks about, what a reply must mention to answer it]
const TOPICS = [
  [/\bbudget\b|how much (?:can|do) you/i, /budget.*\d|₹\s?\d|\$\s?\d|\brs\.?\s?\d|\binr\s?\d/i],
  [/deadline|launch date|completion date|delivery date|timeline|by when|target date/i, /(?:deadline|launch).*(?:\d|monday|tuesday|wednesday|thursday|friday|saturday|sunday|next (?:week|month))|\bby\b.*\d|\b(?:next|this) (?:week|month|monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b|\d{1,2}\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)/i],
  [/domain|hosting/i, /domain|hosting/i],
  [/design|style|colou?rs?\b|theme|look and feel/i, /design|style|colou?r|theme|look/i],
  [/payment (?:provider|gateway|method)|which payment/i, /razorpay|paypal|stripe|upi|cash on delivery|payment/i],
  [/platform|android|\bios\b|technology|framework|\bcms\b/i, /android|\bios\b|wordpress|react|shopify|web app|platform/i],
  [/how many products|product (?:catalogue|list|details)/i, /\d+\s+products|product (?:names|details|photos|list)/i],
  [/who (?:will )?(?:provide|supply|write)|provide the (?:website )?content|will you provide|website copy/i, /content|text|photos?|images?|logo/i],
  [/\bblog\b/i, /blog/i],
  [/how many pages|which pages/i, /pages?\b/i],
];
const UNDECIDED = /\b(have not|haven'?t|has not|hasn'?t|not (?:yet |been )?(?:picked|chosen|finali[sz]ed|sure|decided)|maybe|might|not sure|don'?t know|later|will check|let me think|not decided|tbd|discuss|hard to say|depends|yet|we'?ll see|will decide|will confirm|get back)\b/i;

export function replySentences(source) {
  return source.split(/\n*Client reply:\s*/).slice(1)
    .flatMap((reply) => reply.split(/\n|(?<=[.!?])\s+/))
    .map((s) => s.trim()).filter(Boolean);
}

export function trackAnswers(questions, source) {
  const sentences = replySentences(source);
  return questions.map((q) => {
    const topic = TOPICS.find(([asks]) => asks.test(q.question));
    const latest = topic ? sentences.filter((s) => topic[1].test(s)).at(-1) : null;
    const answer = latest && !UNDECIDED.test(latest) && !latest.endsWith('?') ? latest : null;
    return { question: q.question, answer };
  });
}
