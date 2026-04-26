def get_classification_prompt(url: str, context: str | None, backlink: str | None = None) -> str:
    prompt = f"""
You are an expert security analyst specializing in identifying malicious URLs, phishing attempts, and deceptive web content.
Your task is to analyze the following URL and its surrounding context to determine if it's safe or poses a threat.

URL to analyze: {url}
"""
    if backlink:
        prompt += f"\nReferring Page (Backlink): {backlink}\n"
        
    if context:
        prompt += f"\nContext (text found around the link on the referring page):\n{context}\n"
        
    prompt += """
Consider the following when making your decision:
1. URL structure (look for typosquatting, suspicious subdomains, or unusual TLDs).
2. Consistency between the URL and the provided context.
3. Common phishing patterns.
4. Perceived legitimacy of the destination.

Return your analysis strictly in the following JSON format:
{
  "verdict": "SAFE" | "SUSPICIOUS" | "DANGEROUS",
  "confidence": 0.0 to 1.0,
  "rationale": "A detailed explanation of the security flags or lack thereof",
  "relevancy": 0.0 to 1.0 (how relevant the page content/URL is to the context),
  "validity": 0.0 to 1.0 (your confidence that the destination is a legitimate, non-deceptive site),
  "heuristics_score": 0.0 to 1.0 (your calculated threat score based on common patterns),
  "brief_report": "A 1-2 sentence summary for the user about this link's safety"
}
"""
    return prompt
