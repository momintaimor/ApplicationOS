import re
from email.utils import parseaddr
KNOWN_DOMAINS = {
    "amazon.jobs": "Amazon",
    "amazon.com": "Amazon",
    "cloudflare.com": "Cloudflare",
    "pdtpartners.com": "PDT Partners",
    "sharkninja.com": "SharkNinja",
    "idtech.com": "iD Tech",
    "janestreet.com": "Jane Street",
    "minervahumanoids.com": "Minerva Humanoids",
    "westerndigital.com": "Western Digital",
    "zotecpartners.com": "Zotec Partners",
    "bedrockrobotics.com": "Bedrock Robotics"
}
ATS_DOMAINS = [
    "greenhouse-mail.io",
    "greenhouse.io",
    "ashbyhq.com",
    "smartrecruiters.com",
    "applytojob.com",
    "workday.com",
    "myworkday.com",
    "lever.co",
    "icims.com"
]
def identify_employer(sender, subject):
    name, address = parseaddr(sender)
    domain = address.lower().split("@")[-1]
    for known, company in KNOWN_DOMAINS.items():
        if domain == known or domain.endswith("." + known):
            return company, "High"
    pattern = r"(?:thank you|thanks)\s+for\s+applying\s+to\s+(.+)"
    match = re.search(pattern, subject, re.IGNORECASE)
    if match:
        company = match.group(1).strip(" !.")
        return company, "Medium"
    if name:
        cleaned = re.sub(
            r"\s+(Hiring Team|Recruiting Team|Talent Acquisition|Careers)$",
            "",
            name,
            flags=re.IGNORECASE
        ).strip()
        generic = [
            "noreply", "no-reply", "recruiting",
            "careers", "notifications", "greenhouse",
            "ashby", "smartrecruiters", "hiring team"
        ]
        if cleaned and cleaned.lower() not in generic:
            return cleaned, "Medium"
    for ats in ATS_DOMAINS:
        if domain == ats or domain.endswith("." + ats):
            return "Unknown Employer", "Unresolved"
    return "Unknown Employer", "Unresolved"
if __name__ == "__main__":
    examples = [
        ("noreply@mail.amazon.jobs", "Thank you for applying"),
        ("no-reply@cloudflare.com", "Thank You for Applying!"),
        ("Bedrock Robotics Hiring Team <no-reply@ashbyhq.com>",
         "Thanks For Applying To Bedrock Robotics"),
        ("notification@smartrecruiters.com",
         "Thank you for applying to Western Digital"),
        ("no-reply@us.greenhouse-mail.io",
         "We received your application")
    ]
    for sender, subject in examples:
        company, confidence = identify_employer(sender, subject)
        print(f"{company} | Confidence: {confidence}")
