import pytest
from localresearch import config
from localresearch.profiles import (ProfileError, load_profiles, build_sources, check_names, describe)
from localresearch.sources.searxng_adapter import SearXNG
from localresearch.sources.pubmed import PubMed, DEFAULT_PREFER
from localresearch.sources.wikidoc import WikiDoc

def test_default_profiles_load_and_cover_expected_names():
    p = load_profiles(config.PROFILES_DEFAULT)
    assert {"general", "wiki", "medical", "medizin", "science", "news", "deutsch"} <= set(p)
    assert "medizin" in describe(p)

def test_build_sources_from_profile():
    p = load_profiles(config.PROFILES_DEFAULT)
    srcs = build_sources("medizin", p)
    assert any(isinstance(s, PubMed) for s in srcs)
    assert any(isinstance(s, WikiDoc) for s in srcs)
    assert any(isinstance(s, SearXNG) for s in srcs)

def test_override_replaces_only_searxng_sources():
    p = load_profiles(config.PROFILES_DEFAULT)
    srcs = build_sources("medizin", p, engines=["pubmed", "semantic scholar"])
    sx = [s for s in srcs if isinstance(s, SearXNG)]
    assert len(sx) == 1 and sx[0].engines == ["pubmed", "semantic scholar"]
    assert any(isinstance(s, PubMed) for s in srcs)

def test_unknown_profile_lists_available():
    p = load_profiles(config.PROFILES_DEFAULT)
    with pytest.raises(ProfileError) as e:
        build_sources("gibtsnicht", p)
    assert "general" in str(e.value)

def test_override_validated_against_available():
    p = load_profiles(config.PROFILES_DEFAULT)
    av = {"engines": {"wikipedia": {}, "pubmed": {}}, "categories": {"general", "science"}}
    build_sources("general", p, engines=["wikipedia"], available=av)
    with pytest.raises(ProfileError):
        build_sources("general", p, engines=["evil-engine"], available=av)
    with pytest.raises(ProfileError):
        build_sources("general", p, categories=["nope"], available=av)

@pytest.mark.parametrize("bad", [["a;b"], ["../x"], ["x&engines=y"], [""], [], ["n"] * 11, "a,b&c"])
def test_check_names_rejects_bad_input(bad):
    with pytest.raises(ProfileError):
        check_names(bad, "engines")

def test_check_names_accepts_comma_string_and_spaces():
    assert check_names("wikipedia, semantic scholar", "engines") == ["wikipedia", "semantic scholar"]

def test_invalid_user_file(tmp_path):
    f = tmp_path / "p.yml"
    f.write_text("profiles:\n  x:\n    sources:\n      - {type: shell, cmd: ls}\n")
    with pytest.raises(ProfileError):
        load_profiles(f)
    f.write_text("profiles: [unclosed")
    with pytest.raises(ProfileError):
        load_profiles(f)

def _pm(prefer_yaml, tmp_path):
    f = tmp_path / "p.yml"
    f.write_text("profiles:\n  x:\n    sources:\n      - {type: pubmed%s}\n" % prefer_yaml)
    return build_sources("x", load_profiles(f))[0]

def test_pubmed_prefer_default_custom_and_off(tmp_path):
    assert _pm("", tmp_path).prefer == DEFAULT_PREFER
    assert _pm(", prefer: [Randomized Controlled Trial]", tmp_path).prefer == ["Randomized Controlled Trial"]
    assert _pm(", prefer: []", tmp_path).prefer == []

def test_wikidoc_audience_validated(tmp_path):
    f = tmp_path / "p.yml"
    f.write_text("profiles:\n  x:\n    sources:\n      - {type: wikidoc, audience: evil}\n")
    with pytest.raises(ProfileError):
        load_profiles(f)

def test_pubmed_prefer_rejects_injection(tmp_path):
    f = tmp_path / "p.yml"
    f.write_text("profiles:\n  x:\n    sources:\n      - {type: pubmed, prefer: ['a\" OR 1']}\n")
    with pytest.raises(ProfileError):
        load_profiles(f)
