from agent.planner import parse_goal


def test_parse_click_goal():
    plan = parse_goal("click pricing page", "https://example.com")
    types = [s["type"] for s in plan.steps]
    assert types[0] == "goto"
    assert "click" in types


def test_parse_fill_goal():
    plan = parse_goal('fill email "a@b.com" password secret submit login', "https://x.com")
    fill = next(s for s in plan.steps if s["type"] == "fill")
    assert fill["fields"]["email"] == "a@b.com"
    assert fill["submit"] == "submit"


def test_extract_step():
    plan = parse_goal("harvest all links on page", "https://example.com")
    assert any(s["type"] == "extract" for s in plan.steps)
