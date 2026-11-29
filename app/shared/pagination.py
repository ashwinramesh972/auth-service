MAX_PER_PAGE = 100


def parse_list_args(args, default_sort="created_at"):
    """Reads ?page=&per_page=&sort=&order=&search= from the query string."""

    def to_int(value, default):
        try:
            return max(int(value), 1)
        except (TypeError, ValueError):
            return default

    order = args.get("order", "desc").lower()
    return {
        "page": to_int(args.get("page"), 1),
        "per_page": min(to_int(args.get("per_page"), 20), MAX_PER_PAGE),
        "sort": args.get("sort", default_sort),
        "order": order if order in ("asc", "desc") else "desc",
        "search": (args.get("search") or "").strip(),
    }


def page_meta(page):
    return {
        "page": page.page,
        "per_page": page.per_page,
        "total_pages": page.pages,
        "total_records": page.total,
    }
