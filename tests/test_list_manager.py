"""List manager — one list per entry, and the stale device handling."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.dispatcher import async_dispatcher_send
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.pantrist.api import PantristApiError, PantristAuthError
from custom_components.pantrist.const import CONF_LIST_ID, DOMAIN
from custom_components.pantrist.coordinator import PantristCoordinator
from custom_components.pantrist.list_manager import (
    PantristListManager,
    signal_list_deleted,
    signal_list_renamed,
)

from .conftest import LIST_ID, LIST_NAME

OTHER_ID = "22222222-2222-4222-8222-222222222222"
MINE = {"id": LIST_ID, "name": LIST_NAME}
OTHER = {"id": OTHER_ID, "name": "Second"}


@pytest.fixture(autouse=True)
def _bypass_first_refresh_state_guard():
    """``async_config_entry_first_refresh`` insists the entry is in setup state,
    which we deliberately bypass when unit-testing the manager directly.
    Route the call through the unguarded ``async_refresh`` instead.
    """
    with patch.object(
        PantristCoordinator,
        "async_config_entry_first_refresh",
        new=PantristCoordinator.async_refresh,
    ):
        yield


async def _manager(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    mock_api: MagicMock,
    lists: list[dict[str, str]],
) -> PantristListManager:
    entry.add_to_hass(hass)
    mock_api.get_lists = AsyncMock(return_value=lists)
    manager = PantristListManager(hass, entry, mock_api)
    await manager.async_initial_setup()
    return manager


def _device(hass: HomeAssistant, entry: MockConfigEntry) -> dr.DeviceEntry | None:
    return dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, LIST_ID), entry.entry_id
    )


def _register_device(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, LIST_ID)},
        name=LIST_NAME,
    )


@pytest.mark.usefixtures("mock_oauth_session", "mock_socketio")
async def test_an_entry_is_its_list_and_no_other(
    hass: HomeAssistant, config_entry: MockConfigEntry, mock_api: MagicMock
) -> None:
    manager = await _manager(hass, config_entry, mock_api, [OTHER, MINE])

    assert list(manager) == [LIST_ID]
    assert len(manager) == 1
    assert LIST_ID in manager
    assert OTHER_ID not in manager
    assert manager[LIST_ID].list_name == LIST_NAME
    assert list(manager.keys()) == [LIST_ID]
    assert [coord.list_id for coord in manager.values()] == [LIST_ID]
    assert dict(manager.items()) == manager.coordinators
    assert manager.api is mock_api
    await manager.async_shutdown()


@pytest.mark.usefixtures("mock_oauth_session", "mock_socketio")
async def test_the_list_id_of_the_token_counts_too(
    hass: HomeAssistant, config_entry: MockConfigEntry, mock_api: MagicMock
) -> None:
    """Entries from before ``CONF_LIST_ID`` carry the list in the token only."""
    data = {k: v for k, v in config_entry.data.items() if k != CONF_LIST_ID}
    entry = MockConfigEntry(domain=DOMAIN, unique_id=LIST_ID, data=data)

    manager = await _manager(hass, entry, mock_api, [MINE])

    assert list(manager) == [LIST_ID]
    await manager.async_shutdown()


@pytest.mark.usefixtures("mock_oauth_session", "mock_socketio")
async def test_reads_the_name_from_the_settings(
    hass: HomeAssistant, config_entry: MockConfigEntry, mock_api: MagicMock
) -> None:
    manager = await _manager(
        hass, config_entry, mock_api, [{"uuid": LIST_ID, "settings": {"name": "Zuhause"}}]
    )

    assert manager[LIST_ID].list_name == "Zuhause"
    await manager.async_shutdown()


@pytest.mark.usefixtures("mock_oauth_session", "mock_socketio")
@pytest.mark.parametrize("lists", [[], [OTHER]])
async def test_setup_fails_without_the_list(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    mock_api: MagicMock,
    lists: list[dict[str, str]],
) -> None:
    config_entry.add_to_hass(hass)
    mock_api.get_lists = AsyncMock(return_value=lists)
    manager = PantristListManager(hass, config_entry, mock_api)

    with pytest.raises(PantristApiError):
        await manager.async_initial_setup()

    assert len(manager) == 0


@pytest.mark.usefixtures("mock_oauth_session", "mock_socketio")
async def test_setup_fails_for_an_entry_without_a_list(
    hass: HomeAssistant, mock_api: MagicMock
) -> None:
    entry = MockConfigEntry(domain=DOMAIN, data={"token": {"access_token": "tok"}})
    entry.add_to_hass(hass)
    mock_api.get_lists = AsyncMock(return_value=[MINE])

    with pytest.raises(PantristApiError):
        await PantristListManager(hass, entry, mock_api).async_initial_setup()

    mock_api.get_lists.assert_not_awaited()


@pytest.mark.usefixtures("mock_oauth_session", "mock_socketio")
async def test_setup_translates_auth_error(
    hass: HomeAssistant, config_entry: MockConfigEntry, mock_api: MagicMock
) -> None:
    config_entry.add_to_hass(hass)
    mock_api.get_lists = AsyncMock(side_effect=PantristAuthError("401"))

    with pytest.raises(ConfigEntryAuthFailed):
        await PantristListManager(hass, config_entry, mock_api).async_initial_setup()


@pytest.mark.usefixtures("mock_oauth_session", "mock_socketio")
async def test_setup_cleans_up_when_the_first_refresh_fails(
    hass: HomeAssistant, config_entry: MockConfigEntry, mock_api: MagicMock
) -> None:
    config_entry.add_to_hass(hass)
    mock_api.get_lists = AsyncMock(return_value=[MINE])
    manager = PantristListManager(hass, config_entry, mock_api)

    with patch.object(
        PantristCoordinator,
        "async_config_entry_first_refresh",
        new=AsyncMock(side_effect=RuntimeError("boom")),
    ), pytest.raises(RuntimeError):
        await manager.async_initial_setup()

    assert len(manager) == 0
    mock_api.async_close.assert_awaited()


@pytest.mark.usefixtures("mock_oauth_session", "mock_socketio")
async def test_reconcile_removes_the_device_of_a_list_that_is_gone(
    hass: HomeAssistant, config_entry: MockConfigEntry, mock_api: MagicMock
) -> None:
    """The account still has lists, this one is not among them."""
    manager = await _manager(hass, config_entry, mock_api, [MINE, OTHER])
    _register_device(hass, config_entry)

    mock_api.get_lists = AsyncMock(return_value=[OTHER])
    await manager.async_reconcile()

    assert LIST_ID not in manager
    assert _device(hass, config_entry) is None
    # Nothing left to check: the next round is a no-op.
    await manager.async_reconcile()
    await manager.async_shutdown()


@pytest.mark.usefixtures("mock_oauth_session", "mock_socketio")
async def test_reconcile_keeps_the_device_when_no_list_comes_back_at_all(
    hass: HomeAssistant, config_entry: MockConfigEntry, mock_api: MagicMock
) -> None:
    """An empty inventory is more likely a fault than a deleted list."""
    manager = await _manager(hass, config_entry, mock_api, [MINE])
    _register_device(hass, config_entry)

    mock_api.get_lists = AsyncMock(return_value=[])
    await manager.async_reconcile()

    assert LIST_ID in manager
    assert _device(hass, config_entry) is not None
    await manager.async_shutdown()


@pytest.mark.usefixtures("mock_oauth_session", "mock_socketio")
async def test_reconcile_swallows_api_errors(
    hass: HomeAssistant, config_entry: MockConfigEntry, mock_api: MagicMock
) -> None:
    manager = await _manager(hass, config_entry, mock_api, [MINE])
    _register_device(hass, config_entry)

    mock_api.get_lists = AsyncMock(side_effect=PantristApiError("503"))
    await manager.async_reconcile()

    assert LIST_ID in manager
    assert _device(hass, config_entry) is not None
    await manager.async_shutdown()


@pytest.mark.usefixtures("mock_oauth_session", "mock_socketio")
async def test_reconcile_asks_to_sign_in_again_when_the_token_is_refused(
    hass: HomeAssistant, config_entry: MockConfigEntry, mock_api: MagicMock
) -> None:
    manager = await _manager(hass, config_entry, mock_api, [MINE])

    mock_api.get_lists = AsyncMock(side_effect=PantristAuthError("401"))
    with patch.object(config_entry, "async_start_reauth") as start_reauth:
        await manager.async_reconcile()

    start_reauth.assert_called_once_with(hass)
    assert LIST_ID in manager
    await manager.async_shutdown()


@pytest.mark.usefixtures("mock_oauth_session", "mock_socketio")
async def test_reconcile_picks_up_a_new_name(
    hass: HomeAssistant, config_entry: MockConfigEntry, mock_api: MagicMock
) -> None:
    manager = await _manager(hass, config_entry, mock_api, [MINE])

    mock_api.get_lists = AsyncMock(return_value=[{"id": LIST_ID, "name": "Renamed"}])
    await manager.async_reconcile()

    assert manager[LIST_ID].list_name == "Renamed"
    await manager.async_shutdown()


@pytest.mark.usefixtures("mock_oauth_session", "mock_socketio")
async def test_socket_delete_removes_the_list_and_its_device(
    hass: HomeAssistant, config_entry: MockConfigEntry, mock_api: MagicMock
) -> None:
    manager = await _manager(hass, config_entry, mock_api, [MINE])
    _register_device(hass, config_entry)

    async_dispatcher_send(hass, signal_list_deleted(config_entry.entry_id), LIST_ID)
    await hass.async_block_till_done()

    assert LIST_ID not in manager
    assert _device(hass, config_entry) is None
    await manager.async_shutdown()


@pytest.mark.usefixtures("mock_oauth_session", "mock_socketio")
async def test_socket_delete_of_another_list_changes_nothing(
    hass: HomeAssistant, config_entry: MockConfigEntry, mock_api: MagicMock
) -> None:
    manager = await _manager(hass, config_entry, mock_api, [MINE])
    _register_device(hass, config_entry)

    async_dispatcher_send(hass, signal_list_deleted(config_entry.entry_id), OTHER_ID)
    await hass.async_block_till_done()

    assert LIST_ID in manager
    assert _device(hass, config_entry) is not None
    await manager.async_shutdown()


@pytest.mark.usefixtures("mock_oauth_session", "mock_socketio")
async def test_socket_rename_updates_the_name_and_the_device(
    hass: HomeAssistant, config_entry: MockConfigEntry, mock_api: MagicMock
) -> None:
    manager = await _manager(hass, config_entry, mock_api, [MINE])
    _register_device(hass, config_entry)

    async_dispatcher_send(
        hass, signal_list_renamed(config_entry.entry_id), (LIST_ID, "Renamed")
    )
    await hass.async_block_till_done()

    assert manager[LIST_ID].list_name == "Renamed"
    device = _device(hass, config_entry)
    assert device is not None
    assert device.name == "Renamed"

    # The same name again, and a rename of a list this entry does not hold.
    async_dispatcher_send(
        hass, signal_list_renamed(config_entry.entry_id), (LIST_ID, "Renamed")
    )
    async_dispatcher_send(
        hass, signal_list_renamed(config_entry.entry_id), (OTHER_ID, "Elsewhere")
    )
    await hass.async_block_till_done()
    assert manager[LIST_ID].list_name == "Renamed"
    await manager.async_shutdown()
