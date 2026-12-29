// The AI provider's free tier rate-limits bursts, so wait and try again.
export async function withRetry(call, waits = [8000, 20000, 35000]) {
  for (let attempt = 0; ; attempt += 1) {
    try {
      return await call();
    } catch (error) {
      if (error?.status !== 429 || attempt >= waits.length) throw error;
      await new Promise((resolve) => setTimeout(resolve, waits[attempt]));
    }
  }
}
