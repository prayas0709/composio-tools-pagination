"""What composio 0.36.0 does today: one page, silently.

    pip install composio pytest
    pytest -q test_defects.py
"""

from fake_client import make_tools_model


def test_fifty_slugs_return_one_page():
    model, client = make_tools_model(total=50, page_size=20)
    slugs = ["TOOL_{}".format(i) for i in range(50)]
    result = model.get_raw_composio_tools(tools=slugs)
    assert len(result) == 20
    assert len(client.tools.calls) == 1


def test_the_call_says_nothing_about_the_rest():
    """No error, no warning: the caller cannot tell that 30 tools are missing."""
    model, client = make_tools_model(total=50, page_size=20)
    slugs = ["TOOL_{}".format(i) for i in range(50)]
    result = model.get_raw_composio_tools(tools=slugs)
    returned = {tool.slug for tool in result}
    assert returned == {"TOOL_{}".format(i) for i in range(20)}
    assert "TOOL_20" not in returned


def test_the_same_happens_when_listing_by_toolkit():
    model, client = make_tools_model(total=50, page_size=20)
    result = model.get_raw_composio_tools(toolkits=["github"])
    assert len(result) == 20
    assert len(client.tools.calls) == 1
