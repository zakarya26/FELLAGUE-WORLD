# FELLAGUE WORLD — Inventory & Equipment System v0.1

Target: Godot 4.8 Stable; Android-first interaction compatibility; Google Play is the intended distribution channel.

## Scope

This increment adds an independent data/runtime layer. It does not replace the existing weapon, character, pickup, UI, or world systems and is not wired into gameplay scenes yet.

## Components

- `InventoryItemDefinition`: data resource for item identity, category, stack limit, weight, optional model/icon paths, and optional equipment slot.
- `InventoryStack`: serializable stack value.
- `InventoryComponent`: stack management, slot and weight limits, add/remove/query API, and automatic local ConfigFile persistence after successful mutations.
- `EquipmentLoadout`: slot-based item assignment. Equipping consumes one inventory item and returns the previous item to inventory; unequip fails safely if the inventory cannot accept the item.
- `InventoryModule`: host adapter for pickups and equipment calls.

## Initial equipment slots

Primary, Secondary, Backpack, Head, Body, and Utility. `NONE` means an item cannot be equipped.

## Integration contract

World pickups call `InventoryModule.pickup(item_id, quantity)`. Character visuals subscribe to `EquipmentLoadout.equipment_changed` and attach the assigned model to the appropriate character socket. Weapon firing/reload behavior remains owned by the existing combat system. Inspection remains independent and may later open item descriptions through an explicit adapter.

## Persistence and platform notes

Inventory data is stored under `user://fellague_inventory.cfg`; it is not written into project files. This is a local prototype save and is not cloud synchronization, anti-cheat protection, or multiplayer-authoritative inventory. Networked play must validate all item mutations on the server before release.

## Not included in v0.1

No visual inventory grid, drag/drop, quick slots, loot container UI, shop, crafting, network replication, character socket attachment, or Android runtime certification. Those require dedicated integration and runtime tests.
