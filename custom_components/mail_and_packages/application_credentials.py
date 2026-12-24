"""Application credentials for Mail and Packages."""

import re
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

from homeassistant.components.application_credentials import (
    AuthImplementation,
    AuthorizationServer,
    ClientCredential,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_entry_oauth2_flow

from .const import AUTH_TYPE_OAUTH_MICROSOFT, DOMAIN

OAUTH_SERVERS = {
    "oauth2_microsoft": AuthorizationServer(
        authorize_url="https://login.microsoftonline.com/common/oauth2/v2.0/authorize",
        token_url="https://login.microsoftonline.com/common/oauth2/v2.0/token",
    ),
    "oauth2_google": AuthorizationServer(
        authorize_url="https://accounts.google.com/o/oauth2/v2/auth",
        token_url="https://oauth2.googleapis.com/token",
    ),
}


# Home Assistant creates a fresh implementation from application credentials
# while resolving a flow or an existing entry. Keep the parameters local to
# that task rather than storing the last selected provider/tenant globally.
_OAUTH_CONFIGURATION: ContextVar[tuple[str, str] | None] = ContextVar(
    "mail_and_packages_oauth_configuration", default=None
)


def normalize_microsoft_tenant_id(value: str) -> str:
    """Return a canonical tenant ID, or an empty string for the common endpoint."""
    if not isinstance(value, str):
        # Keep malformed input on the same validation-error path as invalid GUIDs.
        raise ValueError("Invalid Microsoft tenant ID")  # noqa: TRY004
    value = value.strip().lower()
    if not value:
        return ""
    if not re.fullmatch(
        r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
        value,
    ):
        raise ValueError("Invalid Microsoft tenant ID")
    return value


@contextmanager
def oauth_configuration(provider: str, tenant_id: str = "") -> Iterator[None]:
    """Scope OAuth implementation selection to one flow or existing entry."""
    tenant = (
        normalize_microsoft_tenant_id(tenant_id)
        if provider == AUTH_TYPE_OAUTH_MICROSOFT
        else ""
    )
    token = _OAUTH_CONFIGURATION.set((provider, tenant))
    try:
        yield
    finally:
        _OAUTH_CONFIGURATION.reset(token)


async def async_get_auth_implementation(
    hass: HomeAssistant,
    auth_domain: str,
    credential: ClientCredential,
) -> config_entry_oauth2_flow.AbstractOAuth2Implementation:
    """Return auth implementation based on provider selected in config flow."""
    configuration = _OAUTH_CONFIGURATION.get()
    if configuration is None:
        # Compatibility for callers outside the integration's scoped flows.
        # Never use a tenant from another config entry.
        provider = hass.data.get(DOMAIN, {}).get("oauth_provider")
        tenant = ""
    else:
        provider, tenant = configuration
    server = OAUTH_SERVERS[provider]
    if provider == AUTH_TYPE_OAUTH_MICROSOFT and tenant:
        base_url = f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0"
        server = AuthorizationServer(
            authorize_url=f"{base_url}/authorize",
            token_url=f"{base_url}/token",
        )

    return AuthImplementation(
        hass,
        auth_domain,
        credential,
        server,
    )
