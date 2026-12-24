"""Tests for application_credentials.py."""

import asyncio
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.components.application_credentials import ClientCredential
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.mail_and_packages.application_credentials import (
    async_get_auth_implementation,
    normalize_microsoft_tenant_id,
    oauth_configuration,
)
from custom_components.mail_and_packages.config_flow import MailAndPackagesFlowHandler
from custom_components.mail_and_packages.const import DOMAIN


@pytest.mark.asyncio
async def test_async_get_auth_implementation(hass):
    """Test getting application credentials auth implementation."""
    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN]["oauth_provider"] = "oauth2_microsoft"

    cred = ClientCredential("id", "secret")
    impl = await async_get_auth_implementation(hass, DOMAIN, cred)

    # Verify we can successfully get an AuthImplementation for the integration
    assert impl.domain == DOMAIN


TENANT_A = "12345678-1234-4321-abcd-123456789abc"
TENANT_B = "87654321-4321-1234-abcd-abcdef123456"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("", ""),
        ("  ", ""),
        (TENANT_A.upper(), TENANT_A),
    ],
)
def test_normalize_tenant(value, expected):
    """Accept blank or canonical tenant IDs."""
    assert normalize_microsoft_tenant_id(value) == expected


@pytest.mark.parametrize(
    "value",
    [
        "common",
        "example.com",
        "../other",
        "https://example.com",
        TENANT_A + "/token",
        "not-a-guid",
        None,
    ],
)
def test_invalid_tenant(value):
    """Reject malformed tenant paths before constructing either endpoint."""
    with pytest.raises(ValueError):
        normalize_microsoft_tenant_id(value)


@pytest.mark.asyncio
async def test_scoped_oauth_endpoints(hass):
    """Different flows cannot override each other's provider or tenant."""
    cred = ClientCredential("id", "secret")

    async def endpoints(provider, tenant):
        with oauth_configuration(provider, tenant):
            await asyncio.sleep(0)
            impl = await async_get_auth_implementation(hass, DOMAIN, cred)
            assert impl.domain == DOMAIN
            assert impl.client_id == "id"
            return impl.authorize_url, impl.token_url

    results = await asyncio.gather(
        endpoints("oauth2_microsoft", TENANT_A),
        endpoints("oauth2_microsoft", TENANT_B),
        endpoints("oauth2_microsoft", ""),
        endpoints("oauth2_google", TENANT_A),
    )
    for actual, tenant in zip(results[:3], (TENANT_A, TENANT_B, "common"), strict=True):
        base = f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0"
        assert actual == (f"{base}/authorize", f"{base}/token")
    assert results[3] == (
        "https://accounts.google.com/o/oauth2/v2/auth",
        "https://oauth2.googleapis.com/token",
    )

    # A failed lookup must not leave the previous tenant selected.
    with oauth_configuration("oauth2_microsoft", TENANT_A):
        with (
            pytest.raises(RuntimeError),
            oauth_configuration("oauth2_microsoft", TENANT_B),
        ):
            raise RuntimeError("test")
        impl = await async_get_auth_implementation(hass, DOMAIN, cred)
        assert TENANT_A in impl.token_url


@pytest.mark.asyncio
async def test_tenant_change_reauthorizes_existing_entry(hass):
    """Changing tenants forces authorization without replacing the entry."""
    data = {
        "host": "outlook.office365.com",
        "username": "test@example.com",
        "auth_type": "oauth2_microsoft",
        "microsoft_tenant_id": TENANT_A,
        "token": {"access_token": "old"},
    }
    entry = MockConfigEntry(domain=DOMAIN, data=data)
    entry.add_to_hass(hass)
    flow = MailAndPackagesFlowHandler()
    flow.hass = hass
    flow._entry = entry
    flow._data = dict(data)
    with (
        patch.object(flow, "_async_valid_oauth_token", AsyncMock()) as check,
        patch.object(
            flow,
            "async_step_pick_implementation",
            AsyncMock(return_value={"type": "external"}),
        ) as pick,
    ):
        await flow.async_step_reconfig_imap({"microsoft_tenant_id": TENANT_B})
        check.assert_not_awaited()
        pick.assert_awaited_once()
        assert entry.data["microsoft_tenant_id"] == TENANT_A
        assert flow._data["microsoft_tenant_id"] == TENANT_B

    # Reject invalid paths without attempting OAuth.
    with (
        patch.object(flow, "_show_reconfig_imap_form", AsyncMock()),
        patch.object(flow, "async_step_pick_implementation", AsyncMock()) as pick,
    ):
        await flow.async_step_reconfig_imap({"microsoft_tenant_id": "../other"})
        pick.assert_not_awaited()
        assert flow._errors["microsoft_tenant_id"] == "invalid_microsoft_tenant_id"


@pytest.mark.asyncio
async def test_existing_entry_uses_saved_tenant(hass):
    """Resolve an existing entry's refresh implementation with its stored tenant."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "auth_type": "oauth2_microsoft",
            "microsoft_tenant_id": TENANT_B,
            "token": {"access_token": "x"},
        },
    )
    entry.add_to_hass(hass)
    flow = MailAndPackagesFlowHandler()
    flow.hass = hass
    flow._entry = entry
    cred = ClientCredential("id", "secret")

    async def resolve(hass, config_entry):
        assert config_entry is entry
        impl = await async_get_auth_implementation(hass, DOMAIN, cred)
        assert impl.token_url == (
            f"https://login.microsoftonline.com/{TENANT_B}/oauth2/v2.0/token"
        )
        return impl

    session = AsyncMock()
    session.token = {"access_token": "refreshed"}
    with (
        patch(
            "custom_components.mail_and_packages.config_flow."
            "config_entry_oauth2_flow.async_get_config_entry_implementation",
            side_effect=resolve,
        ) as get_impl,
        patch(
            "custom_components.mail_and_packages.config_flow."
            "config_entry_oauth2_flow.OAuth2Session",
            return_value=session,
        ),
    ):
        assert await flow._async_valid_oauth_token("oauth2_microsoft") == session.token
        get_impl.assert_awaited_once()
        session.async_ensure_token_valid.assert_awaited_once()
