"""Owner of a config entry's coordinator, and of the list's lifecycle.

One ``PantristListManager`` per config entry, stored on
``entry.runtime_data``. An entry is one Pantrist list: the one picked on the
consent page, which the config flow stores as ``CONF_LIST_ID``. Another list
of the account is another entry.

The manager is a read-only mapping from list id to coordinator
(``manager[list_id]``, ``manager.values()`` …), which is how the platforms
and the services reach the coordinator. It holds one coordinator, and none
once the list is gone.

It also removes the HA device when the list disappears (Gold:
stale-devices): right away on ``list:deleted`` / ``list:removed`` from the
socket, and by an hourly check for the case that the event was missed.
"""

from __future__ import annotations

from collections.abc import Iterator, KeysView, ValuesView
from datetime import datetime, timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.event import async_track_time_interval

from .api import PantristApi, PantristApiError, PantristAuthError
from .const import CONF_LIST_ID, DOMAIN
from .coordinator import PantristCoordinator

_LOGGER = logging.getLogger(__name__)

# Slow safety net: rename and deletion arrive over the socket, this only
# recovers from events missed while it was disconnected.
LIST_RECONCILE_INTERVAL = timedelta(hours=1)


@callback
def signal_list_deleted(entry_id: str) -> str:
    """Dispatcher signal fired when a list is removed server-side."""
    return f"pantrist_list_deleted_{entry_id}"


@callback
def signal_list_renamed(entry_id: str) -> str:
    """Dispatcher signal fired when a list's name changes server-side.

    Payload: ``(list_id, new_name)``.
    """
    return f"pantrist_list_renamed_{entry_id}"


class PantristListManager:
    """Per-entry owner of the live coordinator set + reconcile loop."""

    def __init__(
        self, hass: HomeAssistant, entry: ConfigEntry, api: PantristApi
    ) -> None:
        self._hass = hass
        self._entry = entry
        self._api = api
        self._coordinators: dict[str, PantristCoordinator] = {}
        self._unsub_interval: Any | None = None
        self._unsub_signals: list[Any] = []
        # The list picked on the consent page. The config flow stores it and
        # aborts without one; the token response carries it as well.
        self._list_id: str | None = (
            entry.data.get(CONF_LIST_ID)
            or (entry.data.get("token") or {}).get("list_id")
        )

    # ------------------------------------------------------------------
    # Mapping interface: list id → coordinator
    # ------------------------------------------------------------------

    def __getitem__(self, key: str) -> PantristCoordinator:
        return self._coordinators[key]

    def __iter__(self) -> Iterator[str]:
        return iter(self._coordinators)

    def __contains__(self, key: object) -> bool:
        return key in self._coordinators

    def __len__(self) -> int:
        return len(self._coordinators)

    def values(self) -> ValuesView[PantristCoordinator]:
        return self._coordinators.values()

    def keys(self) -> KeysView[str]:
        return self._coordinators.keys()

    def items(self) -> Any:
        return self._coordinators.items()

    @property
    def api(self) -> PantristApi:
        return self._api

    @property
    def coordinators(self) -> dict[str, PantristCoordinator]:
        return self._coordinators

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    async def async_initial_setup(self) -> None:
        """Find the entry's list, build its coordinator, start the check.

        Raises:
            ConfigEntryAuthFailed: on 401 — HA will trigger the reauth flow.
            PantristApiError: the lists could not be read, or the entry's
                list is not among them. The caller turns that into a
                setup-retry.
        """
        if not self._list_id:
            raise PantristApiError("The config entry names no Pantrist list")
        try:
            lists = await self._api.get_lists()
        except PantristAuthError as err:
            raise ConfigEntryAuthFailed(
                "Pantrist auth failed listing lists"
            ) from err

        mine = self._mine(lists)
        if mine is None:
            raise PantristApiError(
                f"Pantrist list {self._list_id} is not among the account's lists"
            )
        coord = PantristCoordinator(
            self._hass, self._entry, self._api, self._list_id, _name_of(mine)
        )
        try:
            await coord.async_config_entry_first_refresh()
            await coord.async_start_socketio()
        except BaseException:
            # A half-built coordinator leaks its Socket.IO task; clean up.
            await coord.async_stop_socketio()
            await self.async_shutdown()
            raise
        self._coordinators[self._list_id] = coord

        self._unsub_interval = async_track_time_interval(
            self._hass, self._on_interval, LIST_RECONCILE_INTERVAL
        )

        # Socket-driven rename + delete propagate via dispatcher signals
        # fired from each coordinator's socket loop.
        self._unsub_signals.append(
            async_dispatcher_connect(
                self._hass,
                signal_list_deleted(self._entry.entry_id),
                self._handle_remote_delete,
            )
        )
        self._unsub_signals.append(
            async_dispatcher_connect(
                self._hass,
                signal_list_renamed(self._entry.entry_id),
                self._handle_remote_rename,
            )
        )

    async def async_shutdown(self) -> None:
        """Stop the reconcile loop, dispatcher subscriptions, and coordinators."""
        if self._unsub_interval is not None:
            self._unsub_interval()
            self._unsub_interval = None
        for unsub in self._unsub_signals:
            unsub()
        self._unsub_signals.clear()
        for coord in list(self._coordinators.values()):
            await coord.async_stop_socketio()
        self._coordinators.clear()
        # Release the shared httpx client (and its connection pool) we built
        # for this entry's API wrapper.
        await self._api.async_close()

    async def _on_interval(self, _now: datetime) -> None:
        await self.async_reconcile()

    async def async_reconcile(self) -> None:
        """Check that the list still exists, and pick up a new name.

        Network errors are *swallowed* here — the coordinator's own refresh
        surfaces backend availability through entity state; we don't want
        a transient failure to bubble up as a config-entry error and tear
        everything down. A refused sign-in starts the reauth flow.
        """
        try:
            lists = await self._api.get_lists()
        except PantristAuthError as err:
            # Nothing else will notice in time: the coordinator only fetches
            # on socket events, and the socket is down for the same reason.
            _LOGGER.warning(
                "Pantrist refused the sign-in, asking to sign in again: %s", err
            )
            self._entry.async_start_reauth(self._hass)
            return
        except PantristApiError as err:
            _LOGGER.debug("Skipping list reconcile: %s", err)
            return

        coord = self._coordinators.get(self._list_id or "")
        if coord is None:
            return
        mine = self._mine(lists)
        if mine is not None:
            coord.update_list_name(_name_of(mine))
            return
        if not lists:
            # No list at all. Deleting the last list in the app is possible
            # but rare; an inventory that came back empty for some other
            # reason is not, and the cost of being wrong is the device with
            # its entities, automation references and history. Leave it and
            # let the next check decide.
            _LOGGER.warning(
                "Pantrist returned no lists at all; keeping the device of %s",
                coord.list_id,
            )
            return
        # The account has lists and this one is not among them: it was
        # deleted, or the account was removed from it.
        await self._remove_list(coord.list_id)

    def _mine(self, lists: list[dict[str, Any]]) -> dict[str, Any] | None:
        """The entry's list among the account's lists."""
        for list_obj in lists:
            if (list_obj.get("id") or list_obj.get("uuid")) == self._list_id:
                return list_obj
        return None

    def _device(
        self, registry: dr.DeviceRegistry, list_id: str
    ) -> dr.DeviceEntry | None:
        """This entry's device for a list.

        ``async_get_device`` is deprecated and stops working in Home
        Assistant 2027.8; its replacement does not exist in the oldest
        version this integration supports, so use whichever is there.
        """
        by_identifier = getattr(registry, "async_get_device_by_identifier", None)
        if by_identifier is not None:
            device: dr.DeviceEntry | None = by_identifier(
                (DOMAIN, list_id), self._entry.entry_id
            )
            return device
        return registry.async_get_device(identifiers={(DOMAIN, list_id)})

    def _remove_device(self, list_id: str) -> None:
        """Drop the HA device for a vanished list — cascades to entities."""
        registry = dr.async_get(self._hass)
        device = self._device(registry, list_id)
        if device is not None:
            registry.async_remove_device(device.id)

    # ------------------------------------------------------------------
    # Socket-driven lifecycle
    # ------------------------------------------------------------------

    @callback
    def _handle_remote_delete(self, list_id: str) -> None:
        """Coordinator heard ``list:deleted`` or ``list:removed``."""
        if list_id not in self._coordinators:
            return
        self._hass.async_create_task(self._remove_list(list_id))

    async def _remove_list(self, list_id: str) -> None:
        coord = self._coordinators.pop(list_id, None)
        if coord is not None:
            await coord.async_stop_socketio()
        self._remove_device(list_id)

    @callback
    def _handle_remote_rename(self, payload: tuple[str, str]) -> None:
        """Coordinator heard ``list:updated`` carrying a new name."""
        list_id, new_name = payload
        coord = self._coordinators.get(list_id)
        if coord is None or not new_name or coord.list_name == new_name:
            return
        coord.update_list_name(new_name)
        # Push the rename into the device registry so the HA UI updates
        # without waiting for the entity platform to re-register.
        registry = dr.async_get(self._hass)
        device = self._device(registry, list_id)
        if device is not None:
            registry.async_update_device(device.id, name=new_name)


def _name_of(list_obj: dict[str, Any]) -> str | None:
    """A list's name; older payloads keep it under ``settings``."""
    name = list_obj.get("name")
    if not name:
        settings = list_obj.get("settings") or {}
        if isinstance(settings, dict):
            name = settings.get("name")
    return str(name) if name else None
