"""Polish Energy Prices integration."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant

    from .compensation_statistics import RcemCompensationStatisticsManager
    from .coordinator import EnergyPriceCoordinator
    from .cost_statistics import ExternalCostStatisticsManager
    from .deposit_statistics import DepositStatisticsManager


@dataclass(slots=True)
class PolishEnergyPriceRuntimeData:
    """Runtime objects owned by one config entry."""

    coordinator: EnergyPriceCoordinator
    cost_statistics: ExternalCostStatisticsManager | None = None
    compensation_statistics: RcemCompensationStatisticsManager | None = None
    deposit_statistics: DepositStatisticsManager | None = None


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Polish Energy Prices from a config entry."""

    from datetime import timedelta

    from homeassistant.helpers.event import async_track_time_interval

    from .compensation_statistics import RcemCompensationStatisticsManager
    from .const import PLATFORMS
    from .coordinator import EnergyPriceCoordinator
    from .cost_statistics import ExternalCostStatisticsManager
    from .deposit_statistics import DepositStatisticsManager

    coordinator = EnergyPriceCoordinator(hass, entry)
    cached = await coordinator.async_initialize()
    cost_statistics = ExternalCostStatisticsManager(hass, entry, coordinator)
    compensation_statistics = RcemCompensationStatisticsManager(
        hass, entry, coordinator
    )
    deposit_statistics = DepositStatisticsManager(hass, entry, coordinator)
    entry.runtime_data = PolishEnergyPriceRuntimeData(
        coordinator, cost_statistics, compensation_statistics, deposit_statistics
    )

    async def refresh_all() -> None:
        if cached:
            await coordinator.async_refresh()
        await cost_statistics.async_refresh()
        await compensation_statistics.async_refresh()
        await deposit_statistics.async_refresh()

    if cached:
        entry.async_create_background_task(
            hass, refresh_all(), f"polish_energy_price_startup_{entry.entry_id}"
        )
    else:
        await refresh_all()
    entry.async_on_unload(
        async_track_time_interval(
            hass, cost_statistics.async_refresh, timedelta(hours=1)
        )
    )
    entry.async_on_unload(
        async_track_time_interval(
            hass, compensation_statistics.async_refresh, timedelta(hours=1)
        )
    )
    entry.async_on_unload(
        async_track_time_interval(
            hass, deposit_statistics.async_refresh, timedelta(hours=1)
        )
    )
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""

    from .const import PLATFORMS

    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Remove the repair left by a removed config entry."""

    from homeassistant.helpers import issue_registry as ir

    from .const import DOMAIN

    ir.async_delete_issue(hass, DOMAIN, f"compensation_rcem_{entry.entry_id}")
    ir.async_delete_issue(hass, DOMAIN, f"deposit_{entry.entry_id}")
