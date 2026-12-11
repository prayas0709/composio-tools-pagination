"""A fake composio client that pages its tool listing the way the real API does."""

from types import SimpleNamespace


class FakeToolsAPI:
    def __init__(self, total=50, page_size=20):
        self.total = total
        self.page_size = page_size
        self.calls = []

    def list(self, **kwargs):
        cursor = kwargs.get("cursor")
        start = int(cursor) if isinstance(cursor, str) and cursor.isdigit() else 0
        stop = min(start + self.page_size, self.total)
        items = [
            SimpleNamespace(
                slug="TOOL_{}".format(i),
                name="Tool {}".format(i),
                description="",
                input_parameters={},
                toolkit=None,
            )
            for i in range(start, stop)
        ]
        next_cursor = str(stop) if stop < self.total else None
        self.calls.append({"cursor": cursor, "kwargs": kwargs, "returned": len(items)})
        return SimpleNamespace(
            items=items,
            next_cursor=next_cursor,
            current_page=(start // self.page_size) + 1,
            total_items=self.total,
            total_pages=(self.total + self.page_size - 1) // self.page_size,
        )


class FakeClient:
    def __init__(self, total=50, page_size=20):
        self.tools = FakeToolsAPI(total=total, page_size=page_size)
        self.provider = "test"


def make_tools_model(total=50, page_size=20):
    from composio.core.models.tools import Tools

    model = Tools.__new__(Tools)
    client = FakeClient(total=total, page_size=page_size)
    model._client = client
    model._toolkit_versions = None
    return model, client
