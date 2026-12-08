from localresearch.expand_queries import expand_queries


def test_expand_queries_adds_glossary_terms(monkeypatch):
    monkeypatch.setattr(
        "localresearch.expand_queries.load_profiles",
        lambda: {
            "medizin": {
                "glossary": {"bcc": "basal cell carcinoma"},
                "synonyms": {},
            }
        },
    )
    out = expand_queries(["bcc treatment"], "medizin")
    assert "basal cell carcinoma" in " ".join(out).lower()