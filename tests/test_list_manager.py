"""List manager — dynamic and stale device handling."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.pantrist.api import PantristApiError, PantristAuthError
from custom_components.pantrist.const import DOMAIN
from custom_components.pantrist.coordinator import PantristCoordinator
from custom_components.pantrist.list_manager import (
    PantristListManager,
    signal_list_deleted,
    signal_list_renamed,
    signal_new_list,
)
from homeassistant.helpers.dispatcher import async_dispatcher_send

from .conftest import LIST_ID, LIST_NAME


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


@pytest.fixture
def manager_entry(expires_at: float) -> MockConfigEntry:
    """A fresh entry (no legacy list_id) so the manager sees every list."""
    return MockConfigEntry(
        domain=DOMAIN,
        unique_id="account-1",
        title="Pantrist",
        data={
            "auth_implementation": "pantrist-ha",
            "token": {
                "access_token": "tok",
                "refresh_token": "ref",
                "expires_at": expires_at,
                # NB: deliberately no list_id, so manager runs in multi-list mode.
            },
        },
    )


@pytest.mark.usefixtures("mock_oauth_session", "mock_socketio")
async def test_initial_setup_aborts_when_no_lists(
    hass: HomeAssistant, manager_entry: MockConfigEntry, mock_api: MagicMock
) -> None:
    """An empty account → PantristApiError so the entry setup returns False."""
    mock_api.get_lists = AsyncMock(return_value=[])
    manager = PantristListManager(hass, manager_entry, mock_api)
    with pytest.raises(PantristApiError):
        await manager.async_initial_setup()


@pytest.mark.usefixtures("mock_oauth_session", "mock_socketio")
async def test_initial_setup_translates_auth_error(
    hass: HomeAssistant, manager_entry: MockConfigEntry, mock_api: MagicMock
) -> None:
    """401 during enumeration triggers ConfigEntryAuthFailed."""
    mock_api.get_lists = AsyncMock(side_effect=PantristAuthError("401"))
    manager = PantristListManager(hass, manager_entry, mock_api)
    with pytest.raises(ConfigEntryAuthFailed):
        await manager.async_initial_setup()


@pytest.mark.usefixtures("mock_oauth_session", "mock_socketio")
async def test_reconcile_asks_to_sign_in_again_when_the_token_is_refused(
    hass: HomeAssistant, manager_entry: MockConfigEntry, mock_api: MagicMock
) -> None:
    """The hourly reconcile notices a dead refresh token and starts reauth."""
    manager_entry.add_to_hass(hass)
    mock_api.get_lists = AsyncMock(return_value=[{"id": LIST_ID, "name": LIST_NAME}])
    manager = PantristListManager(hass, manager_entry, mock_api)
    await manager.async_initial_setup()

    mock_api.get_lists = AsyncMock(side_effect=PantristAuthError("401"))
    with patch.object(manager_entry, "async_start_reauth") as start_reauth:
        await manager.async_reconcile()

    start_reauth.assert_called_once_with(hass)
    # The lists stay; a sign-in problem says nothing about them.
    assert set(manager) == {LIST_ID}
    await manager.async_shutdown()


@pytest.mark.usefixtures("mock_oauth_session", "mock_socketio")
async def test_reconcile_fires_signal_on_new_list(
    hass: HomeAssistant, manager_entry: MockConfigEntry, mock_api: MagicMock
) -> None:
    """A list appearing later fires signal_new_list with its UUID."""
    manager_entry.add_to_hass(hass)
    new_list_id = "22222222-2222-4222-8222-222222222222"

    # Initial inventory: one list.
    mock_api.get_lists = AsyncMock(
        return_value=[{"id": LIST_ID, "name": LIST_NAME}]
    )
    manager = PantristListManager(hass, manager_entry, mock_api)
    await manager.async_initial_setup()
    assert set(manager) == {LIST_ID}

    from homeassistant.core import callback as hass_callback

    received: list[str] = []

    @hass_callback
    def _capture(payload: str) -> None:
        received.append(payload)

    unsub = async_dispatcher_connect(
        hass, signal_new_list(manager_entry.entry_id), _capture
    )

    # Second poll: a new list shows up.
    mock_api.get_lists = AsyncMock(
        return_value=[
            {"id": LIST_ID, "name": LIST_NAME},
            {"id": new_list_id, "name": "Second"},
        ]
    )
    await manager.async_reconcile()
    await hass.async_block_till_done()
    unsub()

    assert set(manager) == {LIST_ID, new_list_id}
    assert received == [new_list_id]
    await manager.async_shutdown()


@pytest.mark.usefixtures("mock_oauth_session", "mock_socketio")
async def test_reconcile_removes_device_for_vanished_list(
    hass: HomeAssistant, manager_entry: MockConfigEntry, mock_api: MagicMock
) -> None:
    """Lists that disappear server-side are dropped + their HA device removed."""
    manager_entry.add_to_hass(hass)
    second_id = "22222222-2222-4222-8222-222222222222"

    mock_api.get_lists = AsyncMock(
        return_value=[
            {"id": LIST_ID, "name": LIST_NAME},
            {"id": second_id, "name": "Second"},
        ]
    )
    manager = PantristListManager(hass, manager_entry, mock_api)
    await manager.async_initial_setup()

    # Pre-create the device for the second list so we can confirm removal.
    registry = dr.async_get(hass)
    device = registry.async_get_or_create(
        config_entry_id=manager_entry.entry_id,
        identifiers={(DOMAIN, second_id)},
    )
    assert registry.async_get_device_by_identifier((DOMAIN, second_id), manager_entry.entry_id) is not None

    # Second poll: second list is gone.
    mock_api.get_lists = AsyncMock(
        return_value=[{"id": LIST_ID, "name": LIST_NAME}]
    )
    await manager.async_reconcile()

    assert set(manager) == {LIST_ID}
    assert registry.async_get_device_by_identifier((DOMAIN, second_id), manager_entry.entry_id) is None
    await manager.async_shutdown()


@pytest.mark.usefixtures("mock_oauth_session", "mock_socketio")
async def test_reconcile_keeps_everything_when_the_inventory_comes_back_empty(
    hass: HomeAssistant, manager_entry: MockConfigEntry, mock_api: MagicMock
) -> None:
    """Every list vanishing at once is far more likely to be a bad answer.

    Deleting the last list in the app is possible but rare; an inventory
    that came back empty for some other reason is not, and the cost of
    being wrong is every device, entity, automation reference and scrap of
    history the user had.
    """
    manager_entry.add_to_hass(hass)
    second_id = "22222222-2222-4222-8222-222222222222"

    mock_api.get_lists = AsyncMock(
        return_value=[
            {"id": LIST_ID, "name": LIST_NAME},
            {"id": second_id, "name": "Second"},
        ]
    )
    manager = PantristListManager(hass, manager_entry, mock_api)
    await manager.async_initial_setup()

    registry = dr.async_get(hass)
    registry.async_get_or_create(
        config_entry_id=manager_entry.entry_id,
        identifiers={(DOMAIN, second_id)},
    )

    mock_api.get_lists = AsyncMock(return_value=[])
    await manager.async_reconcile()

    assert set(manager) == {LIST_ID, second_id}
    assert registry.async_get_device_by_identifier((DOMAIN, second_id), manager_entry.entry_id) is not None

    # And it recovers on its own once the inventory reads properly again.
    mock_api.get_lists = AsyncMock(
        return_value=[{"id": LIST_ID, "name": LIST_NAME}]
    )
    await manager.async_reconcile()
    assert set(manager) == {LIST_ID}
    assert registry.async_get_device_by_identifier((DOMAIN, second_id), manager_entry.entry_id) is None
    await manager.async_shutdown()


@pytest.mark.usefixtures("mock_oauth_session", "mock_socketio")
async def test_reconcile_swallows_api_errors(
    hass: HomeAssistant, manager_entry: MockConfigEntry, mock_api: MagicMock
) -> None:
    """A transient reconcile failure must not propagate."""
    manager_entry.add_to_hass(hass)
    mock_api.get_lists = AsyncMock(
        return_value=[{"id": LIST_ID, "name": LIST_NAME}]
    )
    manager = PantristListManager(hass, manager_entry, mock_api)
    await manager.async_initial_setup()

    mock_api.get_lists = AsyncMock(side_effect=PantristApiError("503"))
    # Should not raise.
    await manager.async_reconcile()
    # And shouldn't have dropped any coordinator.
    assert set(manager) == {LIST_ID}
    await manager.async_shutdown()


@pytest.mark.usefixtures("mock_oauth_session", "mock_socketio")
async def test_reconcile_updates_renamed_list(
    hass: HomeAssistant, manager_entry: MockConfigEntry, mock_api: MagicMock
) -> None:
    """Rename in Pantrist propagates to the coordinator's cached name."""
    manager_entry.add_to_hass(hass)
    mock_api.get_lists = AsyncMock(
        return_value=[{"id": LIST_ID, "name": "Old"}]
    )
    manager = PantristListManager(hass, manager_entry, mock_api)
    await manager.async_initial_setup()
    assert manager[LIST_ID].list_name == "Old"

    mock_api.get_lists = AsyncMock(
        return_value=[{"id": LIST_ID, "name": "New"}]
    )
    await manager.async_reconcile()
    assert manager[LIST_ID].list_name == "New"
    await manager.async_shutdown()


@pytest.mark.usefixtures("mock_oauth_session", "mock_socketio")
async def test_legacy_entry_filters_to_single_list(
    hass: HomeAssistant, config_entry: MockConfigEntry, mock_api: MagicMock
) -> None:
    """Entries from the single-list era only ever expose the pinned list."""
    config_entry.add_to_hass(hass)
    other = "33333333-3333-4333-8333-333333333333"
    mock_api.get_lists = AsyncMock(
        return_value=[
            {"id": LIST_ID, "name": LIST_NAME},
            {"id": other, "name": "Other"},
        ]
    )
    manager = PantristListManager(hass, config_entry, mock_api)
    await manager.async_initial_setup()
    assert set(manager) == {LIST_ID}

    # Even if a new list appears, the legacy entry doesn't pick it up.
    mock_api.get_lists = AsyncMock(
        return_value=[
            {"id": LIST_ID, "name": LIST_NAME},
            {"id": other, "name": "Other"},
            {"id": "44444444-4444-4444-8444-444444444444", "name": "Third"},
        ]
    )
    await manager.async_reconcile()
    assert set(manager) == {LIST_ID}
    await manager.async_shutdown()


@pytest.mark.usefixtures("mock_oauth_session", "mock_socketio")
async def test_manager_mapping_interface(
    hass: HomeAssistant, manager_entry: MockConfigEntry, mock_api: MagicMock
) -> None:
    """PantristListManager behaves like a read-only mapping."""
    manager_entry.add_to_hass(hass)
    mock_api.get_lists = AsyncMock(
        return_value=[{"id": LIST_ID, "name": LIST_NAME}]
    )
    manager = PantristListManager(hass, manager_entry, mock_api)
    await manager.async_initial_setup()

    assert LIST_ID in manager
    assert len(manager) == 1
    assert list(manager) == [LIST_ID]
    assert list(manager.keys()) == [LIST_ID]
    assert manager[LIST_ID].list_name == LIST_NAME
    assert dict(manager.items()) == {LIST_ID: manager[LIST_ID]}
    assert manager.api is mock_api
    assert LIST_ID in manager.coordinators
    await manager.async_shutdown()


@pytest.mark.usefixtures("mock_oauth_session", "mock_socketio")
async def test_socket_delete_removes_list_and_device(
    hass: HomeAssistant, manager_entry: MockConfigEntry, mock_api: MagicMock
) -> None:
    """``list:deleted`` socket → manager drops the coordinator + HA device."""
    manager_entry.add_to_hass(hass)
    second_id = "22222222-2222-4222-8222-222222222222"
    mock_api.get_lists = AsyncMock(
        return_value=[
            {"id": LIST_ID, "name": LIST_NAME},
            {"id": second_id, "name": "Second"},
        ]
    )
    manager = PantristListManager(hass, manager_entry, mock_api)
    await manager.async_initial_setup()

    # Pre-register a device for the second list so we can confirm removal.
    registry = dr.async_get(hass)
    registry.async_get_or_create(
        config_entry_id=manager_entry.entry_id,
        identifiers={(DOMAIN, second_id)},
    )
    assert registry.async_get_device_by_identifier((DOMAIN, second_id), manager_entry.entry_id) is not None

    async_dispatcher_send(
        hass, signal_list_deleted(manager_entry.entry_id), second_id
    )
    await hass.async_block_till_done()

    assert second_id not in manager
    assert registry.async_get_device_by_identifier((DOMAIN, second_id), manager_entry.entry_id) is None
    await manager.async_shutdown()


@pytest.mark.usefixtures("mock_oauth_session", "mock_socketio")
async def test_socket_delete_ignored_for_unknown_list(
    hass: HomeAssistant, manager_entry: MockConfigEntry, mock_api: MagicMock
) -> None:
    """A delete signal for a list we don't own is a no-op."""
    manager_entry.add_to_hass(hass)
    mock_api.get_lists = AsyncMock(
        return_value=[{"id": LIST_ID, "name": LIST_NAME}]
    )
    manager = PantristListManager(hass, manager_entry, mock_api)
    await manager.async_initial_setup()

    async_dispatcher_send(
        hass,
        signal_list_deleted(manager_entry.entry_id),
        "ffffffff-ffff-4fff-8fff-ffffffffffff",
    )
    await hass.async_block_till_done()
    assert LIST_ID in manager
    await manager.async_shutdown()


@pytest.mark.usefixtures("mock_oauth_session", "mock_socketio")
async def test_socket_rename_updates_name_and_device(
    hass: HomeAssistant, manager_entry: MockConfigEntry, mock_api: MagicMock
) -> None:
    """``list:updated`` socket → coordinator name + HA device name update."""
    manager_entry.add_to_hass(hass)
    mock_api.get_lists = AsyncMock(
        return_value=[{"id": LIST_ID, "name": LIST_NAME}]
    )
    manager = PantristListManager(hass, manager_entry, mock_api)
    await manager.async_initial_setup()

    registry = dr.async_get(hass)
    device = registry.async_get_or_create(
        config_entry_id=manager_entry.entry_id,
        identifiers={(DOMAIN, LIST_ID)},
        name=LIST_NAME,
    )
    assert device.name == LIST_NAME

    async_dispatcher_send(
        hass,
        signal_list_renamed(manager_entry.entry_id),
        (LIST_ID, "Renamed"),
    )
    await hass.async_block_till_done()

    assert manager[LIST_ID].list_name == "Renamed"
    refreshed = registry.async_get_device_by_identifier((DOMAIN, LIST_ID), manager_entry.entry_id)
    assert refreshed is not None
    assert refreshed.name == "Renamed"
    await manager.async_shutdown()


@pytest.mark.usefixtures("mock_oauth_session", "mock_socketio")
async def test_socket_rename_ignored_when_name_unchanged(
    hass: HomeAssistant, manager_entry: MockConfigEntry, mock_api: MagicMock
) -> None:
    """A no-op rename (same value) leaves coordinator + registry alone."""
    manager_entry.add_to_hass(hass)
    mock_api.get_lists = AsyncMock(
        return_value=[{"id": LIST_ID, "name": LIST_NAME}]
    )
    manager = PantristListManager(hass, manager_entry, mock_api)
    await manager.async_initial_setup()

    async_dispatcher_send(
        hass,
        signal_list_renamed(manager_entry.entry_id),
        (LIST_ID, LIST_NAME),
    )
    await hass.async_block_till_done()
    assert manager[LIST_ID].list_name == LIST_NAME
    await manager.async_shutdown()


@pytest.mark.usefixtures("mock_oauth_session", "mock_socketio")
async def test_handle_remote_add_spawns_coordinator_and_signals(
    hass: HomeAssistant, manager_entry: MockConfigEntry, mock_api: MagicMock
) -> None:
    """``list:added`` from the per-user socket spawns a coordinator + signal."""
    from homeassistant.core import callback as hass_callback

    manager_entry.add_to_hass(hass)
    mock_api.get_lists = AsyncMock(
        return_value=[{"id": LIST_ID, "name": LIST_NAME}]
    )
    manager = PantristListManager(hass, manager_entry, mock_api)
    await manager.async_initial_setup()

    received: list[str] = []

    @hass_callback
    def _capture(payload: str) -> None:
        received.append(payload)

    unsub = async_dispatcher_connect(
        hass, signal_new_list(manager_entry.entry_id), _capture
    )

    new_list_id = "55555555-5555-4555-8555-555555555555"
    manager.handle_remote_add(
        {"id": new_list_id, "name": "Shared", "settings": None}
    )
    await hass.async_block_till_done()
    unsub()

    assert new_list_id in manager
    assert received == [new_list_id]
    await manager.async_shutdown()


@pytest.mark.usefixtures("mock_oauth_session", "mock_socketio")
async def test_handle_remote_add_idempotent(
    hass: HomeAssistant, manager_entry: MockConfigEntry, mock_api: MagicMock
) -> None:
    """A duplicate ``list:added`` for a list we already own is a no-op."""
    manager_entry.add_to_hass(hass)
    mock_api.get_lists = AsyncMock(
        return_value=[{"id": LIST_ID, "name": LIST_NAME}]
    )
    manager = PantristListManager(hass, manager_entry, mock_api)
    await manager.async_initial_setup()

    # Re-emitting the existing list must not double-spawn.
    manager.handle_remote_add({"id": LIST_ID, "name": LIST_NAME})
    await hass.async_block_till_done()
    assert set(manager) == {LIST_ID}
    await manager.async_shutdown()


@pytest.mark.usefixtures("mock_oauth_session", "mock_socketio")
async def test_handle_remote_add_legacy_entry_ignores_other_lists(
    hass: HomeAssistant, config_entry: MockConfigEntry, mock_api: MagicMock
) -> None:
    """Legacy single-list entry must not pick up an unrelated added list."""
    config_entry.add_to_hass(hass)
    mock_api.get_lists = AsyncMock(
        return_value=[{"id": LIST_ID, "name": LIST_NAME}]
    )
    manager = PantristListManager(hass, config_entry, mock_api)
    await manager.async_initial_setup()

    manager.handle_remote_add(
        {"id": "66666666-6666-4666-8666-666666666666", "name": "Stray"}
    )
    await hass.async_block_till_done()
    assert set(manager) == {LIST_ID}
    await manager.async_shutdown()


@pytest.mark.usefixtures("mock_oauth_session", "mock_socketio")
async def test_handle_remote_add_missing_id_ignored(
    hass: HomeAssistant, manager_entry: MockConfigEntry, mock_api: MagicMock
) -> None:
    """A payload without an id silently drops — no crash."""
    manager_entry.add_to_hass(hass)
    mock_api.get_lists = AsyncMock(
        return_value=[{"id": LIST_ID, "name": LIST_NAME}]
    )
    manager = PantristListManager(hass, manager_entry, mock_api)
    await manager.async_initial_setup()

    manager.handle_remote_add({"name": "no-id"})
    await hass.async_block_till_done()
    assert set(manager) == {LIST_ID}
    await manager.async_shutdown()


@pytest.mark.usefixtures("mock_oauth_session", "mock_socketio")
async def test_handle_remote_add_reads_name_from_settings(
    hass: HomeAssistant, manager_entry: MockConfigEntry, mock_api: MagicMock
) -> None:
    """``list:added`` payloads with name only under ``settings.name`` work."""
    manager_entry.add_to_hass(hass)
    mock_api.get_lists = AsyncMock(
        return_value=[{"id": LIST_ID, "name": LIST_NAME}]
    )
    manager = PantristListManager(hass, manager_entry, mock_api)
    await manager.async_initial_setup()

    new_id = "88888888-8888-4888-8888-888888888888"
    manager.handle_remote_add({"id": new_id, "settings": {"name": "From Settings"}})
    await hass.async_block_till_done()
    assert new_id in manager
    assert manager[new_id].list_name == "From Settings"
    await manager.async_shutdown()


@pytest.mark.usefixtures("mock_oauth_session", "mock_socketio")
async def test_handle_remote_add_first_refresh_failure(
    hass: HomeAssistant, manager_entry: MockConfigEntry, mock_api: MagicMock
) -> None:
    """If first_refresh raises, the coordinator is *not* added to the set."""
    from custom_components.pantrist.coordinator import PantristCoordinator

    manager_entry.add_to_hass(hass)
    mock_api.get_lists = AsyncMock(
        return_value=[{"id": LIST_ID, "name": LIST_NAME}]
    )
    manager = PantristListManager(hass, manager_entry, mock_api)
    await manager.async_initial_setup()

    async def _boom(self: PantristCoordinator) -> None:
        raise RuntimeError("first refresh refused")

    new_id = "99999999-9999-4999-8999-999999999999"
    with patch.object(
        PantristCoordinator,
        "async_config_entry_first_refresh",
        new=_boom,
    ):
        manager.handle_remote_add({"id": new_id, "name": "Will Fail"})
        await hass.async_block_till_done()
    assert new_id not in manager
    await manager.async_shutdown()


@pytest.mark.usefixtures("mock_oauth_session", "mock_socketio")
async def test_initial_setup_rolls_back_on_failure(
    hass: HomeAssistant, manager_entry: MockConfigEntry, mock_api: MagicMock
) -> None:
    """If first_refresh fails midway, no coordinators are left behind."""
    manager_entry.add_to_hass(hass)
    mock_api.get_lists = AsyncMock(
        return_value=[
            {"id": LIST_ID, "name": LIST_NAME},
            {"id": "22222222-2222-4222-8222-222222222222", "name": "Second"},
        ]
    )

    manager = PantristListManager(hass, manager_entry, mock_api)
    call_count = 0

    async def _flaky_refresh(self) -> None:
        nonlocal call_count
        call_count += 1
        if call_count == 2:
            raise RuntimeError("boom")

    with patch(
        "custom_components.pantrist.coordinator."
        "PantristCoordinator.async_config_entry_first_refresh",
        new=_flaky_refresh,
    ):
        with pytest.raises(RuntimeError):
            await manager.async_initial_setup()

    assert len(manager) == 0
