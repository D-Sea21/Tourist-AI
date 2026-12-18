# Catalog v5 metadata overlay audit

## Scope and compatibility

This versioned overlay adds price provenance and trip-planning field coverage without changing `items_v4.csv`, source registries, recommendations, synthetic data, or model outputs. It contains one row for every v4 item, keyed by `item_id`, and can be loaded alongside v4.

## Coverage found in v4

- Catalog items: 116.
- Ticket price with a source-checked status, VND currency, source URL, and effective-from date: 3 items.
- Ticket price recorded from a secondary source only: 2 items. These have no effective-from date and are not treated as confirmed budget data.
- No ticket price recorded: 111 items.
- Duration, opening hours, and travel style: no populated values across the catalog. These fields remain blank; no values were inferred from descriptions or tags.
- Existing supported category and location attributes remain in v4 and are not duplicated as new facts in this overlay.

The price source URLs and dates are carried forward from v4 with their original verification labels. ?Source checked? describes the catalog's recorded evidence and does not guarantee that a fee is current on a future travel date.

## Demo behavior

When a budget is entered, the interface now separates recommendations with a source-checked catalog price at or below the selected amount from recommendations whose price is missing or not sufficiently verified. The strict option retains only the first group. These are reference prices per the catalog, not trip-total estimates. The demo does not filter by trip duration because the catalog has no duration metadata.

## Files

- `data/processed/tourism_catalog/metadata_overlay_v5.csv`: versioned 116-item overlay.
- `src/demo/engine.py`: reads price and duration fields from the overlay while retaining v4 as the base item catalog.
- `app.py`: groups budget-filtered recommendations by price evidence.

## Limitations

The initial overlay carried over prices from v4. On 18 December 2026, the demo overlay updated VN0105 to the standard ticket price of 60,000 VND using the [museum's official terms](https://ticket.baotangchungtichchientranh.vn/terms-and-conditions.html). Four items now meet the demo's price evidence requirements. The historical v4 figures above still describe the benchmark inputs.

The separate [visit hours table](../data/processed/tourism_catalog/visit_hours.csv) adds published weekly schedules for three items. The demo uses the visitor's planned duration to find one continuous slot on the selected date. Holiday exceptions and announced closures require a separate source check.
