# composio's `tools.get()` returns the first page of tools and says nothing about the rest

A reproducible defect in the Composio Python SDK (`composio` 0.36.0 on PyPI and `master` of `ComposioHQ/composio`), with a fix and tests.

## The gap

`Tools.get_raw_composio_tools` builds its answer from a single listing call:

```py
tools_list = []
if tools is not None:
    if len(tools):
        tools_list.extend(
            self._client.tools.list(
                tool_slugs=",".join(tools),
                toolkit_versions=none_to_omit(self._toolkit_versions),
            ).items          # <- one page, taken as the whole answer
        )
```

The endpoint is paginated, and its response type says so: `ToolListResponse` carries `items`, `next_cursor`, `current_page`, `total_items` and `total_pages`. The SDK reads `items` and throws the rest away, with no cursor loop and no warning.

So asking for 50 tool slugs returns the first page and nothing else:

```
requested: 50 returned: 20 api calls: 1
```

The caller has no way to notice. There is no exception, no log line, and the returned list looks like a complete answer: an agent wired to 50 tools silently gets 20, and the other 30 look like tools that were never added.

The same single call is used when listing by toolkit or by search term, so `tools.get(toolkits=["github"])` truncates the same way.

The SDK already knows the pattern. `get_raw_tool_router_meta_tools`, 62 lines below in the same file, pages through its own endpoint with a cursor:

```py
while True:
    tools_response = self._client.tool_router.session.tools(
        session_id=session_id,
        cursor=none_to_omit(cursor),
        limit=TOOL_ROUTER_SESSION_TOOLS_PAGE_LIMIT,
    )
    tools_list.extend(_normalize_tool(item) for item in tools_response.items)
    cursor = getattr(tools_response, "next_cursor", None)
    if not cursor:
        break
```

The listing path just never got the same treatment. The repository's own issue #5741 (open, filed 2026-12-07) reports it: https://github.com/ComposioHQ/composio/issues/5741

The TypeScript SDK in the same repository sidesteps it rather than fixing the pager: `getRawComposioTools` sets `limit` to 9999 when slugs are passed (`ts/packages/core/src/models/Tools.ts`). The Python path sends no limit and follows no cursor.

## Evidence

`repro.py` drives the real `Tools` model against a fake client that pages exactly like the API does (20 per page, a `next_cursor` until the list is exhausted, plus `total_items` and `total_pages` on every response):

```
$ python repro.py
requested: 50 returned: 20 api calls: 1
```

`test_defects.py` pins the same behaviour three ways: 50 slugs come back as 20 with one call, the missing slugs are absent from the result, and toolkit listing truncates identically.

## The fix

`tools-pagination.patch` adds one pager and uses it from both branches:

```diff
-                tools_list.extend(
-                    self._client.tools.list(
-                        tool_slugs=",".join(tools),
-                        toolkit_versions=none_to_omit(self._toolkit_versions),
-                    ).items
-                )
+                tools_list.extend(self._list_all_tools(tool_slugs=",".join(tools)))
```

```py
def _list_all_tools(self, **filters: t.Any) -> list:
    items: list = []
    cursor: t.Optional[str] = None
    while True:
        page = self._client.tools.list(
            cursor=none_to_omit(cursor),
            toolkit_versions=none_to_omit(self._toolkit_versions),
            **filters,
        )
        items.extend(page.items)
        cursor = getattr(page, "next_cursor", None)
        if not cursor:
            return items
```

The patch applies cleanly to `master` (`patch -p1` dry-run verified against `python/composio/core/models/tools.py`).

## Tests

Eight tests, no network, no API key:

- `test_defects.py` - three tests that pass against 0.36.0 and describe the truncation.
- `test_fixed.py` - five tests against the patched module: 50 slugs return 50 in order over three calls, an exact multiple of the page size stops without an extra call, a single page still costs one call, toolkit listing pages too, and the filters are forwarded unchanged on every page.

```
$ pytest -q test_defects.py      # stock
3 passed
$ pytest -q test_fixed.py        # stock
4 failed, 1 passed

$ pytest -q test_fixed.py        # after the patch
5 passed
```

## Limits

- The client in these tests is fake. I did not call the Composio API: no key, and the truncation is a property of the SDK's code path, not of any particular account.
- The page size of 20 comes from the issue report; the fake takes it as a parameter, so the defect reproduces at any page size. What the real API uses by default is not something I measured.
- The patch fixes the two listing paths in `get_raw_composio_tools`. If other call sites take `.items` from a listing without paging, they have the same problem and are not covered here.
- Verified against `composio` 0.36.0 from PyPI and against `master` at `e567a29` (2026-12-11), where `python/composio/core/models/tools.py` is byte-identical to the copy in the wheel. The defect is still unfixed on `master` at that commit.
- I did not change what `limit` means. The patch forwards it to every page request on the toolkit/search path, so it caps the page size rather than the total; the tools-by-slug path still sends no limit, as before. How the real API applies `limit` per page is not something I measured.

## Reproduce

```
python3 -m venv /tmp/comp && /tmp/comp/bin/pip install composio pytest
python repro.py
pytest -q test_defects.py

patch -p1 < tools-pagination.patch      # against a checkout of master
pytest -q test_fixed.py
```

MIT.
