"""After the patch: every page is collected.

    patch -p1 < tools-pagination.patch
    pip install -e python/
    pytest -q test_fixed.py
"""

from fake_client import make_tools_model


def test_fifty_slugs_return_fifty():
    model, client = make_tools_model(total=50, page_size=20)
    slugs = ["TOOL_{}".format(i) for i in range(50)]
    result = model.get_raw_composio_tools(tools=slugs)
    assert len(result) == 50
    assert len(client.tools.calls) == 3
    assert [tool.slug for tool in result] == slugs


def test_an_exact_multiple_of_the_page_size_does_not_loop():
    model, client = make_tools_model(total=40, page_size=20)
    slugs = ["TOOL_{}".format(i) for i in range(40)]
    result = model.get_raw_composio_tools(tools=slugs)
    assert len(result) == 40
    assert len(client.tools.calls) == 2


def test_a_single_page_still_costs_one_call():
    model, client = make_tools_model(total=5, page_size=20)
    result = model.get_raw_composio_tools(tools=["TOOL_0", "TOOL_1"])
    assert len(result) == 5
    assert len(client.tools.calls) == 1


def test_toolkit_listing_pages_too():
    model, client = make_tools_model(total=50, page_size=20)
    result = model.get_raw_composio_tools(toolkits=["github"])
    assert len(result) == 50
    assert len(client.tools.calls) == 3


def test_filters_are_forwarded_on_every_page():
    model, client = make_tools_model(total=50, page_size=20)
    model.get_raw_composio_tools(tools=["A", "B", "C"])
    assert client.tools.calls[0]["kwargs"]["tool_slugs"] == "A,B,C"
    assert client.tools.calls[1]["kwargs"]["tool_slugs"] == "A,B,C"
