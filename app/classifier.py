import re
RULES = {
    "Rejection": [
        "not moving forward",
        "other candidates",
        "unfortunately",
        "not selected",
        "unable to offer"
    ],
    "Offer": [
        "offer letter",
        "pleased to offer",
        "employment offer"
    ],
    "Assessment": [
        "hackerrank",
        "codesignal",
        "hirevue",
        "coding assessment",
        "online assessment",
        "coding challenge",
        "technical assessment",
        "teaching demo"
    ],
    "Interview": [
        "interview invitation",
        "schedule an interview",
        "interview availability",
        "phone screen"
    ],
    "Confirmation": [
        "application received",
        "thank you for applying",
        "application submitted",
        "received your application"
    ],
    "Recruiter": [
        "recruiter",
        "talent acquisition",
        "recruiting team"
    ]
}
def classify_email(subject, body=""):
    text = (subject + " " + body).lower()
    for category, keywords in RULES.items():
        for keyword in keywords:
            if keyword in text:
                return category
    return "Unclassified"
def extract_deadline(text):
    pattern = (
        r"(?:deadline|due by|complete by|submit by)"
        r"\s*:?\s*([^\n.]{1,80})"
    )
    match = re.search(pattern, text, re.IGNORECASE)
    return match.group(1).strip() if match else None
if __name__ == "__main__":
    examples = [
        "Thank you for applying to Jane Street",
        "Complete your HackerRank assessment",
        "Schedule an interview with our team",
        "Unfortunately, we are not moving forward",
        "Your employment offer"
    ]
    for example in examples:
        print(classify_email(example), "-", example)
