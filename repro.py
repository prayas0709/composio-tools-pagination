"""Ask composio for 50 tools and count what comes back."""

from fake_client import make_tools_model

model, client = make_tools_model(total=50, page_size=20)
slugs = ["TOOL_{}".format(i) for i in range(50)]
result = model.get_raw_composio_tools(tools=slugs)
print("requested: {} returned: {} api calls: {}".format(len(slugs), len(result), len(client.tools.calls)))
