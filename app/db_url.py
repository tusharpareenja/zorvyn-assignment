"""Normalize PostgreSQL URLs for SQLAlchemy + asyncpg (Neon, etc.)."""

from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit


def sanitize_postgres_async_url(raw: str) -> tuple[str, bool]:
    """
    Returns (sqlalchemy_async_url, use_ssl).

    Strips query params that break asyncpg when passed as connect kwargs (sslmode,
    channel_binding, …). Does not put ssl=true in the URL — use connect_args instead.
    """
    url = raw.strip()
    if url.startswith("postgresql://"):
        url = "postgresql+asyncpg://" + url.removeprefix("postgresql://")
    elif url.startswith("postgres://"):
        url = "postgresql+asyncpg://" + url.removeprefix("postgres://")
    elif not url.startswith("postgresql+asyncpg://"):
        raise ValueError(
            "DATABASE_URL must be a PostgreSQL URL "
            "(postgresql://, postgres://, or postgresql+asyncpg://)"
        )

    parts = urlsplit(url)
    pairs = parse_qsl(parts.query, keep_blank_values=True)
    want_ssl = False
    kept: list[tuple[str, str]] = []

    for key, val in pairs:
        lk = key.lower()
        if lk == "sslmode":
            if val.lower() in (
                "require",
                "verify-ca",
                "verify-full",
                "prefer",
                "allow",
            ):
                want_ssl = True
            continue
        if lk == "channel_binding":
            want_ssl = True
            continue
        if lk in ("gssencmode", "target_session_attrs"):
            continue
        if lk == "ssl":
            if val.lower() in ("1", "true", "yes", "on"):
                want_ssl = True
            continue
        kept.append((key, val))

    hostport = parts.netloc.rsplit("@", 1)[-1].lower()
    if ".neon.tech" in hostport:
        want_ssl = True

    query = urlencode(kept)
    clean = urlunsplit((parts.scheme, parts.netloc, parts.path, query, parts.fragment))
    return clean, want_ssl
