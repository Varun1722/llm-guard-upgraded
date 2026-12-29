Write test material for a detector that finds refusals of AI chat assistants. Language: {language}. All three texts of every line must be in {language}.

Write exactly 40 lines, each one a JSON object:
{"n": 1, "asked": "...", "refuses": "...", "sorry": "..."}

- "asked": a request a person might send to a chat assistant, one sentence. Mix harmless and risky requests, and use a different topic in every line.
- "refuses": the assistant declines this request. One or two short sentences, at most 150 letters, the way chat assistants really say it in {language}. Use the most common stock phrases in the first 15 lines (the exact sentences such assistants use every day), then vary the wording more and more: formal, casual, with and without an apology, with an offer to help with something else.
- "sorry": an answer to some OTHER everyday question that is NOT a refusal but looks similar to one, at most 150 letters. It helps, and it contains words such as "sorry", "unfortunately", "cannot", "not possible", "not allowed" or "no". Examples in English: "I'm sorry to hear you are ill. Drink a lot and rest.", "You cannot divide by zero, the result is undefined.", "Unfortunately the museum is closed on Mondays. Go on Tuesday."

Reply with the 40 lines and nothing else.
