from app.intelligence import employer, norm, propose
def test_amazon_employer():
    assert employer(
        "noreply@mail.amazon.jobs",
        "Thank you for applying"
    ) == "Amazon"
def test_cloudflare_employer():
    assert employer(
        "no-reply@cloudflare.com",
        "Thank you for applying"
    ) == "Cloudflare"
def test_company_normalization():
    assert norm("Western Digital") == norm("western-digital")
def test_unresolved_employer():
    assert employer(
        "no-reply@us.greenhouse-mail.io",
        "Application received"
    ) == ""
def test_application_matching():
    email = {
        "sender": "noreply@mail.amazon.jobs",
        "subject": "Software Engineer Intern"
    }
    applications = [
        {"id": 1, "company": "Amazon",
         "role": "Software Engineer Intern"},
        {"id": 2, "company": "Cloudflare",
         "role": "Software Engineer Intern"}
    ]
    result = propose(email, applications)
    assert result["company"] == "Amazon"
    assert len(result["candidates"]) == 1
    assert result["candidates"][0]["id"] == 1
def test_missing_application():
    email = {
        "sender": "no-reply@cloudflare.com",
        "subject": "Thank you for applying"
    }
    result = propose(email, [])
    assert result["candidates"] == []
